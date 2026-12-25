"""Operations over a trusted, private folder shared with a Fabric installation."""

from . import locking as fcntl
import hashlib
import json
import re
import subprocess
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from .codec import AIR, atomic

ROOT = Path(__file__).resolve().parents[1]
SPOOL = ROOT / "bridge/run/bbb"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def chunks(rows, limit=1024):
    if not 1 <= limit <= 1024:
        raise ValueError("Invalid batch size")
    for i in range(0, len(rows), limit):
        yield rows[i : i + limit]


def rpc(channel, op, spool=SPOOL, timeout=12, **params):
    from .runtime import features

    if not features()["local_bridge"]:
        raise PermissionError("Local Linux bridge unavailable in this profile")
    path = Path(spool) / (channel + "-" + uuid.uuid4().hex + ".in")
    out = Path(str(path) + ".out")
    end = time.time() + timeout
    atomic(
        path,
        json.dumps(
            dict(
                params,
                protocol=2,
                boot=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
                op=op,
                until=int(end * 1000),
            )
        ).encode(),
    )
    while time.time() < end:
        if out.exists():
            result = json.loads(out.read_bytes())
            out.unlink()
            if "error" in result:
                raise RuntimeError(result["error"])
            return result
        time.sleep(0.045)
    path.unlink(missing_ok=True)
    raise TimeoutError(f"{op}: verify current world before continuing")


@contextmanager
def exclusive():
    SPOOL.mkdir(parents=True, exist_ok=True)
    with (SPOOL / "studio.lock").open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def start():
    SPOOL.mkdir(parents=True, exist_ok=True)
    try:
        return rpc("client", "cap", timeout=1)
    except TimeoutError:
        pass
    with (ROOT / "studio.log").open("ab") as f:
        proc = subprocess.Popen(
            [str(ROOT / "tools/studio.sh")],
            cwd=ROOT,
            stdout=f,
            stderr=f,
            start_new_session=True,
            stdin=subprocess.DEVNULL,
        )
        for _ in range(60):
            if proc.poll() is not None:
                raise RuntimeError("Check studio.log")
            try:
                return rpc("client", "cap", timeout=3)
            except TimeoutError:
                pass
    raise TimeoutError("Studio startup")


def pose(at, yaw=0, pitch=0, walk=False, day=3200):
    rpc(
        "world",
        "pose",
        server="studio",
        dimension="minecraft:overworld",
        at=at,
        yaw=yaw,
        pitch=pitch,
        walk=walk,
        time=day,
    )


def capture(at=None, yaw=0, pitch=0, day=3200, spool=SPOOL):
    if at is not None:
        if Path(spool) != SPOOL:
            raise ValueError("Cannot teleport externally")
        pose(at, yaw, pitch, day=day)
    r = rpc("client", "capture", spool, timeout=25)
    name = r["image"]
    if not re.fullmatch(r"[a-f0-9-]+\.png", name):
        raise ValueError(name)
    return Path(spool) / name


def walk(points):
    if not 2 <= len(points) <= 1000:
        raise ValueError("Supply 2..1000 positions")
    pose(points[0], walk=True)
    ticks = 80 + len(points) * 14
    return rpc(
        "client", "walk", points=points[1:], ticks=ticks, timeout=ticks / 10 + 15
    )


FABRIC_DIMENSIONS = {"minecraft:overworld", "minecraft:the_nether", "minecraft:the_end"}


def batch_hash(rows, scope=""):
    payload = "".join(str(v) + "\n" for row in rows for v in row)
    return digest((scope + payload).encode())


def equal(actual, target):
    if actual == target:
        return True
    if actual.split("[")[0] != target.split("[")[0]:
        return False

    def props(s):
        return set(s.split("[")[1].rstrip("]").split(",")) if "[" in s else set()

    return props(target) <= props(actual)


