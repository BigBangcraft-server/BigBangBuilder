import json
import sqlite3
import subprocess
import sys

import pytest

from bbb import codec, design, edits, palette, policy, spatial, store, world
from examples.bairro import district


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "HOME", tmp_path / "projects")
    p = store.Project("Lab")
    p.save(
        0,
        dict(
            size=[11, 10, 11],
            origin=[-5, 0, -5],
            parts=[
                dict(kind="box", id="floor", block="stone", to=[4, 0, 4]),
                dict(
                    kind="box",
                    id="bench",
                    at=[0, 1, 0],
                    block="oak_stairs[facing=north]",
                    to=[1, 0, 0],
                ),
            ],
            clear=[[[-1, 1, -1], [0, 3, 0]]],
        ),
        "seed",
    )
    p.build(1)
    return p


def test_reversible_migration(project, tmp_path):
    db = project.db
    assert db.execute("pragma user_version").fetchone()[0] == 2
    old = project.dir / "pre-v2.sqlite"
    assert sqlite3.connect(old).execute("pragma user_version").fetchone()[0] == 0
    subprocess.run(
        [sys.executable, "tools/restore.py", project.dir, tmp_path / "restore"],
        check=True,
    )
    assert (
        sqlite3.connect(tmp_path / "restore/project.db")
        .execute("pragma integrity_check")
        .fetchone()[0]
        == "ok"
    )


def test_session_isolation(project, monkeypatch):
    monkeypatch.setattr(project, "spawn", lambda k: None)
    project.enqueue(1, "check", {}, "private")
    monkeypatch.setenv("BBB_CLIENT", "other")
    p = store.Project("Lab")
    assert "jobs" not in p.status()
    assert p.revision()[0] == 1
    for action in ["status", "resume", "cancel"]:
        with pytest.raises(KeyError):
            p.job("private", action)
    assert project.job("private", "status")["state"] == "queued"
    p.edit(1, dict(id="bench", at=[1, 1, 0]), "new")
    with pytest.raises(ValueError, match="REVISION_CONFLICT"):
        project.edit(1, dict(id="bench", at=[2, 1, 0]), "stale")


def test_text_navigation_and_cursor(project):
    assert (
        spatial.section(project, 1, [-1, 1, 0], [2, 2, 0])["items"][0]["map"] == ".##."
    )
    assert spatial.conflicts(project, 1)["items"][0]["component"] == "bench"
    a = spatial.project_page(project, 1, "components", limit=1)
    b = spatial.project_page(project, 1, "components", cursor=a["next"], limit=1)
    assert [x["id"] for x in a["items"] + b["items"]] == ["floor", "bench"]
    with pytest.raises(ValueError, match="STALE_CURSOR"):
        spatial.project_page(project, 1, "rooms", cursor=a["next"])
    with pytest.raises(ValueError):
        spatial.section(project, 1, [-9, 0, 0], [1, 2, 3])


def test_local_detail_moves_and_rotates(project):
    r = edits.patch(
        project,
        1,
        [[1, 1, 0, "oak_stairs[facing=north]", "spruce_stairs[facing=north]"]],
        "change",
    )
    new = project.edit(r, dict(id="bench", rotation=90, at=[2, 1, 1]), "moved")
    project.build(new)
    assert (
        codec.load(project.file(new))[0][2, 1, 2]
        == "minecraft:spruce_stairs[facing=east]"
    )
    assert spatial.conflicts(project, new)["items"] == []
    with pytest.raises(ValueError, match="ORPHAN_PATCH"):
        project.edit(new, dict(id="bench", delete=True), "delete")
    with pytest.raises(ValueError, match="PATCH_CONFLICT"):
        project.edit(new, dict(id="bench", block="glass"), "glass")


def test_palette_data_version(tmp_path):
    available = {"minecraft:air", "minecraft:iron_chain", "minecraft:spruce_stairs"}
    assert list(palette.options("minecraft:chain", available, {})) == [
        ("minecraft:iron_chain", "renamed")
    ]
    assert (
        list(palette.options("mod:oak_stairs[facing=south]", available, {}))[0][0]
        == "minecraft:spruce_stairs[facing=south]"
    )
    assert not list(
        palette.options("mod:oak_stairs", available, {"required": ["mod:oak_stairs"]})
    )
    path = tmp_path / "paper.schem"
    codec.dump(
        path,
        {(0, 0, 0): "minecraft:iron_chain"},
        [0] * 3,
        [1] * 3,
        data_version=5023,
        registry=available,
    )
    with pytest.raises(ValueError):
        codec.load(path)
    assert (
        codec.load(path, data_version=5023, registry=available)[0][0, 0, 0]
        == "minecraft:iron_chain"
    )


