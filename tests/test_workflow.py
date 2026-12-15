import json
import zipfile

import pytest

from bbb import codec, inspection, store
from bbb.package import bundle, compare
from examples.enseada import coast
from examples.porto import harbor


def test_reopen_and_reassemble(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "HOME", tmp_path)
    p = store.Project("coast")
    r = p.save(0, coast(), "coast")
    p.build(r)
    assert p.check(r)["routes"]["travessia"] > 110
    with zipfile.ZipFile(bundle(p, r)["file"]) as z:
        m = json.loads(z.read("manifest.json"))
        assert not m["approved"]
        world = {}
        for item in m["parts"]:
            xyz = item["at"]
            data = codec.load(z.extract(item["file"], tmp_path))[0]
            for point, block in data.items():
                key = tuple(v + d for v, d in zip(point, xyz, strict=True))
                assert key not in world
                world[key] = block
        assert world == codec.load(p.file(r))[0]
    assert store.Project("coast").revision()[0] == r


def test_cover_revision_and_block_release(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "HOME", tmp_path)
    p = store.Project("harbor")
    s = harbor()
    r = p.save(0, s, "draft")
    p.build(r)
    view = p.view(r, res=96, samples=1)["id"]
    p.record(r, "verified", dict(routes={k: dict(passed=True) for k in s["routes"]}))
    with pytest.raises(ValueError):
        p.review(r, "release", True, True, "incomplete", "late")
    keys = inspection.coverage(p, r)["pending"]
    assert "room/banco" in keys and "lot/banco" in keys
    inspection.inspect(p, r, keys, "passed", "test coverage", [view])
    assert inspection.coverage(p, r)["complete"]
    p.review(r, "release", True, True, "test", "go")
    assert p.approved(r)
    p.record(r, "blocked", dict(routes={"banco": dict(passed=False)}))
    assert not p.approved(r)
    r2 = p.edit(r, dict(id="banco", roof="stone"), "new-roof")
    p.build(r2)
    assert not inspection.coverage(p, r2)["complete"]
    assert compare(p, r, r2)["components"][0][0] == "banco/roof"
    with pytest.raises(ValueError):
        inspection.inspect(p, r2, ["whole"], "passed", "bad", [view])


def test_window_roof_and_stair_regression(monkeypatch, tmp_path):
    from bbb.render import pixel
    from examples.porto import lighthouse

    monkeypatch.setattr(store, "HOME", tmp_path)
    p = store.Project("tower")
    first = p.save(0, lighthouse(), "ref")
    p.build(first)
    args = dict(res=160, el=0, az=0, samples=1, clip=[-3, 15, 5, 3, 20, 8])
    view = p.view(first, **args)
    hit = pixel(view["view"], 80, 80)
    assert hit["component"] == "windows"
    x, y, z = hit["xyz"]
    defect = dict(
        id="obstruction",
        kind="blocks",
        rows=[[x, y, z - 1, "stone"], [0, 0, 0, "stone"], [2, 47, 12, "gold_block"]],
    )
    second = p.edit(first, defect, "fault")
    p.build(second)
    assert not p.check(second)["passed"]
    after = p.view(second, **args)
    assert pixel(after["view"], 80, 80)["component"] == "obstruction"
    assert compare(p, first, second)["changes"] == 3
    restored = p.save(second, p.revision(first)[1], "restore")
    p.build(restored)
    assert compare(p, first, restored)["changes"] == 0 and p.check(restored)["passed"]
