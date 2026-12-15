import json
import zipfile

import pytest

from bbb import city, codec, continuation, inspection, store


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "HOME", tmp_path / "projects")
    if not codec.JAR.is_file():
        catalogue = tmp_path / "test-blocks.jar"
        with zipfile.ZipFile(catalogue, "w") as jar:
            for name in ("air", "stone", "bricks", "granite", "gold_block"):
                jar.writestr(f"assets/minecraft/blockstates/{name}.json", "{}")
        monkeypatch.setattr(codec, "JAR", catalogue)
        codec.ids.cache_clear()
        codec.state.cache_clear()
    p = store.Project("Resume")
    yield p
    p.db.close()
    codec.ids.cache_clear()
    codec.state.cache_clear()


def test_empty_handoff_is_read_only(project):
    initial = continuation.resume(project)
    assert initial["revision"] == 0 and not initial["jobs"]
    assert initial["next_action"] == {
        "tool": "brief_set",
        "parent": 0,
        "needs_key": True,
        "needs_design": True,
    }
    assert project.status()["latest"] == {}
    assert seed(project) == 1
    assert continuation.resume(project)["next_action"]["tool"] == "build_compile"


def seed(p):
    return p.save(
        0,
        {
            "size": [9, 5, 9],
            "origin": [0, 0, 0],
            "parts": [
                {"id": "arch", "kind": "box", "to": [1, 0, 1], "block": "stone"},
                {
                    "id": "roof",
                    "kind": "box",
                    "at": [0, 1, 0],
                    "to": [1, 0, 1],
                    "block": "bricks",
                    "uses": ["arch"],
                },
                {
                    "id": "well",
                    "kind": "box",
                    "at": [4, 0, 4],
                    "to": [0, 0, 0],
                    "block": "granite",
                },
            ],
            "rooms": [{"id": "loft", "part": "roof"}],
        },
        "start",
    )


def test_handoff_avoids_blocked_dependencies(project):
    p = project
    r = seed(p)

    def next_tool():
        return continuation.resume(p)["next_action"]["tool"]

    assert next_tool() == "build_compile"
    p.build(r)
    assert next_tool() == "check_geometry"
    p.check(r)
    inspection.inspect(p, r, ["part/arch"], "blocked", "doorway", [])
    info = continuation.resume(p)
    assert info["blocked"] == [{"item": "part/arch", "reason": "doorway"}]
    assert info["next_action"] == {"tool": "inspection_plan", "focus": "part/well"}
    inspection.inspect(p, r, ["part/well"], "blocked", "water", [])
    assert next_tool() == "coverage_page"
    r2 = p.edit(r, {"id": "arch", "block": "granite"}, "repair")
    assert continuation.resume(p)["revision"] == r2
    assert continuation.resume(p)["blocked"] == [
        {"item": "part/well", "reason": "water", "inherited_from": 1}
    ]


def test_retain_objection_without_transferring_approvals_or_images(project):
    p = project
    first = seed(p)
    p.record(first, "view", {"id": "angle"})
    inspection.inspect(
        p, first, ["part/roof", "room/loft"], "blocked", "low roof", ["angle"]
    )
    inspection.inspect(p, first, ["part/arch"], "passed", "clear", ["angle"])
    second = p.edit(first, {"id": "well", "block": "gold_block"}, "second")
    third = p.edit(second, {"id": "well", "block": "stone"}, "third")
    for r in (second, third):
        report = inspection.coverage(p, r)["items"]
        assert report["part/arch"]["status"] == "pending"
        for k in ("part/roof", "room/loft"):
            assert report[k]["status"] == "blocked" and report[k]["views"] == []
            assert report[k]["inherited_from"] == first
    inspection.inspect(p, third, ["room/loft"], "pending", "redo", [])
    fourth = p.edit(third, {"id": "well", "block": "gold_block"}, "fourth")
    assert continuation.resume(p)["blocked_count"] == 1
    p.edit(fourth, {"id": "arch", "block": "gold_block"}, "fifth")
    assert continuation.resume(p)["blocked_count"] == 0
    assert inspection.coverage(p, first)["items"]["room/loft"]["views"] == ["angle"]


