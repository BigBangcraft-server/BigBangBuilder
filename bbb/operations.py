"""Reconciliation and Studio orchestration. No live destination is auto-enrolled."""

from . import locking as fcntl
import json
import shutil
import uuid
from contextlib import contextmanager

from . import codec, palette, policy, world, terrain
from .store import HOME, pack, valid


def destination_config(name):
    return json.loads((HOME.parent / "destinations.json").read_text())[valid(name)]


def target(name):
    cfg = destination_config(name)
    if cfg["mode"] == "lab":
        from .studio import Lab

        lab = Lab(policy.local_folder(cfg))
        if (
            cfg["server"] != lab.w.id
            or cfg.get("dimension", lab.w.cap["dimension"]) != lab.w.cap["dimension"]
        ):
            raise PermissionError("Wrong lab")
        return lab.w
    if cfg["mode"] == "fabric" and cfg.get("dimension") not in world.FABRIC_DIMENSIONS:
        raise PermissionError("Explicit Fabric dimension required")
    endpoint = world.World(
        policy.local_folder(cfg),
        cfg["mode"] == "observe",
        dimension=cfg.get("dimension"),
    )
    if (
        cfg["mode"] not in ("fabric", "paper", "observe")
        or (cfg["mode"] != "observe" and endpoint.cap.get("protocol") != 2)
        or endpoint.id != cfg["server"]
        or endpoint.cap["mode"] != cfg["mode"]
        or endpoint.cap["dimension"] != cfg.get("dimension", "minecraft:overworld")
    ):
        raise PermissionError("Wrong destination")
    return endpoint


def shift(data, anchor):
    return {
        tuple(x + y for x, y in zip(p, anchor, strict=True)): s for p, s in data.items()
    }


def coords(p, r, anchor):
    blocks, origin, size = codec.load(p.file(r))
    return shift(blocks, anchor)


def plan_path(p, key):
    return p.dir / "preview" / (valid(key) + ".json")


def explain(p, plan, extra):
    extra["operation"] = uuid.uuid4().hex
    key = world.digest(pack([plan, extra]).encode())
    codec.atomic(plan_path(p, key), pack(dict(plan=plan, extra=extra)).encode())
    return dict(
        preview=key,
        dimension=plan["dimension"],
        server=plan["server"],
        blocks=len(plan["rows"]),
        sample=plan["rows"][:8],
        approvals=plan["approval"],
        conflicts=len(plan["conflicts"]),
        protected=len(plan.get("protected", [])),
        file=str(plan_path(p, key)),
    )


def endpoint_id(w):
    """Pin the local folder as well as the advertised name and dimension."""
    return world.digest(
        pack([str(w.spool.resolve()), w.id, w.cap["dimension"], w.cap["mode"]]).encode()
    )


def binding(p, w):
    # Adding an approval for this preview or fluctuating tick time must not
    # invalidate the decision. Scope, mode, region and catalog changes must.
    scope = {k: v for k, v in policy.config(p).items() if k != "approved"}
    caps = {
        k: w.cap.get(k)
        for k in ("protocol", "version", "dataVersion", "lab", "regions")
    }
    if w.cap.get("scopedBatch"):
        caps["scopedBatch"] = True
    return world.digest(pack([endpoint_id(w), scope, caps]).encode())


def verified_plan(p, key):
    obj = json.loads(plan_path(p, key).read_text())
    plan, info = obj["plan"], obj["extra"]
    if world.digest(pack([plan, info]).encode()) != key:
        raise ValueError("Preview changed")
    return plan, info


def check_binding(p, w, info):
    if info.get("binding") != binding(p, w):
        raise PermissionError("PREVIEW_SCOPE_CHANGED")


