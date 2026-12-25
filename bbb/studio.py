"""Operate only a paired local test world. Never issue movement in observer mode."""

import time
from pathlib import Path

from . import codec, world


class Lab:
    def __init__(self, spool):
        self.root = Path(spool)
        self.w = world.World(self.root, dimension="minecraft:overworld")
        client = self.client("cap")
        mode = self.w.cap["mode"]
        if not (
            (
                mode == "studio"
                and client["mode"] == "studio"
                and self.w.id == client["server"] == "studio"
            )
            or (
                mode == "paper"
                and self.w.cap.get("lab")
                and client["mode"] == "inspector"
                and client["server"].startswith("127.0.0.1:")
            )
        ):
            raise PermissionError("No paired Studio")

    def client(self, op, **args):
        return world.rpc("client", op, self.root, **args)

    def pose(self, at, yaw=0, pitch=0, walk=False):
        world.rpc(
            "world",
            "pose",
            self.root,
            server=self.w.id,
            dimension=self.w.cap["dimension"],
            at=at,
            yaw=yaw,
            pitch=pitch,
            walk=walk,
            time=3300,
        )

    def capture(self, at=None, yaw=0, pitch=0):
        if at is not None:
            self.pose(at, yaw, pitch)
        return world.capture(spool=self.root)

    def walk(self, points):
        if not 2 <= len(points) <= 1000:
            raise ValueError("Invalid path")
        self.pose(points[0], walk=True)
        time.sleep(0.35)
        ticks = 90 + len(points) * 16
        result = self.client(
            "walk", points=points[1:], ticks=ticks, timeout=ticks / 10 + 15
        )
        result["end"] = self.client("cap")["position"]
        result["passed"] &= all(
            abs(x - y) < 0.69 for x, y in zip(result["end"], points[-1], strict=True)
        )
        return result


def run(
    p,
    r,
    lab,
    anchor,
    destination,
    *,
    resume=None,
    verify=False,
    checkpoint=lambda: None,
    cam=None,
):
    """Apply to a vacant lab plot and keep evidence scoped to the exact variant."""
    import json
    import shutil
    import uuid

    from . import operations, palette
    from .store import pack, valid

    w = lab.w
    r, s = p.revision(r)
    if not p.check(r)["passed"]:
        raise ValueError("Invalid geometry")
    info = palette.resolve(p, r, w, destination)
    data, origin, size = palette.read(p, info["variant"], w)
    desired = operations.shift(data, anchor)
    trial = valid(resume or uuid.uuid4().hex)
    folder = p.path(r) / "labs" / trial
    folder.mkdir(parents=True, exist_ok=True)
    journal = folder / "journal.json"
    path = folder / "report.json"
    details = dict(
        revision=r,
        variant=info["variant"],
        destination=destination,
        anchor=anchor,
        trial=trial,
    )

    def persist():
        codec.atomic(path, pack(report).encode())

    def differences():
        return [
            [*pos, desired[pos], s]
            for pos, s in zip(desired, w.snapshot(desired), strict=True)
            if not world.equal(s, desired[pos])
        ]

    if path.exists():
        report = json.loads(path.read_bytes())
        if any(report[k] != v for k, v in details.items()):
            raise ValueError("Trial mismatch")
    elif verify:
        raise ValueError("Trial missing")
    else:
        report = dict(
            **details,
            version=w.cap["version"],
            blocks=len(data),
            routes={},
            passed=False,
            baselineMspt=w.cap.get("mspt"),
            started=time.time(),
        )
        persist()
    if verify:
        diff = differences()
        report.update(recheck=time.time(), differences=len(diff), sample=diff[:16])
        report["passed"] = report["passed"] and not diff
        persist()
        return p.record(r, "recheck" if report["passed"] else "blocked", report)
    p.record(
        r,
        "blocked",
        dict(variant=info["variant"], reason="Lab validation incomplete", routes={}),
    )
    report["passed"] = False
    report["routes"] = {}
    report.pop("recheck", None)
    persist()
    start = time.monotonic()
    if journal.exists():
        plan = json.loads(journal.read_text())
    else:
        plan = w.plan(desired, {})
    checkpoint()
    if plan["conflicts"]:
        raise PermissionError("LAB_OCCUPIED: choose a vacant plot")
    w.execute(plan, journal, checkpoint=checkpoint)
    report.update(
        applySeconds=time.monotonic() - start,
        afterMspt=world.World(w.spool, dimension=w.cap["dimension"]).cap.get("mspt"),
    )
    diff = differences()
    if diff:
        report.update(differences=len(diff), sample=diff[:16], passed=False)
        persist()
        raise ValueError("World mismatch " + str(diff[:3]))

    def add(pt):
        return [i + j for i, j in zip(anchor, pt, strict=True)]

    cam = cam or {}
    at = cam.get("at", [size[0] * 0.8, size[1] * 0.85, -size[2] * 0.96])
    shutil.copy(
        lab.capture(add(at), cam.get("yaw", 27), cam.get("pitch", 18)),
        folder / "overview.png",
    )
    report["capture"] = str(folder / "overview.png")
    paths = json.loads((p.path(r) / "paths.json").read_text())
    for key, points in paths.items():
        valid(key)
        checkpoint()
        route = s.get("waypoints", {}).get(key, points)
        if not route or route[-1] != points[-1] or points[0] not in route[:4]:
            raise ValueError("Route endpoints")
        result = lab.walk(list(map(add, route)))
        codec.atomic(folder / (key + ".json"), pack(result).encode())
        shutil.copy(lab.capture(), folder / (key + ".png"))
        report["routes"][key] = dict(
            passed=result["passed"], reached=result["reached"], end=result["end"]
        )
        persist()
    checkpoint()
    diff = differences()
    checkpoint()
    report.update(
        finished=time.time(),
        sample=diff[:16],
        differences=len(diff),
        passed=bool(paths)
        and not diff
        and all(v["passed"] for v in report["routes"].values()),
    )
    persist()
    return p.record(r, "verified" if report["passed"] else "blocked", report)
