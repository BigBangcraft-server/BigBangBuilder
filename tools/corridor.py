"""Run in an isolated lab only. Use a fresh directory per test."""

import json
import shutil
import sys
from pathlib import Path

from bbb import codec, world
from bbb.studio import Lab

lab = Lab(sys.argv[1])
log = Path(sys.argv[2])
log.mkdir(parents=True, exist_ok=True)
blocks = {}
for z in range(10):
    y = 70 + int(z >= 5)
    for x in range(-2, 3):
        blocks[x, y, z] = "minecraft:stone_bricks"
        if abs(x) == 2:
            for h in range(1, 4):
                blocks[x, y + h, z] = "minecraft:bricks"
        if z == 5 and abs(x) < 2:
            blocks[x, y, z] = "minecraft:oak_stairs[facing=south]"
    blocks[-1, y + 1, z] = "minecraft:sea_lantern"
for h, half in enumerate(["lower", "upper"]):
    blocks[0, 71 + h, 2] = (
        "minecraft:oak_door[half=" + half + ",open=true,facing=south]"
    )
journal = log / "journal.json"
if sys.argv[3] == "apply":
    plan = (
        json.loads(journal.read_text()) if journal.exists() else lab.w.plan(blocks, {})
    )
    lab.w.execute(plan, journal)
    route = lab.walk([[0.5, 71 + (int(z >= 5)), z + 0.5] for z in range(10)])
    (log / "route.json").write_text(json.dumps(route))
    print(route["passed"], route["reached"], route["end"])
    shutil.copy(lab.capture([0.5, 72, -2.5], 0, 10), log / "corridor.png")
    assert route["passed"]
else:
    before = lab.w.snapshot(blocks)
    mismatches = [
        (p, v, s) for (p, v), s in zip(blocks.items(), before) if not world.equal(s, v)
    ]
    assert not mismatches, mismatches[:4]
    undo = lab.w.reverse(journal)
    lab.w.execute(undo, log / "undo.json")
    assert set(lab.w.snapshot(blocks)) == {codec.AIR}
    print("Reboot readback and undo passed", len(before))