def test_job_is_visible_only_to_its_owner(project, monkeypatch):
    p = project
    r = seed(p)
    monkeypatch.setattr(p, "spawn", lambda key: None)
    p.enqueue(r, "build", {}, "private_key")
    assert continuation.resume(p)["next_action"] == {
        "tool": "job_status",
        "key": "private_key",
        "operation": "status",
    }
    p.client = "peer"
    info = continuation.resume(p)
    assert "private_key" not in json.dumps(info)
    assert info["jobs"] == [] and info["next_action"]["tool"] == "build_compile"


def test_failed_geometry_visible_without_review(project):
    r = seed(project)
    project.build(r)
    project.record(
        r, "geometry", {"passed": False, "issues": ["no route gate", "blocked [0,0,0]"]}
    )
    state = continuation.resume(project)
    assert state["blocked_count"] == 2
    assert [v["item"] for v in state["blocked"]] == ["route/gate", "clear/1"]


def test_many_failures_do_not_starve_independent_districts(project, monkeypatch):
    p = project
    r = city.create(p, 0, "master", 512)
    folder, _ = city.city_root(p, r)
    failed = set(range(35))
    visited = []

    def work(p, r, i, j):
        visited.append(j * 8 + i)
        if visited[-1] in failed:
            raise ValueError("slope")
        codec.atomic(
            folder / f"{i}_{j}" / "tile.json", store.pack({"tile": [i, j]}).encode()
        )

    monkeypatch.setattr(city, "_region", work)
    exports = []
    monkeypatch.setattr(city, "package", lambda *args: exports.append(True))
    with pytest.raises(ValueError, match="35 blocked regions"):
        city.compile_city(p, r)
    assert visited == list(range(64)) and not exports
    status = continuation.resume(p)
    assert status["progress"]["completed"] == 29
    assert status["progress"]["blocked_count"] == 35
    assert len(status["progress"]["blocked"]) == 32
    assert status["blocked_count"] == 35 and len(status["blocked"]) == 12
    assert status["regions"] == {"compiled": 29, "pending": 0, "total": 64}
    assert status["next_action"]["tool"] == "district_page"
    assert city.tile_status(folder, 2, 4) == {
        "tile": [2, 4],
        "status": "blocked",
        "reason": "slope",
    }
    failed.clear()
    city.region(p, r, 2, 4)
    assert continuation.resume(p)["blocked_count"] == 34
    city.compile_city(p, r)
    status = continuation.resume(p)
    assert status["blocked_count"] == 0 and status["regions"]["compiled"] == 64
    assert status["progress"]["phase"] == "complete" and exports == [True]


def test_interrupted_region_and_sparse_resume(project, monkeypatch):
    p = project
    r = city.create(p, 0, "big", 64 * 1000000)
    folder, _ = city.city_root(p, r)
    codec.atomic(
        folder / "0_0" / "blocked.json",
        b'{"tile":[0,0],"status":"blocked","reason":"slope"}',
    )
    codec.atomic(folder / "2_0" / "tile.json", b'{"tile":[2,0]}')
    state = continuation.resume(p)
    assert state["regions"]["pending"] == 10**12 - 2
    assert state["next_action"] == {"tool": "region_compile", "i": 1, "j": 0}
    with pytest.raises(ValueError, match="Outside"):
        city.region(p, r, -1, 0)
    assert not (folder / "-1_0").exists()


def test_interrupted_packaging_is_not_completion(project, monkeypatch):
    p = project
    r = city.create(p, 0, "master", 64)
    folder, _ = city.city_root(p, r)

    def work(*args):
        codec.atomic(folder / "0_0" / "tile.json", b'{"tile":[0,0]}')

    monkeypatch.setattr(city, "_region", work)

    def stop(*args):
        raise RuntimeError("cancel")

    monkeypatch.setattr(city, "package", stop)
    with pytest.raises(RuntimeError, match="cancel"):
        city.compile_city(p, r)
    state = continuation.resume(p)
    assert state["progress"]["phase"] == "packaging"
    assert state["next_action"]["action"] == "districts"


