from pathlib import Path
from bbb import procedural as api, store


def build():
    src = Path("examples/centro.py").read_text()
    p = store.Project("DemoCentre")
    for i, params in enumerate(
        [
            {"main": 5, "tower_x": -9, "tower_z": 15, "tower": 19},
            {"main": 7, "tower_x": 0, "tower": 23},
            {"tower": 21},
            {"tower": 22, "courtyard": True},
        ]
    ):
        proposal = api.register(p, src, params)
        r = api.select(p, i, "candidate" + str(i), proposal["id"])
        print(p.build(r), p.check(r))
        print(p.view(r, az=29, el=12, res=700, samples=4))


if __name__ == "__main__":
    build()