def preview(p, r, destination, anchor, baseline=None, *, batch_limit=None):
    if len(anchor) != 3 or any(type(v) is not int for v in anchor):
        raise ValueError("Use an integer XYZ anchor")
    w = target(destination)
    if w.channel != "world":
        raise PermissionError("Observer has no write access")
    r = p.revision(r)[0]
    variant = (
        palette.resolve(p, r, w, destination) if w.cap.get("protocol") == 2 else None
    )
    if variant and variant["pending"]:
        raise ValueError("MATERIAL_UNAVAILABLE")
    policy.verify(p, r, variant)
    desired = (
        shift(palette.read(p, variant["variant"], w)[0], anchor)
        if variant
        else coords(p, r, anchor)
    )
    baseline_hash = None
    prev = {}
    terrain.intervention(p, r, w, anchor, desired, prev)
    if baseline:
        prior_bytes = (p.dir / "applied" / (valid(baseline) + ".json")).read_bytes()
        prior = json.loads(prior_bytes)
        baseline_hash = world.digest(prior_bytes)
        if (
            prior["destination"] != destination
            or prior["anchor"] != anchor
            or prior.get("undo")
            or prior.get("project", p.name) != p.name
            or prior.get("endpoint", endpoint_id(w)) != endpoint_id(w)
        ):
            raise ValueError("Wrong baseline")
        prev.update({tuple(row[:3]): row[3] for row in prior["snapshot"]})
        for x, y, z, _ in prior["snapshot"]:
            desired.setdefault((x, y, z), codec.AIR)
    # New construction only occupies empty positions. Existing edits must not be overwritten.
    plan = (
        w.plan(desired, prev)
        if batch_limit is None
        else w.plan(desired, prev, batch_limit=batch_limit)
    )
    result = explain(
        p,
        plan,
        dict(
            destination=destination,
            anchor=anchor,
            revision=r,
            undo=False,
            variant=variant,
            project=p.name,
            endpoint=endpoint_id(w),
            binding=binding(p, w),
            baseline=baseline,
            baseline_hash=baseline_hash,
            **({"timelapse": True} if batch_limit is not None else {}),
        ),
    )
    result.update(variant=variant, project_policy=policy.config(p)["mode"])
    return result


def apply(p, key, *, before_batch=None):
    plan, info = verified_plan(p, key)
    w = target(info["destination"])
    with (
        (p.dir / "apply.lock").open("a") as handle,
        (w.spool / "apply.lock").open("a") as guard,
    ):
        fcntl.flock(guard, fcntl.LOCK_EX)
        fcntl.flock(handle, fcntl.LOCK_EX)
        check_binding(p, w, info)
        receipt = p.dir / "applied" / (key + ".json")
        if receipt.exists():
            return dict(preview=key, already_applied=True)
        journal = p.dir / "history" / (key + ".json")
        variant = info.get("variant")
        if info.get("project", p.name) != p.name:
            raise PermissionError("Wrong project")
        if not info["undo"]:
            policy.verify(p, info["revision"], variant, key)
            if variant:
                desired = shift(
                    palette.read(p, variant["variant"], w)[0], info["anchor"]
                )
            else:
                desired = coords(p, info["revision"], info["anchor"])
            terrain.intervention(p, info["revision"], w, info["anchor"], desired, {})
            if info.get("baseline"):
                prior = (
                    p.dir / "applied" / (valid(info["baseline"]) + ".json")
                ).read_bytes()
                if world.digest(prior) != info["baseline_hash"]:
                    raise ValueError("BASELINE_CHANGED")
            # execute() preflights changed positions. Also guard shared and
            # previously owned positions that required no write at preview time.
            changed = {tuple(row[:3]) for row in plan["rows"]}
            unchanged = [pos for pos in desired if pos not in changed]
            for batch in world.chunks(unchanged):
                if any(
                    not world.equal(s, desired[pos])
                    for pos, s in zip(batch, w.snapshot(batch), strict=True)
                ):
                    raise RuntimeError("PREVIEW_STATE_CHANGED")
        else:
            cfg = policy.config(p)
            if cfg["mode"] == "review" and key not in cfg.get("approved", []):
                raise PermissionError("HUMAN_APPROVAL_PENDING")
        n = (
            w.execute(plan, journal)
            if before_batch is None
            else w.execute(plan, journal, before_batch=before_batch)
        )
        snap = []
        if not info["undo"]:
            protected = set(map(tuple, plan.get("protected", [])))
            for marker in journal.with_name(journal.name + ".batches").glob(
                "*.preserve"
            ):
                protected.update(map(tuple, json.loads(marker.read_text())))
            for pos, s in zip(desired, w.snapshot(desired), strict=True):
                if not world.equal(s, desired[pos]):
                    raise RuntimeError("External changes, inspect snapshot")
                if pos not in protected:
                    snap.append([*pos, s])
        codec.atomic(receipt, pack(dict(info, snapshot=snap)).encode())
        return p.record(
            info["revision"],
            "published" if not info["undo"] else "reverted",
            dict(preview=key, count=n, destination=info["destination"]),
        )


