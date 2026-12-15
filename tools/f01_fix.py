import os
import uuid
from pathlib import Path

from bbb.codec import AIR, dump, load
from bbb.world import World

source = next(Path(os.environ["F"]).glob("*.schem"))
blocks, o, size = load(source)
changes = {}
for x, y, z in [(-2, 34, 14), (-2, 35, 12), (-2, 36, 10)]:
    print("headroom", blocks.pop((x, y, z)))
    changes[x, y - 59, z] = AIR
dump("evidence/F01-clearance.schem", blocks, o, size)
w = World()
w.execute(w.plan(changes), Path("local") / str(uuid.uuid4()))