class World:
    def __init__(self, spool=SPOOL, observer=False, *, dimension=None):
        self.spool = Path(spool)
        self.channel = "client" if observer else "world"
        # Local Studio has an explicit flat test world. Dedicated Fabric always
        # requires a dimension from the enrolled destination, even for discovery.
        if dimension is None and self.spool == SPOOL and not observer:
            dimension = "minecraft:overworld"  # Built-in Studio only
        request = {} if dimension is None else {"dimension": dimension}
        self.cap = rpc(self.channel, "cap", self.spool, **request)
        self.id = self.cap["server"]
        if dimension is not None and dimension != self.cap["dimension"]:
            raise PermissionError("Wrong dimension")
        if self.cap["mode"] == "fabric" and self.cap.get("protocol") == 2:
            if (
                dimension not in FABRIC_DIMENSIONS
                or self.cap.get("scopedBatch") is not True
            ):
                raise PermissionError(
                    "Explicit Fabric dimension and updated bridge required"
                )

    def batch_key(self, rows):
        scope = ""
        if self.cap.get("scopedBatch"):
            scope = f"bbb-dim-v1\n{self.id}\n{self.cap['dimension']}\n"
        return batch_hash(rows, scope)

    def snapshot(self, positions):
        vals = []
        for rows in chunks(list(positions)):
            if any(len(pt) != 3 or any(type(v) is not int for v in pt) for pt in rows):
                raise ValueError("Use three integer coordinates per position")
            vals += rpc(
                self.channel,
                "read",
                self.spool,
                server=self.id,
                dimension=self.cap["dimension"],
                rows=rows,
            )["states"]
        return vals

    def plan(self, desired, baseline=None, *, batch_limit=None):
        if self.channel != "world":
            raise PermissionError("Observation only")
        keys = sorted(desired, key=lambda p: (p[1], p[2], p[0]))
        rows = []
        conflicts = []
        protected = []
        for k, old in zip(keys, self.snapshot(keys), strict=True):
            new = desired[k]
            if equal(old, new):
                if baseline is not None and baseline.get(k) != old:
                    protected.append(list(k))
                continue
            if baseline is not None and baseline.get(k, AIR) != old:
                conflicts.append(list(k))
                continue
            rows.append([*k, old, new])
        # Freeze boundaries in the preview so pressure changes never invalidate receipts.
        size = min(
            int(self.cap.get("maxBatch", 1024)),
            256 if self.cap.get("mspt", 0) > 40 else 1024,
        )
        if batch_limit is not None:
            if not 1 <= batch_limit <= 1024:
                raise ValueError("Invalid timelapse batch limit")
            size = min(size, batch_limit, max(1, len(rows) // 3))
        return dict(
            batchSize=size,
            server=self.id,
            dimension=self.cap["dimension"],
            rows=rows,
            protected=protected,
            conflicts=conflicts,
            approval=[self.batch_key(r) for r in chunks(rows, size)],
        )

    def execute(self, plan, journal, *, checkpoint=lambda: None, before_batch=None):
        if (
            self.channel != "world"
            or self.id != plan["server"]
            or self.cap["dimension"] != plan["dimension"]
            or plan["conflicts"]
        ):
            raise PermissionError("Pending conflicts or wrong target")
        groups = list(chunks(plan["rows"], plan.get("batchSize", 1024)))
        if [self.batch_key(r) for r in groups] != plan["approval"]:
            raise ValueError("Stale preview")
        if not journal.exists():
            atomic(journal, json.dumps(plan).encode())
        elif json.loads(journal.read_bytes()) != plan:
            raise ValueError("Journal mismatch")

        def confirmed(key):
            return journal.parent / (journal.name + ".batches") / (key + ".json")

        pending = []
        for group, key in zip(groups, plan["approval"], strict=True):
            checkpoint()
            pos = [r[:3] for r in group]
            before = self.snapshot(pos)
            if confirmed(key).exists():
                if before != json.loads(confirmed(key).read_text()):
                    raise RuntimeError("Conflict on previously confirmed batch")
                continue
            # An interrupted reply cannot establish ownership. If the whole batch
            # already matches, keep it untouched and exclude it from future undo.
            uncertain = confirmed(key).with_suffix(".uncertain")
            if uncertain.exists() and all(
                equal(s, row[4]) for s, row in zip(before, group, strict=True)
            ):
                atomic(
                    confirmed(key).with_suffix(".preserve"), json.dumps(pos).encode()
                )
                atomic(confirmed(key), json.dumps(before).encode())
                continue
            if any(s != r[3] for s, r in zip(before, group, strict=True)):
                raise RuntimeError("Conflict. Reconcile with a new preview.")
            if self.cap["mode"] in ("fabric", "paper"):
                rpc(
                    "world",
                    "check",
                    self.spool,
                    server=self.id,
                    dimension=plan["dimension"],
                    rows=group,
                    approval=key,
                )
            pending.append((group, key))
        for group, key in pending:
            checkpoint()
            if before_batch is not None:
                before_batch()
            uncertain = confirmed(key).with_suffix(".uncertain")
            atomic(uncertain, key.encode())
            rpc(
                "world",
                "apply",
                self.spool,
                server=self.id,
                dimension=plan["dimension"],
                rows=group,
                approval=key,
            )
            after = self.snapshot([r[:3] for r in group])
            if not all(equal(s, r[4]) for s, r in zip(after, group, strict=True)):
                raise RuntimeError("Readback mismatch")
            atomic(confirmed(key), json.dumps(after).encode())
            uncertain.unlink(missing_ok=True)
            atomic(journal.with_suffix(".progress"), key.encode())
        return len(plan["rows"])

    def reverse(self, journal):
        plan = json.loads(journal.read_bytes())
        if plan["server"] != self.id:
            raise ValueError("Wrong destination")
        desired = {}
        protected = []
        if plan["dimension"] != self.cap["dimension"]:
            raise ValueError("Wrong dimension")
        groups = list(chunks(plan["rows"], plan.get("batchSize", 1024)))
        if [self.batch_key(rows) for rows in groups] != plan["approval"]:
            raise ValueError("Stale journal scope")
        for group in groups:
            receipt = (
                journal.parent
                / (journal.name + ".batches")
                / (self.batch_key(group) + ".json")
            )
            if not receipt.exists() or receipt.with_suffix(".preserve").exists():
                protected.extend(row[:3] for row in group)
                continue
            for row, now, placed in zip(
                group,
                self.snapshot([r[:3] for r in group]),
                json.loads(receipt.read_text()),
                strict=True,
            ):
                if now == placed:
                    desired[tuple(row[:3])] = (now, row[3])
                elif now != row[3]:
                    protected.append(row[:3])
        rev = self.plan(
            {p: v[1] for p, v in desired.items()}, {p: v[0] for p, v in desired.items()}
        )
        rev["protected"] = protected
        return rev


def paste(blocks, anchor, folder):
    w = World()
    if w.cap["mode"] != "studio":
        raise RuntimeError("Dedicated studio only")
    desired = {
        tuple(a + b for a, b in zip(p, anchor, strict=True)): v
        for p, v in blocks.items()
    }
    plan = w.plan(desired)
    return w.execute(plan, folder / (uuid.uuid4().hex + ".json"))


def we_test(file, anchor, angle=0):
    """Submit WorldEdit commands in the isolated Studio only. Verify placement independently."""
    import shutil

    from .codec import load
    from .design import rot, turn

    if angle not in (0, 90, 180, 270):
        raise ValueError("Quarter turns only")
    data, origin, size = load(file)
    if max(size) > 160 or len(data) > 120000:
        raise ValueError("Use a smaller test lot")
    expected = {}
    for (x, y, z), state in data.items():
        x, z = rot(x, z, angle // 90)
        expected[x + anchor[0], y + anchor[1], z + anchor[2]] = turn(state, angle // 90)
    w = World()
    if w.cap["mode"] != "studio":
        raise PermissionError()
    name = "bbb_" + uuid.uuid4().hex
    copy = ROOT / "bridge/run/config/worldedit/schematics" / (name + ".schem")
    shutil.copyfile(file, copy)
    pose([v + 0.5 for v in anchor])
    time.sleep(0.5)
    rpc("client", "we", name=name, angle=angle, timeout=40)
    actual = w.snapshot(expected)
    errors = [
        (p, expected[p], s)
        for p, s in zip(expected, actual, strict=True)
        if not equal(s, expected[p])
    ]
    return dict(
        angle=angle,
        anchor=anchor,
        blocks=len(data),
        differences=len(errors),
        sample=errors[:3],
    )
