import time

import pytest

from bbb import codec, design, render, store, world
from examples.porto import harbor, lighthouse


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "HOME", tmp_path)
    monkeypatch.setenv("BBB_HOME", str(tmp_path))
    return store.Project("test")


def test_multi_byte_palette(tmp_path):
    states = sorted(
        x
        for x in codec.ids()
        if x.endswith(
            (
                "_wool",
                "_planks",
                "_concrete",
                "_terracotta",
                "_stained_glass",
                "_block",
                "_ore",
                "_bricks",
            )
        )
        and x != "air"
    )
    assert len(states) > 128
    blocks = {(i, 0, 0): codec.state(k) for i, k in enumerate(states)}
    codec.dump(tmp_path / "sample.schem", blocks, (-10, -1, -5), (512, 4, 10))
    assert codec.load(tmp_path / "sample.schem")[0] == blocks
    for malformed in (b"\x80", b"\x80" * 8, b"\x00\x01"):
        with pytest.raises(ValueError):
            codec.decode(malformed, 1)


def test_export_and_pick(project):
    p = project
    r = p.save(0, lighthouse(), "first")
    assert p.save(0, lighthouse(), "first") == r
    assert p.build(r)["blocks"] > 3000
    assert p.check(r)["passed"]
    v = p.view(r, res=240, samples=2)
    hit = render.pixel(v["view"], 120, 120)
    assert hit and hit["component"] == p.owners(r)[tuple(hit["xyz"])]
    assert render.pixel(v["view"], 0, 0) is None
    with pytest.raises(ValueError):
        p.save(0, lighthouse(), "another")
    assert (p.path(r) / "design.json").exists()
    p.edit(
        r,
        dict(id="manual", kind="blocks", rows=[[0, 0, 0, "gold_block"]]),
        "manual",
        True,
    )
    r = p.edit(2, {"id": "path", "block": "cobblestone"}, "replace")
    p.build(r)
    assert codec.load(p.file(r))[0][0, 0, 0] == "minecraft:gold_block"


def test_geometry_regression(project):
    p = project
    r = p.save(0, lighthouse(), "r1")
    p.build(r)
    r = p.edit(
        r, {"kind": "blocks", "id": "barrier", "rows": [[0, 0, 0, "stone"]]}, "r2", True
    )
    p.build(r)
    assert not p.check(r)["passed"]
    with pytest.raises(ValueError):
        p.review(r, "all", True, True, "blocked", "bad")


def test_selection(project):
    p = project
    r = p.save(0, lighthouse(), "start")
    p.build(r)
    p.view(r, res=96, samples=1)
    with pytest.raises(ValueError):
        p.review(r, "all", True, True, "no test", "1")
    p.record(r, "verified", {"passed": True})
    first = p.review(r, "all", True, True, "observed", "1")
    assert first["winner"] == r
    for n in range(3):
        x = p.review(r, "all", False, True, "no change", str(n + 2))
        assert x["streak"] == n + 1 and x["winner"] == r
    with pytest.raises(ValueError):
        p.review(r, "all", True, True, "late", "5")


def test_city(project):
    p = project
    r = p.save(0, harbor(), "start")
    p.build(r)
    assert all(p.check(r)["routes"].values())
    with pytest.raises(ValueError):
        design.city(
            [{"id": "A", "at": [0, 0, 0]}, {"id": "B", "at": [2, 0, 2]}],
            [],
            [-9, 0, -9],
            [20] * 3,
        )
    assert design.turn("stairs[facing=north]", 1) == "stairs[facing=east]"
    assert design.turn("log[axis=z]", 3) == "log[axis=x]"


def test_worker_resume(project):
    p = project
    r = p.save(0, lighthouse(), "start")
    p.enqueue(r, "build", {}, "build-v1")
    for i in range(200):
        j = p.job("build-v1", "status")
        if j["state"] == "done":
            break
        time.sleep(0.05)
    assert j["state"] == "done", j
    assert p.job("build-v1", "resume")["state"] == "done"
    assert store.Project("test").check(1)["passed"]


@pytest.fixture
def mockworld(monkeypatch, tmp_path):
    blocks = {}

    def fake(channel, op, spool, **params):
        if op == "cap":
            return dict(
                mode="fabric", server="fixture", dimension="minecraft:overworld"
            )
        if op == "read":
            return dict(
                states=[blocks.get(tuple(p), codec.AIR) for p in params["rows"]]
            )
        if op == "apply":
            for x, y, z, prev, v in params["rows"]:
                assert blocks.get((x, y, z), codec.AIR) == prev
                blocks[x, y, z] = v
            return {}

    monkeypatch.setattr(world, "rpc", fake)
    return blocks, world.World(tmp_path)