def test_changed_schematic_protected_on_retry(project):
    p = project
    r = city.create(p, 0, "master", 64)
    folder, _ = city.city_root(p, r)
    region = folder / "0_0"
    tile = region / "build.schem"
    codec.atomic(tile, b"original")
    row = {"tile": [0, 0], "translation": [0, 0, 0], "hash": store.hash_file(tile)}
    for name in ("owners.z", "design.json", "graph.json"):
        codec.atomic(region / name, b"original")
    codec.atomic(region / "tile.json", store.pack(row).encode())
    codec.atomic(tile, b"manual edit")
    with pytest.raises(ValueError, match="REGION_CONFLICT"):
        city.compile_city(p, r)
    assert tile.read_bytes() == b"manual edit"
    assert continuation.resume(p)["blocked_count"] == 1
    codec.atomic(tile, b"original")
    assert city.region(p, r, 0, 0)["cached"]
    assert not (region / "blocked.json").exists()


def test_rebuild_preserves_changed_child_outputs(project):
    r = project.save(
        0,
        {
            "origin": [0, 0, 0],
            "size": [1, 1, 1],
            "parts": [
                {
                    "id": "lot",
                    "kind": "box",
                    "at": [0, 0, 0],
                    "to": [0, 0, 0],
                    "block": "stone",
                }
            ],
        },
        "lot",
    )
    first = project.build(r)
    for name in ("owners.z", "build.schem"):
        file = project.path(r) / name
        original = file.read_bytes()
        file.write_bytes(b"external edit")
        with pytest.raises(ValueError, match="REGION_CONFLICT"):
            project.build(r)
        assert file.read_bytes() == b"external edit"
        file.write_bytes(original)
        assert project.build(r)["sha256"] == first["sha256"]


def test_concurrent_new_file_wins(tmp_path, monkeypatch):
    target = tmp_path / "build.schem"
    original = codec.os.link

    def race(source, destination):
        target.write_bytes(b"other builder")
        original(source, destination)

    monkeypatch.setattr(codec.os, "link", race)
    with pytest.raises(ValueError, match="REGION_CONFLICT"):
        codec.immutable(target, b"generated")
    assert target.read_bytes() == b"other builder"
    assert list(tmp_path.iterdir()) == [target]


def test_zip_resume_preserves_external_work_and_timestamps(tmp_path):
    old = tmp_path / "city.zip"
    temp = tmp_path / "candidate.zip"
    with zipfile.ZipFile(temp, "w") as z:
        z.writestr("0_0/build.schem", b"one")
    digest = city._publish_zip(temp, old)
    temp.unlink()
    with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("0_0/build.schem", b"one")
    assert city._publish_zip(temp, old) == digest
    for value in (b"two", b"handmade"):
        with zipfile.ZipFile(old, "w") as z:
            z.writestr("0_0/build.schem", value)
        before = old.read_bytes()
        with pytest.raises(ValueError, match="REGION_CONFLICT"):
            city._publish_zip(temp, old)
        assert old.read_bytes() == before


def test_historical_archive_seals_only_matching_sources(project):
    r = city.create(project, 0, "master", 64)
    folder, plan = city.city_root(project, r)
    tile = folder / "0_0"
    for name in city._OUTPUTS:
        codec.atomic(tile / name, b"original")
    row = {
        "tile": [0, 0],
        "translation": [0, 0, 0],
        "hash": store.hash_file(tile / "build.schem"),
    }
    codec.atomic(tile / "tile.json", store.pack(row).encode())
    with zipfile.ZipFile(folder / "city.zip", "w") as z:
        z.writestr("manifest.json", store.pack({"plan": plan, "tiles": [row]}))
        for name in city._OUTPUTS:
            z.write(tile / name, "0_0/" + name)
    graph = tile / "graph.json"
    graph.write_bytes(b"manual")
    with pytest.raises(ValueError, match="REGION_CONFLICT"):
        city.region(project, r, 0, 0)
    assert not city._receipt(tile).exists() and graph.read_bytes() == b"manual"
    graph.write_bytes(b"original")
    assert city.region(project, r, 0, 0)["cached"]
    assert city._receipt(tile).is_file()
