"""Fault injection on disposable labs only. Retain evidence for interrupted batches."""

import json
import sys
from pathlib import Path

from bbb import codec, studio, world


def main(spool, folder, phase):
    lab = studio.Lab(spool)
    w = lab.w
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    journal = folder / "interrupted.json"
    points = {
        (x, 92, z): "minecraft:stone_bricks"
        for z in range(-95, -66)
        for x in range(22, 63)
    }
    if phase == "interrupt":
        if w.cap["mode"] == "paper":
            for pos in [(112, 52, 112), (102, 61, 102)]:
                try:
                    w.execute(
                        w.plan({pos: "minecraft:stone"}, {}), folder / "review.json"
                    )
                except RuntimeError as e:
                    assert "Denied" in str(e) or "Review required" in str(e)
                else:
                    raise AssertionError("Policy bypass")
        plan = w.plan(points, {})
        rpc = world.rpc
        count = 0

        def cut(channel, op, *args, **kw):
            nonlocal count
            if op == "apply":
                count += 1
                if count == 2:
                    raise TimeoutError("Deliberate second batch interruption")
            return rpc(channel, op, *args, **kw)

        world.rpc = cut
        try:
            w.execute(plan, journal)
        except TimeoutError:
            assert count == 2
        else:
            raise AssertionError("Missing interruption")
        finally:
            world.rpc = rpc
        assert w.snapshot(points).count("minecraft:stone_bricks") == 1024
        print("Confirmed 1024, restart now")
    elif phase == "resume":
        plan = json.loads(journal.read_text())
        w.execute(plan, journal)
        assert set(w.snapshot(points)) == {"minecraft:stone_bricks"}
        human = next(iter(points))
        manual = w.plan(
            {human: "minecraft:gold_block"}, {human: "minecraft:stone_bricks"}
        )
        w.execute(manual, folder / "manual.json")
        rev = w.reverse(journal)
        assert rev["protected"] == [list(human)]
        w.execute(rev, folder / "undo.json")
        states = w.snapshot(points)
        assert (
            states.count(codec.AIR) == len(points) - 1
            and states[0] == "minecraft:gold_block"
        )
        (folder / "result.json").write_text(
            json.dumps(
                dict(
                    server=w.id,
                    first=1024,
                    resumed=len(points) - 1024,
                    protected=rev["protected"],
                    reverted=states.count(codec.AIR),
                )
            )
        )
        print("Resume, preservation, reversal passed")
    else:
        raise ValueError("Use interrupt or resume")


if __name__ == "__main__":
    main(*sys.argv[1:])
