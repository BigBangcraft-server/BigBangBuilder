"""Independent design from the lighthouse concept and dimensions. No imported schematic."""

import json
import math
from pathlib import Path
from shutil import copyfile

from bbb.codec import atomic
from bbb.design import city, rot
from bbb.render import view
from bbb.store import Project

T = "waxed_oxidized_cut_copper"
G = "waxed_cut_copper"
W = "dark_oak_planks"
L = "shroomlight"
Q = ["sandstone", "smooth_sandstone", "cut_sandstone", "smooth_sandstone"]
B = ["stone_bricks", "andesite", "stone_bricks", "mossy_stone_bricks"]


def lighthouse():
    parts = []

    def add(id, kind, at, block, **kw):
        parts.append(dict(id=id, kind=kind, at=at, block=block, **kw))

    def roundpart(id, y, r, h, m, tube=True):
        add(id, "tube" if tube else "cylinder", [0, y, 12], m, radius=r, height=h)

    def detail(id, rows):
        parts.append(dict(id=id, kind="blocks", rows=rows))

    roundpart("base", -1, 12, 1, B, False)
    roundpart("courtyard", -1, 9, 1, "polished_andesite", False)
    add("path", "box", [-2, -1, 0], "polished_andesite", to=[4, 0, 7])
    roundpart("wall", 0, 6, 11, Q)
    roundpart("wall-mid", 11, 5, 13, Q)
    roundpart("wall-top", 24, 4, 11, Q)
    for i, (y, r, m) in enumerate(
        [
            (0, 7, B),
            (1, 7, B),
            (9, 6, T),
            (10, 6, T),
            (11, 5, T),
            (22, 5, T),
            (23, 5, T),
            (24, 4, T),
            (33, 5, W),
            (34, 6, T),
        ]
    ):
        roundpart(f"belt-{i}", y, r, 1, m)
    # Square spiral at half-block intervals around a structural core.
    add("core", "box", [-1, 0, 11], "stripped_spruce_log", to=[2, 33, 2])
    perimeter = [rot(x, -2, i) for i in range(4) for x in range(-2, 2)]
    path = perimeter[2:] + perimeter[:2]
    steps = []
    cuts = []
    walk = [[0.5, 0, z + 0.5] for z in range(11)]
    for i in range(1, 73):
        x, z = path[i % 16]
        y = (i + 1) // 2 - 1
        steps.append([x, y, 12 + z, "spruce_slab" if i % 2 else "spruce_planks"])
        walk.append([x + 0.5, i / 2, 12.5 + z])
        if i >= 66:
            cuts.append([x, 35, 12 + z, "air"])
    # Last step arrives at the south gallery.
    walk.extend([[0.5, 36, 15.5], [0.5, 36, 16.5], [0.5, 36, 17.5]])
    roundpart("gallery", 35, 7, 1, "spruce_planks", False)
    detail("stairwell", cuts)
    detail("spiral", steps)
    decor = []
    for i in range(4):

        def put(x, y, z, m):
            X, Z = rot(x, z, i)
            decor.append([X, y, 12 + Z, m])

        for y, r in [(5, 6), (16, 5), (27, 4)]:
            for j in range(4):
                put(0, y + j, -r, "yellow_stained_glass")
                put(1, y + j, -r, "cut_sandstone")
                put(-1, y + j, -r, "cut_sandstone")
            for dx in (-1, 0, 1):
                put(dx, y - 1, -r - 1, "stone_brick_slab")
        for x in [-6, 6]:
            for j in range(5):
                put(x, j, -8, [B, "stone_bricks", G, "dark_oak_planks", "lantern"][j])
            for j in [-1, 0, 1]:
                put(x + j, 0, -7, "flowering_azalea_leaves[persistent=true]")
        for x, z in [(4, -4), (3, -5)]:
            for y in range(2, 9):
                put(x, y, z, "quartz_pillar")
            put(x, 9, z, G)
        for y in (14, 20, 26, 31):
            put(0, y, -1, L)
        for x in [-4, 0, 4]:
            put(x, 36, -(6 if x else 7), G)
            put(x, 37, -(6 if x else 7), "lantern")
        for x in [-2, 2]:
            for y in range(36, 43):
                put(x, y, -3, "dark_oak_log")
        for y in range(37, 42):
            for x in [-1, 0, 1]:
                put(x, y, -3, "orange_stained_glass" if x else "yellow_stained_glass")
    detail("windows", decor)
    for y in [36, 42]:
        roundpart("gallery-rim-" + str(y), y, 3, 1, W)
    roundpart("lamp", 38, 2, 4, L, False)
    detail(
        "lamp-door", [[0, y, 15, "air"] for y in range(36, 39)] + [[2, 36, 14, "air"]]
    )
    for i in range(4):
        rows = []
        for dx in [-1, 1]:
            for h, radius in [(5, 6), (16, 5), (27, 4)]:
                for y in range(h - 1, h + 4):
                    x, z = rot(dx, -radius - 1, i)
                    rows.append(
                        [
                            x,
                            y,
                            12 + z,
                            "chiseled_sandstone"
                            if y in [h - 1, h + 3]
                            else "cut_sandstone",
                        ]
                    )
                x, z = rot(0, -radius - 1, i)
                rows.append([x, h + 3, 12 + z, "waxed_weathered_cut_copper_slab"])
            for j in range(4):
                x, z = rot(dx * (2 + j), -9, i)
                for y in range(-1, 1 + (j % 2)):
                    rows.append(
                        [
                            x,
                            y,
                            12 + z,
                            B if y <= 0 else "azalea_leaves[persistent=true]",
                        ]
                    )
            for j in range(3):
                x, z = rot(dx, -4, i)
                rows.append([x, 38 + j, 12 + z, "dark_oak_fence"])
            for j in range(5):
                x, z = rot(3 * dx, -6, i)
                rows.append(
                    [
                        x,
                        j,
                        12 + z,
                        B if j < 2 else "flowering_azalea_leaves[persistent=true]",
                    ]
                )
        detail("cornice-" + str(i), rows)
    detail(
        "door-trim",
        [[x, 5 - abs(x) // 2, 4, T] for x in range(-2, 3)]
        + [[x, 3, 4, "lantern[hanging=true]"] for x in (-2, 2)],
    )
    for y, r, m in [
        (42, 6, W),
        (43, 6, T),
        (44, 5, T),
        (45, 4, T),
        (46, 2, G),
        (47, 0, "lightning_rod"),
    ]:
        roundpart("roof-" + str(y), y, r, 1, m, False)
    rail = []
    for x in range(-7, 8):
        for z in range(-7, 8):
            if (
                6.55 < math.hypot(x, z) < 7.5
                and (x and z)
                and not (abs(x) == 4 and abs(z) == 6 or abs(x) == 6 and abs(z) == 4)
            ):
                rail.append([x, 36, z + 12, "dark_oak_slab"])
    detail("balustrade", rail)
    add("door", "box", [-1, 0, 4], "air", to=[2, 3, 3])
    add("portal", "arch", [0, 0, 5], "cut_sandstone", radius=2, height=5)
    return dict(
        size=[25, 49, 25],
        origin=[-12, -1, 0],
        seed=42,
        parts=parts,
        routes={"varanda": [[0, -1, 0], [0, 35, 17]]},
        waypoints={"varanda": walk},
    )


def harbor():
    lots = [
        dict(id="mercado", at=[-10, 0, 10], block="smooth_sandstone", rotation=180),
        dict(
            id="banco",
            at=[10, 0, 10],
            block="quartz_bricks",
            rotation=180,
            roof="dark_prismarine",
        ),
        dict(
            id="pousada", at=[10, 0, 31], block="birch_planks", roof="red_nether_bricks"
        ),
        dict(id="biblioteca", at=[-10, 0, 31], block="bricks"),
    ]
    streets = [
        dict(id="avenida", path=[[0, 0, 0], [0, 0, 40]], radius=2, block=B),
        dict(id="rua", path=[[-21, 0, 20], [21, 0, 20]], radius=2, block=B),
    ]
    s = city(lots, streets, [-24, -1, -3], [49, 25, 50])
    s["parts"].insert(
        0,
        dict(
            kind="box", id="jardim", at=[-24, 0, -3], to=[48, 0, 49], block="moss_block"
        ),
    )
    s["parts"].append(
        dict(
            id="praca",
            kind="cylinder",
            radius=5,
            height=1,
            block="smooth_sandstone",
            at=[0, 0, 20],
        )
    )
    for x in [-10, 10]:
        s["parts"].append(
            dict(
                id="passagem" + str(x),
                kind="road",
                path=[[x, 0, 15], [x, 0, 26]],
                radius=1,
                block=B,
            )
        )
        for z in [5, 15, 25, 35]:
            s["parts"].append(
                dict(
                    id="arvore" + str(x) + "_" + str(z),
                    kind="tree",
                    at=[2 * x, 1, z],
                    height=6,
                    block=W,
                )
            )
    for idx, (x, z) in enumerate([(-4, 17), (4, 17), (-4, 23), (4, 23)]):
        s["parts"].append(
            dict(
                id="poste" + str(idx),
                kind="blocks",
                rows=[
                    [x, 1, z, "stone_bricks"],
                    [x, 2, z, "dark_oak_log"],
                    [x, 3, z, "dark_oak_log"],
                    [x, 4, z, "lantern"],
                ],
            )
        )
    s["routes"] = {v["id"]: [[0, 0, 20], v["at"]] for v in lots}
    return s


def demo(name, spec):
    p = Project(name)
    last = p.status()["latest"].get("id", 0)
    r = (
        last
        if last and p.revision(last)[1] == spec
        else p.save(last, spec, "version" + str(last + 1))
    )
    print(p.build(r)["blocks"], p.check(r))
    folder = Path("evidence")
    path = folder / (name + ".schem")
    copyfile(p.file(r), path)
    view(
        path,
        folder / (name + ".png"),
        p.owners(r),
        el=25 if name == "aurora" else 47,
        res=760,
        samples=9,
    )
    atomic("examples/" + name + ".json", json.dumps(spec, indent=1).encode())


if __name__ == "__main__":
    demo("aurora", lighthouse())
    demo("porto", harbor())
