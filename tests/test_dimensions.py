import json

import pytest

from bbb import codec, operations, world

END = "minecraft:the_end"
OVER = "minecraft:overworld"
NETHER = "minecraft:the_nether"


@pytest.mark.parametrize("value", [None, "", "end", "minecraft:end", "mod:unknown"])
def test_missing_or_unknown_dimension_never_connects(monkeypatch, value):
    config = dict(mode="fabric", server="test", dimension=value)
    monkeypatch.setattr(operations, "destination_config", lambda _: config)
    monkeypatch.setattr(
        world, "rpc", lambda *a, **k: pytest.fail("unexpected connection")
    )
    with pytest.raises(PermissionError):
        operations.target("invalid")


def test_fail_closed_on_old_or_wrong_bridge(monkeypatch, tmp_path):
    caps = dict(mode="fabric", server="test", dimension=OVER, protocol=2)
    monkeypatch.setattr(world, "rpc", lambda *a, **kw: caps)
    with pytest.raises(PermissionError, match="updated bridge"):
        world.World(tmp_path, dimension=OVER)
    caps["scopedBatch"] = True
    with pytest.raises(PermissionError, match="Wrong dimension"):
        world.World(tmp_path, dimension=END)


def test_scoped_batch_and_history(monkeypatch, tmp_path):
    storage = {}

    def rpc(channel, op, spool, *, dimension, **args):
        if op == "cap":
            return dict(
                mode="fabric",
                server="fixture",
                dimension=dimension,
                protocol=2,
                scopedBatch=True,
            )
        assert args["server"] == "fixture"
        if op == "read":
            return dict(
                states=[storage.get((dimension, *pt), codec.AIR) for pt in args["rows"]]
            )
        assert op in ("check", "apply")
        if op == "apply":
            for x, y, z, prior, state in args["rows"]:
                assert storage.get((dimension, x, y, z), codec.AIR) == prior
                storage[dimension, x, y, z] = state
        return {}

    monkeypatch.setattr(world, "rpc", rpc)
    worlds = [world.World(tmp_path, dimension=v) for v in (END, OVER, NETHER)]
    plans = [w.plan({(1, 57, 3): "minecraft:obsidian"}, {}) for w in worlds]
    assert len({p["approval"][0] for p in plans}) == 3
    journal = tmp_path / "journal"
    w = worlds[0]
    with pytest.raises(ValueError):
        w.snapshot([(1.25, 57, 3)])
    with pytest.raises(PermissionError):
        w.execute(plans[1], journal)
    w.execute(plans[0], journal)
    assert worlds[1].snapshot([(1, 57, 3)]) == [codec.AIR]
    with pytest.raises(ValueError):
        worlds[2].reverse(journal)
    w.execute(w.reverse(journal), tmp_path / "reverse")
    assert w.snapshot([(1, 57, 3)]) == [codec.AIR]
    journal.write_text(json.dumps(dict(plans[0], approval=plans[1]["approval"])))
    with pytest.raises(ValueError, match="Stale journal"):
        w.reverse(journal)


@pytest.mark.parametrize("anchor", [[1, 2], [False, 3, 4], [1, 2.5, 3]])
def test_invalid_anchor_rejected_before_connection(anchor):
    with pytest.raises(ValueError, match="anchor"):
        operations.preview(None, 1, "no-destination", anchor)
