"""Six lots, two avenues, a stepped plaza and six independent walking checks."""

import os

from bbb.store import Project


def district():
    def level(x):
        return -1 if x < -8 else 1 if x > 8 else 0

    parts = []

    def add(key, kind, **kwargs):
        parts.append(dict(id=key, kind=kind, **kwargs))

    add(
        "terreno",
        "terrain",
        block="coarse_dirt",
        surface="moss_block",
        floor=-2,
        columns=[[x, z, level(x)] for x in range(-25, 26) for z in range(-19, 20)],
    )
    for z in range(-2, 3):
        add(
            "rua_" + str(z),
            "blocks",
            rows=[
                [x, level(x), z, "polished_andesite" if abs(z) == 2 else "stone_bricks"]
                for x in range(-25, 26)
            ],
        )
    for idx, x in enumerate([-8, 8]):
        add(
            "alameda" + str(idx),
            "road",
            block="andesite",
            path=[[x, level(x), -19], [x, level(x), 19]],
        )
    add("praca", "box", at=[-6, 0, -5], to=[12, 0, 10], block="smooth_stone")
    add(
        "mosaico",
        "blocks",
        rows=[
            [x, 0, z, "cut_copper"]
            for x in range(-5, 6)
            for z in range(-5, 6)
            if abs(x) + abs(z) == 5
        ],
    )
    add(
        "obelisco",
        "blocks",
        rows=[
            [3, 1, 3, "stone_bricks"],
            [3, 2, 3, "chiseled_stone_bricks"],
            [3, 3, 3, "sea_lantern"],
            [3, 4, 3, "stone_brick_slab"],
        ],
    )
    lots = []
    routes = {}
    names = ["ferreiro", "biblioteca", "mercado", "pousada", "casa", "oficina"]
    for i, key in enumerate(names):
        x = (i % 3 - 1) * 16
        sign = (-1, 1)[i // 3]
        z = sign * 11
        y = level(x)
        kind = i % 3
        add(
            key,
            "house",
            at=[x, y, z],
            rotation=180 if sign == -1 else 0,
            radius=[4, 5, 5][kind],
            depth=4,
            height=[4, 6, 5][kind],
            block=[
                "bricks",
                "calcite",
                "smooth_sandstone",
                "white_terracotta",
                "andesite",
                "stone_bricks",
            ][i],
            roof=["deepslate_tiles", "waxed_oxidized_cut_copper", "red_nether_bricks"][
                kind
            ],
        )
        add(
            "acesso" + str(i),
            "road",
            radius=1,
            path=[[x, y, sign * 3], [x, y, sign * 6]],
            block="polished_andesite",
        )
        if kind == 0:
            add(
                "chamine" + str(i),
                "box",
                at=[x + 2, y + 4, z],
                to=[0, 6, 0],
                block="bricks",
            )
        if kind == 1:
            add(
                "torre" + str(i),
                "box",
                at=[x - 3, y + 8, z],
                to=[1, 3, 1],
                block="dark_oak_planks",
            )
        if kind == 2:
            add(
                "toldo" + str(i),
                "blocks",
                rows=[
                    [
                        x + j,
                        y + 4,
                        z - sign * 6,
                        "yellow_wool" if j % 2 else "white_wool",
                    ]
                    for j in range(-3, 4)
                ],
            )
        decor = [
            ("anvil", "smithing_table"),
            ("bookshelf", "lectern"),
            ("melon", "pumpkin"),
            ("bookshelf", "red_wool"),
            ("bookshelf", "flowering_azalea_leaves[persistent=true]"),
            ("crafting_table", "loom"),
        ][i]
        add(
            "interior" + str(i),
            "blocks",
            rows=[
                [x - 2, y + 1, z, decor[0]],
                [x - 2, y + 1, z + sign, decor[1]],
                [x + 2, y + 1, z, "spruce_stairs[facing=east]"],
                [x + 2, y + 1, z + sign, "spruce_stairs[facing=east]"],
            ],
        )
        lots.append(
            dict(
                id=key,
                district="Colinas",
                bounds=[[x - 6, y, z - 6], [x + 6, y + 12, z + 6]],
            )
        )
        routes[key] = [[0, 0, 0], [x, y, z]]
        lamp = x - 4
        add(
            "poste" + str(i),
            "blocks",
            rows=[
                [lamp, y + h, sign * 4, "spruce_fence" if h < 4 else "sea_lantern"]
                for h in range(1, 5)
            ],
        )
        tree = x + 6
        add("arvore" + str(i), "tree", height=5, at=[tree, y + 1, sign * 5])
    return dict(
        seed=2026,
        size=[51, 17, 39],
        origin=[-25, -2, -19],
        parts=parts,
        lots=lots,
        routes=routes,
    )


if __name__ == "__main__":
    if "BBB_HOME" not in os.environ:
        raise RuntimeError("Use an isolated BBB_HOME")
    p = Project("Bairro")
    original = district()
    original["parts"] = [
        part for part in original["parts"] if not part["id"].startswith("interior")
    ]
    original["parts"][0].update(block="dirt")
    original["parts"][0].pop("surface")
    first = p.save(0, original, "bairro_v1")
    r = p.save(first, district(), "bairro_v2")
    print(p.build(r)["blocks"], p.check(r))