def reverse(p, key):
    original, meta = verified_plan(p, key)
    w = target(meta["destination"])
    if meta.get("endpoint", endpoint_id(w)) != endpoint_id(w):
        raise PermissionError("DESTINATION_CHANGED")
    journal = p.dir / "history" / (key + ".json")
    if json.loads(journal.read_bytes()) != original:
        raise ValueError("Journal mismatch")
    return explain(
        p,
        w.reverse(journal),
        dict(
            meta, undo=True, source=key, endpoint=endpoint_id(w), binding=binding(p, w)
        ),
    )


def validate(p, r, anchor, cam, *, checkpoint=lambda: None):
    with world.exclusive():
        checkpoint()
        p.record(
            r,
            "blocked",
            dict(reason="Studio validation in progress or interrupted", routes={}),
        )
        try:
            return _validate(p, r, anchor, cam, checkpoint)
        except Exception as e:
            p.record(r, "blocked", dict(reason=str(e), routes={}))
            raise


def _validate(p, r, anchor, cam, checkpoint):
    if not p.check(r)["passed"]:
        raise RuntimeError("Fix geometry before Studio")
    _, spec = p.revision(r)
    if codec.length(spec["size"]) > 600000:
        raise ValueError("Test by district")
    world.start()
    w = world.World()
    if w.cap["mode"] != "studio":
        raise PermissionError()
    folder = p.path(r) / "studio" / uuid.uuid4().hex
    folder.mkdir(parents=True)
    desired = coords(p, r, anchor)
    _, o, size = codec.load(p.file(r))
    # The Studio exclusively owns these experimental volumes. Clear stale blocks from past variants.
    for x in range(size[0]):
        for y in range(size[1]):
            for z in range(size[2]):
                desired.setdefault(
                    (anchor[0] + x + o[0], anchor[1] + y + o[1], anchor[2] + z + o[2]),
                    codec.AIR,
                )
    if len(desired) > 600000:
        raise ValueError("Test by district")
    plan = w.plan(desired)
    checkpoint()
    w.execute(plan, folder / "journal.json")

    def add(pt):
        return [x + y for x, y in zip(pt, anchor, strict=True)]

    at = cam.get("at", [size[0] * 1.1, size[1] * 0.62, -max(size[1], size[2]) * 1.12])
    shot = world.capture(
        add(at), cam.get("yaw", 24), cam.get("pitch", 8), cam.get("time", 3200)
    )
    shutil.copy(shot, folder / "overview.png")
    report = dict(
        revision=r,
        anchor=anchor,
        capture=str(folder / "overview.png"),
        routes={},
        passed=True,
    )
    paths = json.loads((p.path(r) / "paths.json").read_text())
    _, spec = p.revision(r)
    for key, path in paths.items():
        checkpoint()
        valid(key)
        trace = spec.get("waypoints", {}).get(key, path)
        if (
            not trace
            or trace[-1] != path[-1]
            or (trace[0] != path[0] and path[0] not in trace[:4])
        ):
            raise ValueError("Route endpoints do not match " + key)
        path = trace
        data = world.walk(list(map(add, path)))
        codec.atomic(folder / (key + ".json"), pack(data).encode())
        shutil.copy(world.capture(), folder / (key + ".png"))
        report["routes"][key] = dict(reached=data["reached"], passed=data["passed"])
        report["passed"] &= data["passed"]
    checkpoint()
    if not paths:
        report.update(passed=False, reason="Specify at least one route")
    codec.atomic(folder / "report.json", pack(report).encode())
    return p.record(r, "verified" if report["passed"] else "blocked", report)


@contextmanager
def paired_lab(destination):
    from . import studio

    cfg = json.loads((HOME.parent / "destinations.json").read_text())[
        valid(destination)
    ]
    if cfg.get("mode") != "lab":
        raise PermissionError("Explicit lab enrollment required")
    lab = studio.Lab(policy.local_folder(cfg))
    if lab.w.id != cfg["server"]:
        raise PermissionError("Lab changed")
    with (lab.root / "studio.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield lab


def lab_test(
    p, r, destination, anchor, trial=None, verify=False, *, checkpoint=lambda: None
):
    from . import studio

    with paired_lab(destination) as lab:
        checkpoint()
        return studio.run(
            p,
            r,
            lab,
            anchor,
            destination,
            resume=trial,
            verify=verify,
            checkpoint=checkpoint,
        )
