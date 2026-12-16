import pytest

from bbb import world


def test_capture_failure_preserves_confirmed_batch_for_resume(monkeypatch, tmp_path):
    endpoint = world.World.__new__(world.World)
    endpoint.channel = "world"
    endpoint.id = "studio"
    endpoint.spool = tmp_path
    endpoint.cap = {"mode": "studio", "dimension": "minecraft:overworld"}
    blocks = {}

    def snapshot(positions):
        return [blocks.get(tuple(pos), world.AIR) for pos in positions]

    def rpc(channel, op, spool, **params):
        assert op == "apply"
        for x, y, z, previous, desired in params["rows"]:
            assert blocks.get((x, y, z), world.AIR) == previous
            blocks[x, y, z] = desired

    monkeypatch.setattr(endpoint, "snapshot", snapshot)
    monkeypatch.setattr(world, "rpc", rpc)
    desired = {(0, y, 0): "minecraft:stone" for y in range(3)}
    plan = endpoint.plan(desired, batch_limit=24)
    assert plan["batchSize"] == 1
    journal = tmp_path / "journal.json"

    def ensure_capture():
        if blocks:
            raise RuntimeError("Capture failed")

    with pytest.raises(RuntimeError, match="Capture failed"):
        endpoint.execute(plan, journal, before_batch=ensure_capture)
    assert blocks == {(0, 0, 0): "minecraft:stone"}
    assert len(list((tmp_path / "journal.json.batches").glob("*.json"))) == 1

    endpoint.execute(plan, journal)
    assert blocks == desired
