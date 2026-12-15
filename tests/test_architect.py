import json, sys, shutil
import pytest
from bbb import (
    city,
    store,
    graph,
    regions,
    procedural,
    edits,
    codec,
    terrain,
    architect,
    render,
)

isolated = pytest.mark.skipif(
    sys.platform != "linux" or not shutil.which("bwrap"),
    reason="Needs verified Linux script runtime",
)


@pytest.fixture
def p(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "HOME", tmp_path / "projects")
    return store.Project("Studio1")


def seed(p):
    return p.save(
        0,
        dict(
            origin=[-1, 0, -1],
            size=[3, 4, 3],
            parts=[
                dict(
                    id="floor", kind="box", block="stone", at=[-1, 0, -1], to=[2, 0, 2]
                )
            ],
        ),
        "seed",
    )


def test_revision_index_and_migration(p, tmp_path):
    seed(p)
    p.build(1)
    old = p.file(1).read_bytes()
    path = tmp_path / "copy"
    graph.migrate_copy(p.dir, path)
    assert (path / "revisions/1/build.schem").read_bytes() == old
    assert (
        json.loads((path / "revisions/1/graph.json").read_bytes())["nodes"]["floor"][
            "kind"
        ]
        == "box"
    )
    with pytest.raises(FileExistsError):
        graph.migrate_copy(p.dir, path)
    with pytest.raises(ValueError, match="Invalid dependency"):
        p.edit(1, {"id": "floor", "uses": ["floor"]}, "bad")
    assert p.revision()[0] == 1


def test_dependencies_and_cycle(p):
    seed(p)
    p.edit(1, dict(id="cross", kind="box", to=[0, 0, 1], uses=["floor"]), "more")
    p.edit(2, dict(id="floor", block="bricks"), "update")
    assert json.loads((p.path(3) / "graph.json").read_bytes())["dirty"] == [
        "cross",
        "floor",
    ]
    with pytest.raises(ValueError):
        p.edit(3, dict(id="floor", uses=["cross"]), "bad")


SCRIPT = """scene.bounds([-12,-2,-12],[25,32,25])
scene.part('wall')
scene.box((-4,0,0),(4,4,0),'stone')
scene.block(0,2,0,'glass')
scene.part('tower',at=(6,0,6))
scene.revolve(0,0,[(4,0),(3,params['h'])],'bricks',1)
scene.part('bridge')
scene.bezier([(-11,0,-6),(0,8,-6),(11,0,-6)],'spruce_planks',1)
"""


@isolated
def test_script_reproducible_patch_rebase(p):
    prop = procedural.register(p, SCRIPT, dict(h=9))
    assert prop == procedural.register(p, SCRIPT, dict(h=9))
    procedural.select(p, 0, "start", prop["id"])
    p.build(1)
    edits.patch(p, 1, [[0, 2, 0, "minecraft:glass", "blue_stained_glass"]], "window")
    prop = procedural.register(p, SCRIPT, dict(h=12))
    procedural.select(p, 2, "raise", prop["id"])
    p.build(3)
    assert codec.load(p.file(3))[0][0, 2, 0] == "minecraft:blue_stained_glass"
    assert json.loads((p.path(3) / "graph.json").read_bytes())["dirty"] == ["tower"]
    prop = procedural.register(p, SCRIPT.replace("'glass'", "'bricks'"), dict(h=12))
    with pytest.raises(ValueError, match="PATCH_CONFLICT"):
        procedural.select(p, 3, "conflict", prop["id"])


@isolated
@pytest.mark.parametrize(
    "script",
    [
        "open('/etc/hostname').read()",
        "import socket;socket.socket()",
        "import os;os.fork()",
        "open('/sdk/sdk.py','w')",
    ],
)
def test_denials(script):
    with pytest.raises(ValueError, match="SCRIPT_FAILED"):
        procedural.drawing(script)


def test_kernel_clipped_matches_global():
    ops = [
        [0, -16, 0, -1, 16, 0, 1, "stone", 0],
        [1, 0, 1, 0, 6, 10, 3, "spruce_log", 1],
        [0, 0, 1, 0, 0, 4, 0, "air", 0],
    ]
    total = dict(procedural.raster(ops))
    halves = [
        dict(procedural.raster(ops, ([a, 0, -6], [b, 10, 6])))
        for a, b in [(-16, -1), (0, 16)]
    ]
    assert not halves[0].keys() & halves[1].keys()
    assert halves[0] | halves[1] == total
    with pytest.raises(ValueError):
        list(procedural.raster([[0, 0, 0, 0, 10**9, 0, 0, "stone", 0]]))