def test_human_policy(project, tmp_path):
    p = project
    r = p.edit(1, dict(id="bench", at=[1, 1, 0]), "move")
    p.build(r)
    rules = tmp_path / "policies"
    rules.mkdir()
    cfg = rules / "Lab.json"
    cfg.write_text('{"mode":"review"}')
    variant = dict(sha256="same")
    with pytest.raises(PermissionError, match="MATCHING_LAB"):
        policy.verify(p, r, variant)
    with p.db:
        p.db.execute(
            "insert into variants values(?,?,?,?)", ("a", r, "lab", json.dumps(variant))
        )
    p.record(
        r,
        "verified",
        dict(
            variant="a", passed=True, differences=0, routes={"path": {"passed": True}}
        ),
    )
    with pytest.raises(PermissionError, match="HUMAN_APPROVAL"):
        policy.verify(p, r, variant, "first")
    cfg.write_text('{"mode":"review","approved":["first"]}')
    policy.verify(p, r, variant, "first")
    with pytest.raises(PermissionError):
        policy.verify(p, r, variant, "second")
    cfg.write_text('{"mode":"auto"}')
    policy.verify(p, r, variant, "second")
    p.edit(r, dict(id="bench", at=[2, 1, 0]), "last")
    with pytest.raises(PermissionError, match="STALE_REVISION"):
        policy.verify(p, r, variant, "first")


def test_local_only(tmp_path):
    with pytest.raises(PermissionError):
        policy.local_folder(
            dict(folder=str(tmp_path), mode="observe", server="remote.invalid")
        )


def test_deterministic_district():
    s = district()
    model = design.compile_model(s, None)
    assert model.blocks == design.compile_model(s, None).blocks
    assert len(s["lots"]) == len(s["routes"]) == 6
    assert all(design.route(model.blocks, a, b) for a, b in s["routes"].values())


def test_interruption_after_write_without_reply(tmp_path, monkeypatch):
    data = {}

    def rpc(channel, op, spool, **args):
        if op == "cap":
            return dict(server="A", mode="paper", dimension="minecraft:overworld")
        if op == "read":
            return dict(
                states=[data.get(tuple(pos), codec.AIR) for pos in args["rows"]]
            )
        if op == "apply":
            for x, y, z, old, new in args["rows"]:
                data[x, y, z] = new
            raise TimeoutError("Lost reply")

    monkeypatch.setattr(world, "rpc", rpc)
    w = world.World(tmp_path)
    plan = w.plan({(0, 0, 0): "minecraft:stone"}, {})
    journal = tmp_path / "log"
    with pytest.raises(TimeoutError):
        w.execute(plan, journal)
    w.execute(plan, journal)
    assert w.reverse(journal)["protected"] == [[0, 0, 0]]
    assert not w.reverse(journal)["rows"]


def test_palette_respects_category_and_tone():
    allowed = {"minecraft:oak_stairs", "minecraft:dark_oak_stairs"}
    options = list(
        palette.options(
            "mod:ebony_stairs[facing=west]", allowed, {"tones": {"ebony": [48, 30, 21]}}
        )
    )
    assert options[0][0] == "minecraft:dark_oak_stairs[facing=west]"
    assert not list(palette.options("mod:metal_stairs", allowed, {}))


def test_pressure_freezes_batch_boundaries(tmp_path, monkeypatch):
    def fake(channel, op, spool, **kw):
        if op == "cap":
            return dict(
                server="lab", mode="paper", dimension="minecraft:overworld", mspt=44
            )
        return dict(states=[codec.AIR] * len(kw["rows"]))

    monkeypatch.setattr(world, "rpc", fake)
    w = world.World(tmp_path)
    plan = w.plan({(x, 0, 0): "minecraft:stone" for x in range(600)})
    assert plan["batchSize"] == 256 and len(plan["approval"]) == 3
