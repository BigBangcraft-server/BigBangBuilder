"""Four independent style studies. Run via script_register with params.style."""

s = scene
style = params["style"]
s.bounds([-32, -5, -32], [65, 55, 65])
B = s.box
P = s.block
s.part("terrain")
wood = "dark_oak_planks"
leaf = "flowering_azalea_leaves[persistent=true]"
stone = "stone_bricks"
B((-31, -3, -31), (31, -1, 31), "stone")
B((-31, 0, -31), (31, 0, 31), "moss_block")


def tree(x, y, z, bloom=False):
    h = rng.randint(5, 8)
    B((x, y + 1, z), (x, y + h, z), "dark_oak_log")
    for dx, dz, k in [(-2, 0, -1), (1, 1, 0), (0, -2, 1)]:
        s.revolve(
            x + dx,
            z + dz,
            [(2, y + h + k - 1), (3, y + h + k), (1, y + h + k + 2)],
            "cherry_leaves[persistent=true]" if bloom else leaf,
        )


def hall(tag, x, y, z, w, d, mode):
    s.part(tag, uses=["terrain"])
    wall = {
        "alpine": "spruce_planks",
        "zen": "white_terracotta",
        "keep": stone,
        "glass": "light_blue_stained_glass",
    }[mode]
    frame = {
        "alpine": "dark_oak_log",
        "zen": "red_terracotta",
        "keep": "polished_andesite",
        "glass": "smooth_quartz",
    }[mode]
    B((x - w, y, z - d), (x + w, y, z + d), "birch_planks")
    B((x - w, y + 1, z - d), (x + w, y + 6, z + d), wall)
    s.cut((x - w + 1, y + 1, z - d + 1), (x + w - 1, y + 5, z + d - 1))
    for sign in (-1, 1):
        for j in [-w, -w // 2, w // 2, w]:
            B((x + j, y + 1, z + sign * d), (x + j, y + 6, z + sign * d), frame)
        for j in [-w + 2, w - 2]:
            B(
                (x + j, y + 2, z + sign * d),
                (x + j + 1, y + 4, z + sign * d),
                "yellow_stained_glass" if mode != "glass" else "glass",
            )
        for j in [-d + 2, 0, d - 2]:
            B((x + w * sign, y + 2, z + j), (x + w * sign, y + 4, z + j), "glass")
        B((x + sign * (w - 2), y + 1, z - 2), (x + sign * (w - 2), y + 1, z + 2), wood)
        P(x + sign * (w - 2), y + 2, z, "lantern")
        P(x + sign * 2, y + 6, z, "ochre_froglight")
    B((x - w + 1, y + 1, z + d - 1), (x + w - 1, y + 3, z + d - 1), "bookshelf")
    B((x - 1, y, z - d), (x + 1, y, z + 2), "red_wool")
    s.cut((x - 1, y + 1, z - d), (x + 1, y + 4, z - d))
    s.room(tag, tag, [x - w + 1, y + 1, z - d + 1, x + w - 1, y + 5, z + d - 1])
    if mode == "glass":
        B((x - w - 2, y + 6, z - d - 2), (x + w + 2, y + 6, z + d + 2), "smooth_quartz")
        for a in range(-w, w, 4):
            P(x + a, y + 6, z - d - 1, "sea_lantern")
    else:
        roof = (
            "dark_prismarine"
            if mode == "zen"
            else "deepslate_tiles"
            if mode == "keep"
            else "spruce_planks"
        )
        for a in range(-w - 2, w + 3):
            for b in range(-d - 2, d + 3):
                t = min(w + 2 - abs(a), d + 2 - abs(b))
                rise = (
                    (t * t // 9 + max(0, min(abs(a) - w, abs(b) - d)))
                    if mode == "zen"
                    else t
                )
                h = y + 7 + rise
                B((x + a, h - 1, z + b), (x + a, h, z + b), roof)
                if not t:
                    P(x + a, h - 1, z + b, wood)
        if mode == "zen":
            for a in [-w, w]:
                for b in [-d, d]:
                    P(x + a, y + 7, z + b, "gold_block")


if style == "castle":
    B((-31, 0, -18), (31, 0, -9), "cyan_stained_glass")
    B((-3, 0, -24), (3, 0, -4), "spruce_planks")
    for sign in [-1, 1]:
        for z in range(-23, -7, 4):
            B((4 * sign, -2, z), (4 * sign, 1, z), "dark_oak_log")
            P(4 * sign, 2, z, "lantern")
        B((4 * sign, 1, -23), (4 * sign, 1, -8), wood)
    hall("keep", 0, 0, 11, 10, 8, "keep")
    s.part("walls")
    for z in [-6, 22]:
        B((-18, 1, z), (18, 7, z + 2), stone)
        for a in range(-18, 19, 2):
            P(a, 8, z, stone)
    s.cut((-2, 1, -6), (2, 5, -4))
    B((-2, 0, -5), (2, 0, 2), "polished_andesite")
    for sign in [-1, 1]:
        x = sign * 18
        B((x - 1, 1, -6), (x + 1, 7, 22), stone)
        for t in range(-4, 22, 2):
            P(x + sign, 8, t, stone)
        for z in [-6, 22]:
            h = params.get("height", 15) + (4 if z == 22 else 0)
            s.revolve(x, z, [(6, 1), (5, 4), (5, h), (6, h + 1)], stone, 1)
            s.revolve(x, z, [(6, h + 2), (6, h + 3), (0, h + 13)], "deepslate_tiles")
            B((x, h + 13, z), (x, h + 17, z), "spruce_log")
            B((x + 1, h + 15, z), (x + 4, h + 17, z), "red_wool")
            for y in [4, 10, h - 2]:
                B((x, y, z - 5), (x, y + 1, z - 5), "shroomlight")
            B((x - 5, 7, z - 4), (x + 5, 7, z + 4), "polished_andesite")
            s.cut((x - 1, 8, z - 6), (x + 1, 10, z + 6))
        for t in range(7):
            B((sign * (6 + t), 1, -5), (sign * (6 + t), t + 1, -3), "polished_andesite")
        s.cut((sign * 11, 8, -6), (sign * 20, 11, -4))
        s.route("wall" + str(sign + 1), (0, 0, -4), (x, 7, -5))
    s.route("bridge", (0, 0, -23), (0, 0, 11))
elif style == "village":
    B((-2, 0, -30), (2, 0, 25), "polished_diorite")
    for i, (x, z, w, d) in enumerate(
        [(-16, -11, 7, 6), (16, -9, 9, 8), (-16, 14, 10, 7), (15, 16, 6, 5)]
    ):
        B((x - 1, 0, z - d - 4), (x + 1, 0, z), "polished_diorite")
        B((0, 0, z - d - 5), (x, 0, z - d - 3), "polished_diorite")
        hall("pavilion" + str(i), x, 0, z, w, d, "zen")
        s.route("garden" + str(i), (0, 0, -28), (x, 0, z))
        tree(26 * (1 if x > 0 else -1), 0, z - d - 3, True)
    s.part("gate")
    for x in [-4, 4]:
        B((x, 1, -25), (x, 11, -25), "red_concrete")
    B((-7, 8, -25), (7, 8, -25), "red_concrete")
    B((-8, 11, -26), (8, 11, -24), wood)
    for x in [-8, 8]:
        B((x, 12, -26), (x, 12, -24), wood)
    for z in (-8, 3, 16, 25):
        tree(-5, 0, z, True)
elif style == "house":
    B((-23, 0, -23), (23, 0, 20), "polished_diorite")
    B((4, 0, -21), (20, 0, -8), "cyan_stained_glass")
    hall("living", 0, 0, 6, 17, 10, "glass")
    hall("studio", -6, 6, 8, 9, 8, "glass")
    s.part("terrace")
    for x in [-19, -16, -13]:
        B((x, 1, -6), (x, 14, -5), "stripped_jungle_log")
    for x in range(6, 18, 3):
        B((x, 7, -5), (x, 7, 17), leaf)
    s.cut((-7, 1, -6), (-5, 6, -2))
    for t in range(6):
        B((-7, 1, -7 + t), (-5, 1 + t, -7 + t), "smooth_quartz")
    B((-7, 6, -2), (-5, 6, -1), "smooth_quartz")
    s.route("lounge", (0, 0, -22), (0, 0, 5))
    s.route("studio", (-6, 0, -8), (-6, 6, 6))
    for x in [-26, 26]:
        for z in range(-18, 21, 9):
            tree(x, 0, z)
elif style == "ridge":
    for x in range(-31, 32):
        for z in range(-31, 32):
            h = max(
                0, (z + 21) // 3 + int(2 * math.sin(x / 6)) + max(0, abs(x) - 19) // 2
            )
            if abs(x) < 3:
                h = max(0, (z + 21) // 3)
            B((x, 0, z), (x, h, z), "stone")
            P(x, h, z, "moss_block" if h < 18 else "snow_block")
            if abs(x) < 3:
                P(x, h, z, "stone_bricks")
    for i, (x, z) in enumerate([(-14, -9), (14, -6), (-14, 16), (14, 20)]):
        y = (z - 9 + 21) // 3
        B((x - 8, -1, z - 9), (x + 8, y, z + 7), "stone_bricks")
        s.cut((x - 8, y + 1, z - 9), (x + 8, 25, z + 7))
        B((x, y, z - 9), (0, y, z - 9), "polished_andesite")
        s.cut((x, y + 1, z - 9), (0, 25, z - 9))
        B((x, y, z - 9), (x, y, z), "polished_andesite")
        hall("chalet" + str(i), x, y, z, 6, 5, "alpine")
        s.route("climb" + str(i), (0, 0, -27), (x, y, z))
    for x in [-27, 27]:
        for z in [-17, -7, 7, 19]:
            tree(x, max(0, (z + 21) // 3 + int(2 * math.sin(x / 6)) + 4), z)
    for x in range(-31, 32):
        if abs(x) > 3:
            B((x, 0, -27), (x, 0, -24), "blue_stained_glass")
    s.route("ridge", (0, 0, -27), (0, 17, 30))
else:
    raise ValueError("Unknown style")

s.part("finish", uses=["terrain"])
if style == "castle":
    for a in [-1, 1]:
        for z in [-6, 22]:
            x = a * 18
            h = params.get("height", 15) + (4 if z == 22 else 0)
            for y, r in [(2, 6), (8, 5), (h, 6)]:
                s.revolve(x, z, [(r, y), (r, y)], "polished_deepslate", 1)
            s.cut((a * 11, 8, z - 1), (a * 20, 11, z + 2))
            for sign in [-1, 1]:
                for y in (4, 10, h - 2):
                    B(
                        (x + sign * 2, y, z - 5),
                        (x + sign * 2, y + 1, z - 5),
                        "yellow_stained_glass",
                    )
                B(
                    (x + sign * 3, 1, z - 5),
                    (x + sign * 3, h, z - 5),
                    "polished_andesite",
                )
        for x in [4, 10]:
            B((a * x, 1, -8), (a * x, 10, -6), "polished_deepslate")
            B((a * x, 3, -9), (a * x, 8, -9), "red_wool")
            P(a * x, 9, -9, "gold_block")
            P(a * x, 11, -7, "lantern")
        for x in [8, 16, 25]:
            tree(x * a, 0, -24)
        for z in [-14, -4, 6, 16]:
            tree(26 * a, 0, z)
        B((a * 6, 1, -7), (a * 8, 2, -7), leaf)
    B((-4, 6, -7), (4, 9, -7), "polished_andesite")
    B((-5, 10, -8), (5, 10, -6), "deepslate_tiles")
    for x in range(-4, 5, 2):
        P(x, 11, -7, stone)
    B((-1, 7, -8), (1, 9, -8), "red_wool")
    P(0, 8, -9, "gold_block")
elif style == "village":
    for x in [-5, 5]:
        for z in [-21, -11, 0, 10, 20]:
            B((x, 1, z), (x, 2, z), wood)
            P(x, 3, z, "shroomlight")
            B((x - 1, 4, z - 1), (x + 1, 4, z + 1), "dark_prismarine_slab")
    for x in [-18, 18]:
        for z in [-25, 1, 26]:
            s.revolve(x, z, [(4, 0), (4, 0)], "prismarine")
            s.revolve(x, z, [(3, 0), (3, 0)], "cyan_stained_glass")
    for i, (x, z, w, d) in enumerate(
        [(-16, -11, 7, 6), (16, -9, 9, 8), (-16, 14, 10, 7), (15, 16, 6, 5)]
    ):
        for side in [-1, 1]:
            B(
                (x + side * (w - 1), 1, z - d - 2),
                (x + side * (w - 1), 6, z - d - 2),
                "red_terracotta",
            )
            P(x + side * 3, 5, z - d - 1, "shroomlight")
        B((x - w, 6, z - d - 2), (x + w, 6, z - d - 2), wood)
        if i == 1:
            for y, rr in [(15, 6), (20, 4)]:
                B(
                    (x - rr + 2, y - 5, z - rr + 2),
                    (x + rr - 2, y, z + rr - 2),
                    "red_terracotta",
                )
                for k in range(rr + 1):
                    B(
                        (x - rr + k, y + k // 2, z - rr + k),
                        (x + rr - k, y + k // 2, z + rr - k),
                        "dark_prismarine",
                    )
            B((x, 22, z), (x, 26, z), "gold_block")
elif style == "house":
    for z in [-16, -11]:
        B((-3, 1, z), (1, 1, z + 1), "birch_slab")
        B((-3, 1, z), (-3, 1, z + 1), "stripped_spruce_log")
    for i in range(9):
        B((3 + i * 2, 11, -5), (3 + i * 2, 11, 1), "dark_oak_slab")
    for x in [3, 19]:
        B((x, 7, -5), (x, 10, -5), "stripped_jungle_log")
        B((x, 7, 1), (x, 10, 1), "stripped_jungle_log")
    for z in [-5, 1]:
        B((3, 10, z), (19, 10, z), "stripped_jungle_log")
    for z in [-23, 19]:
        B((-22, 1, z), (-11, 1, z), leaf)
        B((7, 1, z), (21, 1, z), leaf)
    for i in range(5):
        B((9, 7, 6 + i * 2), (17, 7, 6 + i * 2), "birch_slab")
    for x in [-24, 24]:
        B((x, 1, -19), (x, 1, 19), leaf)
else:
    for sign in [-1, 1]:
        for z in range(-21, 30, 6):
            y = (z + 21) // 3
            B((sign * 3, y - 3, z), (sign * 3, y + 2, z), "dark_oak_log")
            P(sign * 3, y + 3, z, "lantern")
    for i, (x, z) in enumerate([(-14, -9), (14, -6), (-14, 16), (14, 20)]):
        y = (z + 12) // 3
        B((x + 3, y + 6, z + 2), (x + 4, y + 14 + i, z + 3), "bricks")
        for a in [-5, 5]:
            B((x + a, y + 1, z - 7), (x + a, y + 6, z - 7), "stripped_spruce_log")
            P(x + a, y + 1, z - 8, leaf)
        B((x - 5, y + 6, z - 7), (x + 5, y + 6, z - 7), wood)
        for a in [-3, 3]:
            P(x + a, y + 5, z - 7, "lantern[hanging=true]")
        for t in range(-6, 7):
            if abs(t) >= 2:
                P(x + t, y + 1, z - 9, "spruce_fence")
