"""Test only the isolated copies of the previously accepted Valdoria worlds."""

import json, shutil, sys, time
from pathlib import Path
from collections import deque
from bbb import store, codec, operations, world, studio, palette

BASE = Path("local/v1").resolve()
TRIAL = BASE / "tower-proof"
SOURCE = BASE / "projects/Valdoria512/revisions/1/districts"
NEW = BASE / "revised2-projects/RevisedCity/revisions/1/districts"


def read(path):
    return json.loads(path.read_bytes())


def records():
    old, new = (read(f / "manifest.json") for f in (SOURCE, NEW))
    receipt = read(BASE / "revised-receipt.json")
    if (
        len(new["tiles"]) != 64
        or receipt["sha256"] != store.hash_file(NEW / "city.zip")
        or new["blocks"] != 1090541
    ):
        raise ValueError("Unexpected fixture")
    changes = {row["name"]: row for row in receipt["changes"]}
    if set(changes) != {"3_3", "4_3"}:
        raise ValueError("Unexpected edits")
    for k, (a, b) in enumerate(zip(old["tiles"], new["tiles"], strict=True)):
        i, j = k % 8, k // 8
        name = f"{i}_{j}"
        t = [64 * i, 0, 64 * j]
        if (
            a["tile"] != [i, j]
            or b["tile"] != [i, j]
            or a["translation"] != t
            or b["translation"] != t
        ):
            raise ValueError("Unexpected location")
        for folder, entry in [(SOURCE, a), (NEW, b)]:
            if store.hash_file(folder / name / "build.schem") != entry["hash"]:
                raise ValueError("Source changed")
        delta = {}
        if a["hash"] != b["hash"]:
            change = changes[name]
            before, after = (
                codec.load(f / name / "build.schem")[0] for f in (SOURCE, NEW)
            )
            delta = {p: s for p, s in before.items() if p not in after}
            if (
                len(delta) != 33
                or any(before.get(p) != v for p, v in after.items())
                or [[*q, delta[q], None] for q in sorted(delta)] != change["edits"]
                or b["hash"] != change["hash"]
            ):
                raise ValueError("Changed delta")
        elif name in changes:
            raise ValueError("Missing delta")
        yield name, b, [t[0] - 256, -58, t[2] - 256], delta


def connect(kind):
    if kind not in ("fabric", "paper"):
        raise ValueError(kind)
    paper = kind == "paper"
    path = TRIAL / kind / ("spool" if paper else "bbb")
    if path.resolve() != path or store.HOME != NEW.parents[3]:
        raise PermissionError("Use dedicated test copies")
    lab = studio.Lab(path)
    if paper:
        if (
            lab.w.id != "paper-lab"
            or not lab.w.cap.get("lab")
            or lab.w.cap["version"] != "26.3"
            or lab.client("cap")["server"] != "127.0.0.1:25693"
            or lab.w.cap["regions"]
            != [dict(min=[-256, -62, -256], max=[255, 100, 255], mode="auto")]
        ):
            raise PermissionError("Urban laboratory required")
    elif (
        lab.w.id != "studio"
        or lab.w.cap["mode"] != "studio"
        or lab.w.cap["version"] != "1.21.1"
    ):
        raise PermissionError("Studio required")
    return lab


def route(blocks, goal, anchor):
    def valid(p):
        x, z = p
        return (
            5 <= x <= 21
            and 5 <= z <= 21
            and (x, 0, z) in blocks
            and all((x, h, z) not in blocks for h in (1, 2))
        )

    start = (13, 13)
    queue = deque([[start]])
    seen = {start}
    while queue:
        path = queue.popleft()
        x, z = path[-1]
        if path[-1] == goal:
            return [
                [anchor[0] + i + 0.5, anchor[1] + 1, anchor[2] + j + 0.5]
                for i, j in path
            ]
        for q in [(x, z - 1), (x, z + 1), (x + 1, z), (x - 1, z)]:
            if q not in seen and valid(q):
                seen.add(q)
                queue.append(path + [q])
    raise ValueError("Blocked route")


def run(mode, kind):
    if mode not in ("apply", "verify", "walk"):
        raise ValueError(mode)
    tiles = list(records())
    lab = connect(kind)
    target = TRIAL / kind / "evidence"
    target.mkdir(exist_ok=True)
    failures = []
    for name, tile, anchor, delta in tiles:
        if not delta and mode != "verify":
            continue
        lab.pose([anchor[0] + 32, -10, anchor[2] + 32], pitch=70)
        path = NEW / name / "build.schem"
        sha = tile["hash"]
        if kind == "paper":
            child = store.Project(tile["project"])
            try:
                variant = palette.resolve(child, tile["revision"], lab.w, "tower-paper")
                if (
                    variant["source"] != sha
                    or variant["pending"]
                    or variant["substitutions"]
                ):
                    raise ValueError("Unexpected registry")
                sha = variant["sha256"]
                blocks = palette.read(
                    child, variant["variant"], lab.w, revision=tile["revision"]
                )[0]
            finally:
                child.db.close()
        else:
            blocks = codec.load(path)[0]
        removed = operations.shift(delta, anchor)
        if mode == "apply":
            journal = target / (name + ".journal")
            plan = (
                read(journal)
                if journal.exists()
                else lab.w.plan(dict.fromkeys(removed, codec.AIR), removed)
            )
            if (
                plan["conflicts"]
                or len(plan["rows"]) != len(removed)
                or any(
                    removed.get(tuple(q[:3])) != q[3] or q[4] != codec.AIR
                    for q in plan["rows"]
                )
            ):
                raise RuntimeError("Unexpected state in copied world")
            lab.w.execute(plan, journal)
        expected = operations.shift(blocks, anchor)
        expected.update(dict.fromkeys(removed, codec.AIR))
        errors = [
            [*q, v, expected[q]]
            for q, v in zip(expected, lab.w.snapshot(expected), strict=True)
            if not world.equal(v, expected[q])
        ]
        result = dict(
            mode=mode,
            platform=kind,
            version=lab.w.cap["version"],
            base=tile["hash"],
            target=sha,
            blocks=len(blocks),
            air=len(removed),
            differences=len(errors),
            sample=errors[:3],
        )
        codec.atomic(target / (name + "." + mode), store.pack(result).encode())
        print(name, len(blocks), len(removed), len(errors), flush=True)
        if errors:
            failures.append(name)
    if failures:
        raise ValueError(failures)
    if mode == "apply":
        return
    for name, tile, anchor, delta in tiles:
        if not delta:
            continue
        blocks = codec.load(NEW / name / "build.schem")[0]
        for label, goal in [
            ("shelf", (13, 6)),
            ("nw", (6, 6)),
            ("ne", (20, 6)),
            ("sw", (6, 20)),
            ("se", (20, 20)),
        ]:
            path = route(blocks, goal, anchor)
            result = lab.walk(path)
            print(name, label, result["passed"], flush=True)
            codec.atomic(
                target / (name + "-" + label + ".json"),
                store.pack(dict(result, path=path)).encode(),
            )
            if not result["passed"]:
                failures.append([name, label])
        for label, x, z, yaw in [
            ("shelf", 13.5, 13.5, 180),
            ("corner", 10.5, 10.5, 135),
        ]:
            lab.pose([anchor[0] + x, -56.85, anchor[2] + z], yaw=yaw, pitch=4)
            time.sleep(1)
            shutil.copyfile(lab.capture(), target / (name + "-" + label + ".png"))
    if failures:
        raise RuntimeError(failures)


if __name__ == "__main__":
    run(*sys.argv[1:])