def test_split_and_reassemble(p):
    seed(p)
    p.build(1)
    data = regions.split(p, 1, 8, 8)
    assert data["regions"] == 4
    assert dict(regions.assemble(data["package"])) == codec.load(p.file(1))[0]
    assert regions.split(p, 1, 8, 8)["blocks"] == 9


class Fake:
    id = "lab"
    cap = {"dimension": "minecraft:overworld"}

    def snapshot(self, positions):
        return [
            "minecraft:stone" if y < 1 or (x == z == 0 and y == 1) else codec.AIR
            for x, y, z in positions
        ]


def test_capture_and_earthworks(p):
    seed(p)
    p.build(1)
    key = terrain.capture(p, Fake(), [-1, -2, -1], [1, 4, 1])["snapshot"]
    data = terrain.load(p, key)
    area = terrain.analyze(data["columns"])
    assert area[0, 0]["ground"] == 1 and area[0, 0]["slope"] == 1
    assert terrain.sites(data, [3, 3], [[-1, -1, 0]], dict(cut=1))[0]["cut"] == 1
    with pytest.raises(ValueError, match="Earthworks"):
        terrain.adapt(p, 1, "no", key, [0, 0, 0], {})
    r = terrain.adapt(p, 1, "yes", key, [0, 0, 0], dict(cut=2))
    p.build(r)
    contents = dict(regions.assemble(regions.split(p, r)["package"]))
    assert contents[0, 1, 0] == codec.AIR
    new = codec.load(p.file(r))[0]
    prior = {}
    terrain.intervention(p, r, Fake(), [0, 0, 0], new, prior)
    assert new[0, 1, 0] == codec.AIR and prior[0, 1, 0] == "minecraft:stone"
    with pytest.raises(ValueError):
        terrain.intervention(p, r, Fake(), [1, 0, 0], new, {})
    with pytest.raises(ValueError):
        p.edit(r, {"id": "floor", "block": "glass"}, "remove")


def test_crown_water_unknown():
    area = terrain.analyze(
        [
            [0, 0, 0, ["stone", "air", "dirt", "oak_leaves"]],
            [1, 0, 0, ["stone", "water"]],
            [2, 0, 0, ["air"]],
        ]
    )
    assert area[0, 0]["ground"] == 2 and area[0, 0]["cavity"]
    assert "plant" in area[0, 0]["flags"] and "water" in area[1, 0]["flags"]
    assert area[2, 0]["ground"] is None
    assert terrain.kind("stone_bricks") == "protected"


def test_unstable_capture(p):
    class Unstable(Fake):
        n = 0

        def snapshot(self, positions):
            self.n += 1
            return [str(self.n)] * len(positions)

    with pytest.raises(ValueError, match="UNSTABLE"):
        terrain.capture(p, Unstable(), [0, 0, 0], [0, 0, 0])


def test_camera_and_pick(p):
    seed(p)
    p.build(1)
    for options in [dict(level=1), dict(level=2, night=True, eye=[0.5, 3, -2])]:
        v = p.view(1, az=0, el=45, samples=1, res=96, **options)
        assert render.pixel(v["view"], 48, 48)["component"] == "floor"
    assert architect.assessment(p, 1)["needs_human_calibration"]


@isolated
def test_sparse_city_resume(p):
    r = city.create(p, 0, "world", 16384)
    data = city.region(p, r, 255, 255)
    assert data["translation"] == [16320, 0, 16320]
    assert city.region(p, r, 255, 255)["cached"]
    with pytest.raises(ValueError):
        city.region(p, r, 256, 255)
    with pytest.raises(ValueError):
        p.build(r)


@isolated
def test_cancel_city(p):
    r = city.create(p, 0, "mini", 128)

    def stop():
        if (p.path(r) / "districts/0_0/tile.json").exists():
            raise RuntimeError("Pause")

    with pytest.raises(RuntimeError, match="Pause"):
        city.compile_city(p, r, stop)
    assert city.region(p, r, 0, 0)["cached"]
    assert city.compile_city(p, r)["edges"] == 4