def test_conflict_and_undo(mockworld, tmp_path):
    d, w = mockworld
    a = (0, 0, 0)
    b = (1, 0, 0)
    plan = w.plan({a: "minecraft:stone", b: "minecraft:stone"}, {})
    d[a] = "minecraft:gold_block"
    with pytest.raises(RuntimeError):
        w.execute(plan, tmp_path / "journal")
    assert b not in d
    assert w.plan({a: "minecraft:stone"}, {})["conflicts"]
    del d[a]
    w.execute(plan, tmp_path / "journal")
    d[b] = "minecraft:dirt"
    rev = w.reverse(tmp_path / "journal")
    assert rev["protected"] == [[1, 0, 0]]
    w.execute(rev, tmp_path / "undo")
    assert d[b] == "minecraft:dirt" and d[a] == codec.AIR
    with pytest.raises(PermissionError):
        world.World(observer=True).plan({})


def test_retry_completed_batch(mockworld, tmp_path):
    d, w = mockworld
    plan = w.plan({(x, 0, 0): "minecraft:stone" for x in range(1100)})
    d[1024, 0, 0] = "minecraft:dirt"
    with pytest.raises(RuntimeError):
        w.execute(plan, tmp_path / "receipt")
    assert len(d) == 1
    d.clear()
    w.execute(plan, tmp_path / "receipt")
    assert len(d) == 1100
    w.execute(plan, tmp_path / "receipt")
    plan["rows"][0][-1] = "minecraft:dirt"
    with pytest.raises(ValueError):
        w.execute(plan, tmp_path / "receipt")


def test_existing_block_is_not_owned(mockworld, tmp_path):
    d, w = mockworld
    pos = (2, 3, 4)
    d[pos] = "minecraft:stone"
    plan = w.plan({pos: "minecraft:stone"}, {})
    assert plan["protected"] == [list(pos)] and plan["rows"] == []
    w.execute(plan, tmp_path / "shared")
    assert not w.reverse(tmp_path / "shared")["rows"]


def test_manual_state_preserved(mockworld, tmp_path):
    d, w = mockworld
    pos = (0, 0, 0)
    plan = w.plan({pos: "minecraft:oak_log"}, {})
    w.execute(plan, tmp_path / "log")
    d[pos] = "minecraft:oak_log[axis=x]"
    assert w.reverse(tmp_path / "log")["protected"] == [list(pos)]


def test_external_review_and_recovery(mockworld, tmp_path, monkeypatch):
    blocks, w = mockworld
    plan = w.plan({(x, 0, 0): "minecraft:stone" for x in range(1040)}, {})
    rpc = world.rpc

    def needs_review(channel, op, spool, **params):
        if op == "check" and params["rows"][0][0] == 1024:
            raise PermissionError("review")
        return rpc(channel, op, spool, **params)

    monkeypatch.setattr(world, "rpc", needs_review)
    journal = tmp_path / "journal"
    with pytest.raises(PermissionError):
        w.execute(plan, journal)
    assert not blocks

    def interrupted(channel, op, spool, **params):
        if op == "apply" and params["rows"][0][0] == 1024:
            raise TimeoutError()
        return rpc(channel, op, spool, **params)

    monkeypatch.setattr(world, "rpc", interrupted)
    with pytest.raises(TimeoutError):
        w.execute(plan, journal)
    assert len(blocks) == 1024
    monkeypatch.setattr(world, "rpc", rpc)
    w.execute(plan, journal)
    assert len(blocks) == 1040


def test_external_change_and_preservation(mockworld, project, monkeypatch):
    from bbb import operations

    blocks, w = mockworld
    monkeypatch.setattr(operations, "target", lambda _: w)
    p = project
    r = p.save(0, lighthouse(), "tower")
    p.build(r)
    with pytest.raises(PermissionError):
        operations.preview(p, r, "mock", [0, 0, 0])
    monkeypatch.setattr(p, "approved", lambda _: True)
    data = codec.load(p.file(r))[0]
    shared, owned = list(data)[:2]
    blocks[shared] = data[shared]
    preview = operations.preview(p, r, "mock", [0, 0, 0])
    assert preview["protected"] == 1
    k = preview["preview"]
    operations.apply(p, k)
    assert operations.apply(p, k)["already_applied"]
    blocks[owned] = "minecraft:emerald_block"
    reverse = operations.reverse(p, k)
    assert reverse["protected"] == 1
    operations.apply(p, reverse["preview"])
    assert blocks[shared] == data[shared] and blocks[owned] == "minecraft:emerald_block"


