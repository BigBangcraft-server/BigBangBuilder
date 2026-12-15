"""Named procedural components in anchor space. One city can reference many independent lots."""

import itertools
import math
import random
import re
from dataclasses import dataclass, field

from .codec import AIR, length, load, state


def rot(x, z, n):
    for _ in range(n % 4):
        x, z = -z, x
    return x, z


def turn(s, n):
    axes = ["north", "east", "south", "west"]
    s = re.sub(
        r"\b(north|west|south|east)\b", lambda m: axes[(axes.index(m[0]) + n) % 4], s
    )
    if n % 2:
        s = re.sub(
            "axis=[xz]", lambda m: "axis=" + ("z" if m[0][-1] == "x" else "x"), s
        )
    return s


def span(a, b):
    return range(min(a, b), max(a, b) + 1)


def points(a, b):
    return itertools.product(*(span(x, y) for x, y in zip(a, b, strict=True)))


def line(a, b):
    size = max(1, *[abs(x - y) for x, y in zip(a, b)])
    for i in range(size + 1):
        yield tuple(round(x + (y - x) * i / size) for x, y in zip(a, b))


@dataclass
class Model:
    blocks: dict = field(default_factory=dict)
    owners: dict = field(default_factory=dict)
    sectors: dict = field(default_factory=dict)

    def put(self, p, s, owner):
        key = tuple(v // 16 for v in p)
        if s == AIR:
            self.blocks.pop(p, None)
            self.owners.pop(p, None)
            self.sectors.get(key, set()).discard(p)
        else:
            self.blocks[p] = s
            self.owners[p] = owner
            self.sectors.setdefault(key, set()).add(p)

    def box(self, lo, hi):
        for sec in points([i // 16 for i in lo], [i // 16 for i in hi]):
            for p in self.sectors.get(sec, ()):
                if all(x <= v <= y for x, y, v in zip(lo, hi, p)):
                    yield p


def component(c, put, asset):
    kind = c["kind"]
    m = c.get("block", "stone_bricks")

    def fill(a, b, v=m, label=""):
        for p in points(a, b):
            put(p, v, label)

    def disk(r, y, v, label="", ring=False):
        for x, z in itertools.product(range(-r, r + 1), repeat=2):
            d = math.hypot(x, z)
            if d < r + 0.5 and (not ring or d >= r - 0.65):
                put((x, y, z), v, label)

    if kind == "native":
        from .procedural import raster
        for pos, value in raster(c["ops"]):
            put(pos,value,"")
    elif kind == "hall":
        from .architecture import hall
        hall(c, put)
    elif kind == "terrain":
        floor = c["floor"]
        for x, z, height in c["columns"]:
            if height < floor:
                raise ValueError("Terrain below floor")
            if height > floor:
                fill((x, floor, z), (x, height - 1, z), m, "foundation")
            put((x, height, z), c.get("surface", "grass_block"), "surface")
    elif kind == "import":
        for p, s in load(asset(c["asset"]))[0].items():
            put(p, s, "")
    elif kind == "box":
        fill((0, 0, 0), c["to"])
    elif kind == "blocks":
        for x, y, z, s in c["rows"]:
            put((x, y, z), s, "")
    elif kind in ("road", "bridge", "line"):
        radius = c.get("radius", 0)
        for a, b in itertools.pairwise(c["path"]):
            for x, y, z in line(a, b):
                for i, j in itertools.product(range(-radius, radius + 1), repeat=2):
                    put((x + i, y, z + j), m, "paving")
                if kind == "bridge":
                    if a[0] != b[0] and a[2] != b[2]:
                        raise ValueError("Use straight bridge segments")
                    for sign in [-1, 1]:
                        X = x + sign * (radius + 1) * (a[0] == b[0])
                        Z = z + sign * (radius + 1) * (a[2] == b[2])
                        put((X, y, Z), m, "rim")
                        put((X, y + 1, Z), "dark_oak_planks", "rail")
                        if (x + z) % 5 == 0:
                            fill(
                                (X, y - c.get("drop", 3), Z),
                                (X, y + 2, Z),
                                "dark_oak_log",
                                "support",
                            )
                            put((X, y + 3, Z), "lantern", "light")
    elif kind in ("tube", "cylinder", "cone"):
        height = c["height"]
        for y in range(height):
            r = (
                c["radius"]
                if kind != "cone"
                else round(c["radius"] * (height - y) / height)
            )
            disk(r, y, m, "", kind == "tube")
    elif kind == "arch":
        r = c["radius"]
        h = c["height"]
        for x in range(-r, r + 1):
            j = int(h - r + math.sqrt(r * r - x * x))
            fill((x, 0 if abs(x) == r else j, 0), (x, j + 1, 0), m)
    elif kind == "stairs":
        for z in range(c["height"]):
            fill((-1, 0, z), (1, z, z), m)
            fill((-1, z + 1, z), (1, z + 1, z), "stone_brick_stairs[facing=south]")
    elif kind == "tree":
        h = c["height"]
        fill((0, 0, 0), (0, h, 0), "dark_oak_log", "trunk")
        for j, r in enumerate([2, 3, 2, 1]):
            disk(r, h - 1 + j, "flowering_azalea_leaves[persistent=true]", "branches")
    elif kind == "house":
        r = c.get("radius", 5)
        n = c.get("depth", 4)
        h = c.get("height", 5)
        if min(r, n, h) < 4:
            raise ValueError("House too small")
        frame = "stripped_spruce_log"
        fill((-r, 0, -n), (r, 0, n), "spruce_planks", "floor")
        for side in (-1, 1):
            for i in range(-r, r + 1):
                for y in range(1, h + 1):
                    if side < 0 and abs(i) <= 1 and y < 4:
                        continue
                    v = (
                        frame
                        if abs(i) in (r, 2) or y in (1, h)
                        else "light_blue_stained_glass"
                        if abs(i) % 3 == 0 and y <= 3
                        else m
                    )
                    put((i, y, side * n), v, "facade")
            for i in range(1 - n, n):
                for y in range(1, h + 1):
                    put(
                        (r * side, y, i),
                        frame
                        if i % 4 == 0 or y == h
                        else "light_blue_stained_glass"
                        if y in (2, 3)
                        else m,
                        "walls",
                    )
            fill((side * r, 1, -n - 1), (side * r, h, -n - 1), frame, "buttress")
            put((side * 2, h, -n - 1), "dark_oak_planks", "beam")
            put((side * 2, h - 1, -n - 1), "lantern[hanging=true]", "lamp")
            fill(
                (side * (r - 1), 1, n - 2),
                (side * (r - 1), 3, n - 1),
                "bookshelf",
                "interior",
            )
            fill(
                (side * 3, 1, -n - 1),
                (side * (r - 1), 1, -n - 1),
                "flowering_azalea_leaves[persistent=true]",
                "garden",
            )
        for i in range(-r - 1, r + 2):
            top = h + 1 + (r + 1 - abs(i)) // 2
            for side in (-1, 1):
                if top > h + 1:
                    fill(
                        (i, h + 1, n * side),
                        (i, top - 1, n * side),
                        "birch_planks" if i else frame,
                        "gable",
                    )
                put((i, top, side * (n + 1)), "dark_oak_planks", "fascia")
            fill(
                (i, top, -n),
                (i, top, n),
                c.get("roof", "waxed_oxidized_cut_copper"),
                "roof",
            )
        fill((-1, 1, n - 2), (1, 1, n - 2), "dark_oak_planks", "table")
        put((0, 2, n - 2), "lantern", "lamp")
        put((r - 1, 1, 0), "crafting_table", "interior")
    else:
        raise ValueError("Unknown generator " + kind)


def compile_model(spec, asset, geometry=None):
    size = spec["size"]
    length(size)
    lo = spec["origin"]
    model = Model()
    if len(lo) != 3 or not all(type(k) is int for k in size + lo):
        raise ValueError("Integer xyz required")
    seen = set()
    for c in spec["parts"] + spec.get("manual", []):
        name = c["id"]
        if not re.fullmatch("[A-Za-z0-9_-]{1,100}", name):
            raise ValueError("Use a short component id")
        if name in seen:
            raise ValueError("Duplicate id " + name)
        seen.add(name)
        at = c.get("at", [0, 0, 0])
        n = c.get("rotation", 0)
        if n not in [0, 90, 180, 270]:
            raise ValueError("rotation")
        rng = random.Random(str(spec.get("seed", 0)) + name)

        def put(p, v, label):
            x, y, z = p
            x, z = rot(x, z, n // 90)
            xyz = tuple(a + j for a, j in zip(at, (x, y, z), strict=True))
            if not all(
                type(u) is int and a <= u < a + length_axis
                for a, length_axis, u in zip(lo, size, xyz)
            ):
                raise ValueError(f"{name} outside lot {xyz}")
            v = rng.choice(v) if isinstance(v, list) else v
            emit(
                xyz, state(turn(v, n // 90)), name + ("/" + label if label else "")
            )

        emit = model.put
        if geometry is None:
            component(c, put, asset)
        else:
            def generate(sink):
                nonlocal emit
                emit = sink
                component(c, put, asset)
            geometry.emit(model, c, generate)
    return model


def city(lots, roads, origin, size):
    parts = []
    areas = []
    zones = []
    for lot in lots:
        x, y, z = lot["at"]
        r = lot.get("radius", 5)
        n = lot.get("depth", 4)
        if lot.get("rotation", 0) in (90, 270):
            r, n = n, r
        rect = [x - r - 1, z - n - 1, x + r + 1, z + n + 1]
        for other in areas:
            if max(rect[0], other[0]) <= min(rect[2], other[2]) and max(
                rect[1], other[1]
            ) <= min(rect[3], other[3]):
                raise ValueError("Overlapping lots")
        areas.append(rect)
        parts.append({"kind": "house", **lot})
        zones.append(
            dict(id=lot["id"], bounds=rect, district=lot.get("district", "center"))
        )
    for road in roads:
        for a, b in itertools.pairwise(road["path"]):
            if abs(b[1] - a[1]) > max(abs(b[0] - a[0]), abs(b[2] - a[2])):
                raise ValueError("Road slope")
        parts.append({"kind": "road", **road})
    return dict(origin=origin, size=size, parts=parts, lots=zones)


def route(blocks, start, end):
    """Conservative headroom estimate, with carried clearance between slab steps."""
    from collections import deque

    start, end = tuple(start), tuple(end)

    def top(p):
        v = blocks.get(p, "")
        name = v.partition("[")[0].removeprefix("minecraft:")
        if not v or name.endswith("_fence") or name in (
            "water", "lava", "lantern", "soul_lantern", "ladder", "chain", "lightning_rod"
        ):
            return None
        return p[1] + (
            0.5 if "_slab" in v and "type=top" not in v and "double" not in v else 1
        )

    def clear(p, level):
        x, y, z = p
        return all(
            (x, i, z) not in blocks for i in range(y + 1, math.ceil(level + 1.8))
        )

    if any(top(p) is None or not clear(p, top(p)) for p in (start, end)):
        return []
    queue = deque([start])
    prev = {start: None}
    while queue:
        p = queue.popleft()
        if p == end:
            result = []
            while p is not None:
                result.append([p[0] + 0.5, top(p), p[2] + 0.5])
                p = prev[p]
            return result[::-1]
        x, y, z = p
        for dx, dz in [(1, 0), (-1, 0), (0, -1), (0, 1)]:
            for dy in [0, 1, -1]:
                q = x + dx, y + dy, z + dz
                if q in prev or top(q) is None or abs(top(q) - top(p)) > 1:
                    continue
                if all(clear(k, max(top(p), top(q))) for k in [p, q]):
                    prev[q] = p
                    queue.append(q)
    return []