@isolated
def test_pin_region(p):
    r = city.create(p, 0, "first", 128)
    before = city.region(p, r, 0, 0)
    other = city.region(p, r, 1, 0)
    child = store.Project(before["project"])
    v = child.edit(
        1,
        dict(id="custom", kind="box", at=[5, 0, 5], to=[0, 0, 0], block="gold_block"),
        "tweak",
    )
    r2 = city.update(p, r, "pin", 0, 0, v)
    assert city.region(p, 0, 0, 0)["hash"] != before["hash"]
    assert city.region(p, r, 0, 0)["hash"] == before["hash"]
    assert city.region(p, r2, 1, 0)["hash"] == other["hash"]
    v = child.edit(
        v,
        dict(id="wall", kind="box", at=[32, 1, 32], to=[0, 0, 0], block="stone"),
        "unsafe",
    )
    with pytest.raises(ValueError, match="Blocked route"):
        city.update(p, r2, "no", 0, 0, v)
    assert p.revision()[0] == r2


def test_changed_foundation_blocks_preview(p):
    seed(p)
    p.build(1)
    key = terrain.capture(p, Fake(), [-1, -2, -1], [1, 4, 1])["snapshot"]
    r = terrain.adapt(p, 1, "site", key, [0, 0, 0], dict(cut=2))
    p.build(r)

    class Changed(Fake):
        def snapshot(self, positions):
            return [codec.AIR] * len(positions)

    with pytest.raises(ValueError, match="SUPPORT_CHANGED"):
        terrain.intervention(p, r, Changed(), [0, 0, 0], codec.load(p.file(r))[0], {})


def test_overhanging_foliage_does_not_generate_pillars(p):
    p.save(
        0,
        dict(
            origin=[0, 0, 0],
            size=[3, 8, 3],
            parts=[
                dict(
                    id="trunk", kind="box", block="oak_log", at=[1, 0, 1], to=[0, 3, 0]
                ),
                dict(
                    id="crown",
                    kind="box",
                    block="oak_leaves[persistent=true]",
                    at=[0, 4, 0],
                    to=[2, 0, 2],
                ),
            ],
        ),
        "tree",
    )
    p.build(1)
    key = terrain.capture(p, Fake(), [0, -1, 0], [2, 7, 2])["snapshot"]
    r = terrain.adapt(p, 1, "plant", key, [0, 1, 0], {})
    assert len(p.revision(r)[1]["terrain"]["supports"]) == 1
    assert len(p.revision(r)[1]["parts"]) == 2


@isolated
def test_regional_recovery_never_overwrites_manual_files(p):
    r = city.create(p, 0, "tile", 64)
    city.compile_city(p, r)
    root, _ = city.city_root(p, r)
    tile = root / "0_0"
    old_zip = store.hash_file(root / "city.zip")
    manifest = tile / "tile.json"
    original = manifest.read_bytes()
    schematic = tile / "build.schem"
    baseline = schematic.read_bytes()
    # Simulate a removed completion marker and an external edit in the same sector.
    manifest.unlink()
    schematic.write_bytes(b"player data")
    with pytest.raises(ValueError, match="REGION_CONFLICT"):
        city.compile_city(p, r)
    assert schematic.read_bytes() == b"player data" and not manifest.exists()
    assert store.hash_file(root / "city.zip") == old_zip
    schematic.write_bytes(baseline)
    city.compile_city(p, r)
    assert manifest.read_bytes() == original
    for name in ("owners.z", "graph.json", "design.json"):
        path = tile / name
        previous = path.read_bytes()
        path.write_bytes(b"hand edit")
        current = store.hash_file(root / "city.zip")
        with pytest.raises(ValueError, match="REGION_CONFLICT"):
            city.compile_city(p, r)
        assert path.read_bytes() == b"hand edit"
        assert store.hash_file(root / "city.zip") == current
        path.write_bytes(previous)
        assert city.region(p, r, 0, 0)["cached"]
    row = json.loads(original)
    row["project"] = "AnotherProject"
    manifest.write_text(store.pack(row))
    with pytest.raises(ValueError, match="REGION_CONFLICT"):
        city.region(p, r, 0, 0)
    assert not (store.HOME / "AnotherProject").exists()