def test_observer_pinned(mockworld, project, monkeypatch, tmp_path):
    import json

    from bbb import operations

    monkeypatch.setattr(operations, "HOME", tmp_path / "projects")
    config = tmp_path / "destinations.json"
    config.write_text(
        json.dumps(
            {"obs": dict(mode="observe", server="elsewhere", folder=str(tmp_path))}
        )
    )
    with pytest.raises(PermissionError):
        operations.target("obs")
    monkeypatch.setattr(
        world,
        "rpc",
        lambda *a, **kw: dict(
            mode="observe", server="elsewhere", dimension="minecraft:overworld"
        ),
    )
    with pytest.raises(PermissionError):
        operations.preview(project, 1, "obs", [0, 0, 0])


def test_cancelled_validation_cannot_approve(project, monkeypatch):
    from bbb import operations

    p = project
    r = p.save(0, lighthouse(), "validation")
    p.build(r)
    monkeypatch.setattr(p, "spawn", lambda key: None)
    p.enqueue(r, "validate", dict(anchor=[0, 0, 0], cam={}), "cancel")

    def interrupt(p, r, anchor, cam, checkpoint):
        p.job("cancel", "cancel")
        checkpoint()
        pytest.fail("cancelled job resumed")

    monkeypatch.setattr(operations, "_validate", interrupt)
    monkeypatch.setattr(world, "SPOOL", p.dir / "studio")
    p.work("cancel")
    assert p.job("cancel", "status")["state"] == "cancelled"
    assert p.latest_test(r)["kind"] == "blocked"


def test_imported_dry_slab():
    data = {
        (x, 0, 0): "minecraft:stone_slab[type=bottom,waterlogged=false]"
        for x in range(2)
    }
    assert design.route(data, [0, 0, 0], [1, 0, 0]) == [
        [0.5, 0.5, 0.5],
        [1.5, 0.5, 0.5],
    ]


def test_centro_lit_floor_and_roof_textures():
    blocks = {(0, 0, 0): "minecraft:sea_lantern", (1, 0, 0): "minecraft:stone"}
    assert design.route(blocks, [0, 0, 0], [1, 0, 0])
    blocks[0, 0, 0] = "minecraft:lantern[hanging=false]"
    assert not design.route(blocks, [0, 0, 0], [1, 0, 0])
    assert render.material("red_nether_brick_slab") == "red_nether_bricks"
    assert render.material("quartz_stairs") == "quartz_block_side"


def test_preview_scope_and_shared_change(mockworld, project, monkeypatch):
    from bbb import operations

    blocks, w = mockworld
    monkeypatch.setattr(operations, "target", lambda _: w)
    monkeypatch.setattr(project, "approved", lambda _: True)
    rev = project.save(0, lighthouse(), "scope")
    project.build(rev)
    states = codec.load(project.file(rev))[0]
    first = next(iter(states))
    blocks[first] = states[first]
    key = operations.preview(project, rev, "lab", [0, 0, 0])["preview"]
    w.cap["regions"] = [dict(mode="auto", min=[-10, 0, -10], max=[10, 40, 10])]
    with pytest.raises(PermissionError, match="PREVIEW_SCOPE_CHANGED"):
        operations.apply(project, key)
    assert len(blocks) == 1
    w.cap.pop("regions")
    w.cap["mspt"] = 45
    blocks[first] = "minecraft:diamond_block"
    with pytest.raises(RuntimeError, match="PREVIEW_STATE_CHANGED"):
        operations.apply(project, key)
    assert blocks == {first: "minecraft:diamond_block"}
    blocks[first] = states[first]
    operations.apply(project, key)
    reverse = operations.reverse(project, key)
    original = w.spool
    w.spool = original / "other"
    w.spool.mkdir()
    with pytest.raises(PermissionError, match="PREVIEW_SCOPE_CHANGED"):
        operations.apply(project, reverse["preview"])
    with pytest.raises(PermissionError, match="DESTINATION_CHANGED"):
        operations.reverse(project, key)
    w.spool = original
    operations.apply(project, reverse["preview"])


def test_reconcile_pins_baseline(mockworld, project, monkeypatch):
    from bbb import operations

    blocks, w = mockworld
    monkeypatch.setattr(operations, "target", lambda _: w)
    monkeypatch.setattr(project, "approved", lambda _: True)
    r = project.save(0, lighthouse(), "base")
    project.build(r)
    k = operations.preview(project, r, "lab", [0, 0, 0])["preview"]
    operations.apply(project, k)
    key = operations.preview(project, r, "lab", [0, 0, 0], k)["preview"]
    receipt = project.dir / "applied" / (k + ".json")
    receipt.write_text(receipt.read_text() + " ")
    with pytest.raises(ValueError, match="BASELINE_CHANGED"):
        operations.apply(project, key)
