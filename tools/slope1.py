"""Disposable Studio fixture outside the urban plot. Refuse any occupied fixture."""

import time, shutil, json
from pathlib import Path
from bbb import studio, store, codec, terrain, regions, operations, world, procedural


def run():
    root = Path("local/v1/urban").resolve()
    out = root / "proof"
    l = studio.Lab(root / "bbb")
    w = l.w
    if w.id != "studio" or w.cap["mode"] != "studio" or w.cap["version"] != "1.21.1":
        raise PermissionError("Isolated Fabric lab only")
    a = [366, -56, 346]
    l.pose([366, -24, 346])
    time.sleep(1)
    ground = {}
    for x in range(-24, 25):
        for z in range(-15, 31):
            cap = -60 + (x + 24) // 7
            for y in range(-60, cap + 1):
                ground[366 + x, y, 346 + z] = (
                    "minecraft:grass_block" if y == cap else "minecraft:dirt"
                )
    garden = {(344, -59, z): "minecraft:gold_block" for z in range(340, 352)}
    ground.update(garden)
    setup = out / "slope-fixture.json"
    if not setup.exists():
        if set(w.snapshot(ground)) != {codec.AIR}:
            raise PermissionError("Plot occupied")
        w.execute(w.plan(ground, {}), setup)
    if not all(
        world.equal(now, v)
        for now, v in zip(w.snapshot(ground), ground.values(), strict=True)
    ):
        raise ValueError("Fixture mismatch")
    l.pose([409, -34, 306], yaw=37, pitch=20)
    time.sleep(1)
    shutil.copyfile(l.capture(), out / "slope-before.png")
    p = store.Project("SlopeCentre")
    item = procedural.register(
        p, Path("examples/centro.py").read_text(), dict(courtyard=True, tower=22)
    )
    r = procedural.select(p, 0, "base", item["id"])
    p.build(r)
    assert codec.load(p.file(r))[0] == codec.load(store.Project("CentroV1").file(5))[0]
    snap = terrain.capture(p, w, [342, -62, 331], [390, -20, 376])
    lim = dict(protect=[[344, 340, 344, 351]], support=2, fill=8, cut=8, budget=12000)
    rev = terrain.adapt(p, r, "site", snap["snapshot"], a, lim)
    p.build(rev)
    check = p.check(rev)
    assert check["passed"]
    delivery = regions.split(p, rev, 16, 16)
    desired = operations.shift(codec.load(p.file(rev))[0], a)
    prev = {}
    terrain.intervention(p, rev, w, a, desired, prev)
    assert operations.shift(dict(regions.assemble(delivery["package"])), a) == desired
    plan = w.plan(desired, prev)
    if plan["conflicts"]:
        raise ValueError(plan["conflicts"][:3])
    w.execute(plan, out / "slope-build.json")
    diff = [
        pt
        for pt, v in zip(desired, w.snapshot(desired), strict=True)
        if not world.equal(v, desired[pt])
    ]
    protected = all(
        world.equal(v, garden[pt])
        for pt, v in zip(garden, w.snapshot(garden), strict=True)
    )
    report = dict(
        snapshot=snap,
        regions=delivery["regions"],
        base=len(codec.load(p.file(r))[0]),
        compiled=delivery["blocks"],
        excavated=delivery["cuts"],
        soil_replaced=len(prev),
        differences=len(diff),
        reserved=len(garden),
        preserved=protected,
        geometry=check,
    )
    print(report, flush=True)
    (out / "slope.json").write_text(json.dumps(report, indent=2))
    assert not diff and protected
    for label, pt, yaw, pitch in [
        ("slope-after", [409, -34, 306], 37, 20),
        ("slope-garden", [333, -44, 318], -44, 14),
    ]:
        l.pose(pt, yaw=yaw, pitch=pitch)
        time.sleep(1)
        shutil.copyfile(l.capture(), out / (label + ".png"))
    print(l.client("stop"))


if __name__ == "__main__":
    run()
