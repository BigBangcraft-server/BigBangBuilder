"""Offline release contracts for recoverable caches, profiles and regional exports."""

import json
import zipfile
import shutil
import sys
from types import SimpleNamespace
import pytest
from bbb import store, design, codec, runtime, procedural, world, city, palette


@pytest.fixture
def p(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "HOME", tmp_path)
    return store.Project("Lab")


def compare(p, r):
    info = p.build(r)
    spec = p.revision(r)[1]
    full = design.compile_model(spec, p.asset)
    assert full.owners == p.owners(r)
    assert codec.load(p.file(r))[0] == full.blocks
    f = p.path(r) / "expected.schem"
    codec.dump(f, full.blocks, spec["origin"], spec["size"])
    assert store.hash_file(f) == info["sha256"]
    return info["geometry"]


def test_incremental(p, monkeypatch):
    spec = dict(
        origin=[-32, 0, -16],
        size=[96, 48, 32],
        parts=[
            dict(
                kind="box",
                id="lot",
                at=[-16, 0, -3],
                to=[52, 0, 6],
                block=["gravel", "stone"],
            ),
            dict(kind="native", id="tower", ops=[[0, 0, 0, 0, 3, 17, 3, "bricks", 0]]),
            dict(kind="blocks", id="cut", rows=[[0, 0, 0, "air"]], uses=["tower"]),
            dict(kind="box", id="hut", at=[34, 0, 0], to=[2, 5, 3]),
        ],
    )
    r = p.save(0, spec, "first")
    assert compare(p, r)["generated"] == 4
    spec["parts"][1].update(rotation=90, at=[-14, 17, 0])
    r = p.save(r, spec, "move")
    stats = compare(p, r)
    assert stats["reused"] == 2 and stats["dirty"] == ["cut", "tower"]
    assert stats["invalidated_sectors"] >= 4
    spec["parts"].pop(2)
    r = p.save(r, spec, "delete")
    with monkeypatch.context() as m:

        def fail(*a):
            pytest.fail("Should reuse the tower")

        m.setattr(procedural, "raster", fail)
        assert p.build(r)["geometry"]["reused"] == 3
    compare(p, r)
    idx = json.loads((p.path(r) / "geometry.json").read_bytes())
    (p.dir / "geometry" / idx["nodes"]["tower"]["digest"]).write_bytes(b"damaged")
    r = p.save(r, spec, "corrupt")
    assert compare(p, r)["reused"] == 2
    spec["parts"].reverse()
    r = p.save(r, spec, "reorder")
    assert not compare(p, r)["reused"]
    spec["parts"][1]["at"] = [64, 0, 0]
    with pytest.raises(ValueError, match="outside lot"):
        p.build(p.save(r, spec, "wrong"))


def test_headless(monkeypatch, tmp_path):
    monkeypatch.setenv("BBB_HEADLESS", "1")
    monkeypatch.setenv("BBB_SDK_IMAGE", "sha256:" + "0" * 64)
    assert not runtime.features()["local_bridge"]
    assert runtime.features()["sdk_backend"] == "unavailable"
    with pytest.raises(PermissionError):
        procedural.drawing("pass")
    with pytest.raises(PermissionError):
        world.rpc("world", "cap", tmp_path)
    assert not list(tmp_path.iterdir())


def test_docker_control(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _: "docker")
    monkeypatch.setenv("DOCKER_HOST", "tcp://example.org:1234")
    with pytest.raises(PermissionError):
        runtime.docker_local()
    monkeypatch.setenv("DOCKER_HOST", "unix:///run/docker.sock")
    assert runtime.docker_local()[-1] == "unix:///run/docker.sock"
    monkeypatch.setenv("BBB_SDK_IMAGE", "latest")
    with pytest.raises(ValueError):
        runtime.container_command()


@pytest.mark.skipif(
    sys.platform != "linux" or not shutil.which("bwrap"), reason="Needs Linux sandbox"
)
def test_offline_city_target(monkeypatch, p):
    r = city.create(p, 0, "city", 64)
    original = city.compile_city(p, r)["package"]
    f = p.path(r) / "districts"
    before = store.hash_file(f / "city.zip")
    with pytest.raises(ValueError, match="Missing"):
        city.export_variant(p, r, "lab")
    entry = json.loads((f / "0_0/tile.json").read_bytes())
    child = store.Project(entry["project"])
    raw = {b.partition("[")[0] for b in codec.load(child.file(1))[0].values()} | {
        codec.AIR
    }
    w = SimpleNamespace(
        id="test", cap=dict(version="26.3", dataVersion=5023), spool=None
    )
    monkeypatch.setattr(palette, "catalog", lambda w: (raw, raw, "catalog"))
    monkeypatch.setattr(
        world, "rpc", lambda *a, states, **k: {"states": [True] * len(states)}
    )
    info = palette.resolve(child, 1, w, "lab")

    def fail(*a, **k):
        pytest.fail("Export must be offline")

    monkeypatch.setattr(world, "rpc", fail)
    out = city.export_variant(p, r, "lab")
    with zipfile.ZipFile(out["package"]) as z:
        manifest = json.loads(z.read("manifest.json"))
        assert manifest["base"] == 5023 and manifest["source_base"] == 3955
        assert manifest["tiles"][0]["hash"] == info["sha256"]
        assert str(p.dir) not in str(manifest)
        assert world.digest(z.read("0_0/build.schem")) == info["sha256"]
    assert original != out["package"] and store.hash_file(f / "city.zip") == before
    assert city.export_variant(p, r, "lab")["sha256"] == out["sha256"]
    graph_file = f / "0_0/graph.json"
    previous = graph_file.read_bytes()
    graph_file.write_bytes(b"manual changes")
    with pytest.raises(ValueError, match="REGION_CONFLICT"):
        city.export_variant(p, r, "lab")
    assert store.hash_file(f / "city-lab.zip") == out["sha256"]
    graph_file.write_bytes(previous)
    with child.db:
        child.db.execute(
            "insert into variants values(?,?,?,?)", ("copy", 1, "lab", store.pack(info))
        )
    with pytest.raises(ValueError, match="ambiguous"):
        city.export_variant(p, r, "lab")
    assert store.hash_file(f / "city-lab.zip") == out["sha256"]


def test_anonymous_score_is_separate():
    from tools.blind_study import score

    mapping = {
        "token": {
            "style": "fixture",
            "A": {"version": 3, "sha256": "a"},
            "B": {"version": 2, "sha256": "b"},
        }
    }
    answers = [dict(id="token", A=7, B=9, reason="test only")]
    assert score(mapping, answers)["agreement"] is None
    res = score(mapping, answers, {"a": 8, "b": 8})
    assert res["agreement"] == 0 and res["works"][0]["mae"] == 1
    assert res["works"][0]["scores"] == {"3": 7, "2": 9}
    with pytest.raises(ValueError):
        score(mapping, answers * 2)
    with pytest.raises(ValueError):
        score(mapping, [{**answers[0], "A": True}])
