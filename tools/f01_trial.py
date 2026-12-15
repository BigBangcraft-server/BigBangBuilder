import json
import shutil
from pathlib import Path

from bbb.world import capture, rpc, walk


def rot(x, z, i):
    for _ in range(i):
        x, z = -z, x
    return x, z


path = [rot(x, -2, i) for i in range(4) for x in (-2, -1, 0, 1)]
path = path[2:] + path[:2]
points = [[0.5, -60, -1.5]] + [[0.5, -59 + min(z, 3), z + 0.5] for z in range(11)]
for n in range(1, 64):
    x, z = path[n % 16]
    points.append([x + 0.5, -56 + n / 2, z + 12.5])
points.extend([[-0.5, -24, 9.5], [0.5, -24, 9.5], [0.5, -24, 8.5], [0.5, -24, 7.5]])
r = walk(points)
print(r["passed"], r["reached"], len(points), r["trail"][-4:], rpc("client", "cap"))
Path("evidence/F01-route.json").write_text(
    json.dumps({"points": points, **r}, indent=1)
)
shutil.copy(capture(), "evidence/F01-stairs.png")
