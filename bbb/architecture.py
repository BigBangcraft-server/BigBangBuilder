"""Parametric civic hall with a central stair, two galleries and furnished landings."""


def hall(c, put):
    r = c.get("radius", 9)
    d = c.get("depth", 7)
    h = c.get("storey", 6)
    if not (8 <= r <= 40 and 6 <= d <= 32 and 5 <= h <= d):
        raise ValueError("Hall proportions require r>=8 and 5 <= storey <= depth")
    wood = c.get("frame", "dark_oak_log")
    roof = c.get("roof", "deepslate_tiles")
    stone = c.get("block", "stone_bricks")

    def box(x1, y1, z1, x2, y2, z2, v, tag):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                for y in range(y1, y2 + 1):
                    put((x, y, z), v, tag)

    for base in (0, h):
        for x in range(-r, r + 1):
            for z in range(-d, d + 1):
                if base and abs(x) <= 1 and -2 <= z < h:
                    continue
                put(
                    (x, base, z),
                    "spruce_planks" if abs(x) > 1 else "red_wool",
                    "gallery",
                )
        for sign in (-1, 1):
            for i in range(-r, r + 1):
                door = base == 0 and sign < 0 and abs(i) < 2
                for y in range(1, h + 1):
                    if door and y < 5:
                        continue
                    m = (
                        wood
                        if abs(i) in (r, 2, 6) or y == h
                        else stone
                        if y == 1
                        else "light_blue_stained_glass"
                        if abs(i) % 4 == 0 and y < h - 1
                        else "calcite"
                    )
                    put((i, base + y, d * sign), m, "facade")
            for z in range(-d + 1, d):
                for y in range(1, h + 1):
                    m = (
                        wood
                        if z % 4 == 0 or y == h
                        else stone
                        if y == 1
                        else "yellow_stained_glass"
                        if z % 4 == 2 and y < h - 1
                        else "smooth_sandstone"
                    )
                    put((r * sign, base + y, z), m, "side")
            for x in (2, 6, r):
                box(
                    sign * x,
                    base + 1,
                    -d - 1,
                    sign * x,
                    base + h,
                    -d - 1,
                    wood,
                    "pillars",
                )
                put((sign * x, base + 1, -d - 1), "chiseled_stone_bricks", "plinth")
            box(
                sign * 2,
                base + h - 1,
                -d - 2,
                sign * 2,
                base + h,
                -d - 2,
                "spruce_planks",
                "beam",
            )
            put((sign * 2, base + h - 2, -d - 2), "lantern[hanging=true]", "lighting")
            box(
                sign * (r - 1),
                base + 1,
                1,
                sign * (r - 1),
                base + 3,
                d - 1,
                "bookshelf",
                "archive",
            )
            for z in (-3, 0, 3):
                put(
                    (sign * 5, base + 1, z),
                    "spruce_stairs[facing=" + ("west" if sign > 0 else "east") + "]",
                    "seats",
                )
                put((sign * 6, base + 1, z), "dark_oak_planks", "desk")
                put((sign * 6, base + 2, z), "lantern", "lighting")
            if base:
                box(sign * 2, h + 1, -1, sign * 2, h + 1, h - 1, "oak_fence", "railing")
        for z in (-d - 1, d + 1):
            box(
                -r,
                base + h,
                z,
                r,
                base + h,
                z,
                "stripped_spruce_log[axis=x]",
                "cornice",
            )
        box(-r + 1, base, -d + 1, r - 1, base, -d + 1, "polished_andesite", "threshold")
    for i in range(h):
        box(-1, i + 1, i, 1, i + 1, i, "spruce_stairs[facing=south]", "stair")
    box(-3, 0, -d - 3, 3, 0, -d - 1, "stone_bricks", "porch")
    for x in range(-r - 1, r + 2):
        top = 2 * h + 1 + (r + 1 - abs(x)) // 2
        for sign in (-1, 1):
            box(
                x,
                2 * h + 1,
                d * sign,
                x,
                top - 1,
                d * sign,
                wood if x % 3 == 0 else "smooth_sandstone",
                "gable",
            )
        box(x, top, -d - 2, x, top, d + 1, roof if x else "waxed_cut_copper", "roof")
        put((x, top, -d - 2), "dark_oak_planks", "trim")
    for x in range(-3, 4):
        box(
            x,
            h + 1 + (3 - abs(x)) // 2,
            -d - 3,
            x,
            h + 1 + (3 - abs(x)) // 2,
            -d - 1,
            roof,
            "canopy",
        )
    for x in range(-1, 2):
        for y in range(-1, 2):
            put(
                (x, 2 * h + 2 + y, -d - 1),
                "gold_block" if abs(x) + abs(y) == 1 else "dark_oak_planks",
                "crest",
            )
    for sign in (-1, 1):
        box(sign * 4, 2 * h, -d + 2, sign * 4, 2 * h + 5, -d + 2, "bricks", "chimney")
        put((sign * 4, 2 * h + 6, -d + 2), "stone_brick_slab", "cap")
