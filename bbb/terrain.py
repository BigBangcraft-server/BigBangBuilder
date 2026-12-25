"""Read-only terrain snapshots. Earthworks require explicit project and server limits."""

import json, statistics, itertools, zlib
from . import codec, graph
from .store import valid, pack
from .procedural import xyz

SOIL = {
    "grass_block",
    "stone",
    "dirt",
    "coarse_dirt",
    "andesite",
    "deepslate",
    "granite",
    "gravel",
    "podzol",
    "rooted_dirt",
    "clay",
    "mud",
    "sand",
    "diorite",
    "moss_block",
    "bedrock",
}


def kind(s):
    n = s.partition("[")[0].removeprefix("minecraft:")
    if n in ("air", "cave_air", "void_air"):
        return "air"
    if n in ("water", "lava") or "waterlogged=true" in s:
        return "water"
    if n.endswith(("_leaves", "_log", "_sapling")) or n in (
        "vine",
        "tall_grass",
        "short_grass",
        "fern",
    ):
        return "plant"
    return "soil" if n in SOIL else "protected"


def analyze(columns):
    area = {}
    for x, z, y0, states in columns:
        types = [kind(s) for s in states]
        soil = [i for i, k in enumerate(types) if k == "soil"]
        y = soil[-1] if soil else None
        caps = [k for k in ("water", "plant", "protected") if k in types]
        depth = 0
        if y is not None:
            while depth <= y and types[y - depth] == "soil":
                depth += 1
        area[x, z] = dict(
            x=x,
            z=z,
            ground=None if y is None else y0 + y,
            flags=caps,
            support=depth,
            cavity=y is not None and y - depth >= 0 and types[y - depth] == "air",
        )
    for (x, z), c in area.items():
        others = [
            area.get(t, {}).get("ground")
            for t in ((x - 1, z), (x + 1, z), (x, z - 1), (x, z + 1))
        ]
        c["slope"] = max(
            (
                abs(c["ground"] - y)
                for y in others
                if y is not None and c["ground"] is not None
            ),
            default=None,
        )
    return area


def capture(p, w, low, high):
    a, b, c = xyz(low)
    u, v, f = xyz(high)
    if (
        not (a <= u and b <= v and c <= f)
        or v - b >= 512
        or (u - a + 1) * (f - c + 1) * (v - b + 1) > 2**20
    ):
        raise ValueError("Select smaller capture tiles")
    columns = []
    iterator = itertools.product(range(a, u + 1), range(c, f + 1))
    while part := list(itertools.islice(iterator, min(256, 8192 // (v - b + 1)))):
        positions = [(x, y, z) for x, z in part for y in range(b, v + 1)]
        values = w.snapshot(positions)
        if len(values) != len(positions) or w.snapshot(positions) != values:
            raise ValueError("UNSTABLE_CAPTURE")
        for i, (x, z) in enumerate(part):
            columns.append([x, z, b, values[i * (v - b + 1) : (i + 1) * (v - b + 1)]])
    data = dict(
        server=w.id, dimension=w.cap["dimension"], low=low, high=high, columns=columns
    )
    key = graph.digest(data)
    codec.atomic(p.dir / "terrain" / key, zlib.compress(pack(data).encode()))
    return dict(snapshot=key, columns=len(columns), bounds=[low, high], server=w.id, dimension=w.cap["dimension"])


def load(p, key):
    data = json.loads(zlib.decompress((p.dir / "terrain" / valid(key)).read_bytes()))
    if graph.digest(data) != key:
        raise ValueError("Damaged capture")
    return data


def sites(data, footprint, positions, limits):
    sx, sz = footprint
    if not (1 <= sx <= 512 and 1 <= sz <= 512 and len(positions) * sx * sz <= 2**20):
        raise ValueError("Site search budget")
    area = analyze(data["columns"])
    candidates = []
    for x, z, deg in positions:
        if deg not in (0, 90, 180, 270):
            raise ValueError("rotation")
        w, d = (sx, sz) if deg % 180 == 0 else (sz, sx)
        cells = [area.get((i, j)) for i in range(x, x + w) for j in range(z, z + d)]
        causes = set()
        for cell in cells:
            if not cell or cell["ground"] is None:
                causes.add("unknown")
                continue
            causes.update(
                flag
                for flag in cell["flags"]
                if flag != "plant" or not limits.get("vegetation")
            )
            if cell["support"] < limits.get("support", 1):
                causes.add("support")
            if any(
                a <= cell["x"] <= u and b <= cell["z"] <= v
                for a, b, u, v in limits.get("protect", [])
            ):
                causes.add("protected")
        item = dict(at=[x, z], rotation=deg)
        if not causes:
            level = limits.get(
                "level", statistics.median_low([c["ground"] for c in cells])
            )
            delta = [level - c["ground"] for c in cells]
            cut = -sum(min(v, 0) for v in delta)
            fill = sum(max(v, 0) for v in delta)
            if (
                min(delta) < -limits.get("cut", 0)
                or max(delta) > limits.get("fill", 0)
                or cut + fill > limits.get("budget", 100000)
            ):
                causes.add("earthworks")
            item.update(
                level=level,
                cut=cut,
                fill=fill,
                cost=cut + fill + sum("plant" in c["flags"] for c in cells),
            )
        candidates.append(dict(**item, blocked=sorted(causes)))
    return sorted(candidates, key=lambda c: (bool(c["blocked"]), c.get("cost", 0)))


def adapt(p, parent, key, snapshot, anchor, limits):
    """Support each foundation down to natural soil. Clear only requested footprint."""
    data = load(p, snapshot)
    if (
        any(limits.get(k, 0) < 0 for k in ("cut", "fill", "budget"))
        or limits.get("support", 1) < 1
    ):
        raise ValueError("Invalid site limits")
    _, spec = p.revision(parent)
    if "terrain" in spec:
        raise ValueError("Start from the unadapted revision")
    ax, ay, az = xyz(anchor)
    cells = {
        (x - ax, z - az): (low - ay, states) for x, z, low, states in data["columns"]
    }
    blocks = codec.load(p.file(parent))[0]
    if any(
        (x, z) not in cells
        or not cells[x, z][0] <= y < cells[x, z][0] + len(cells[x, z][1])
        for x, y, z in blocks
    ):
        raise ValueError("Outside capture")
    bottom = {}
    for x, y, z in blocks:
        bottom[x, z] = min(y, bottom.get((x, z), y))
    fills = []
    expected = []
    digs = []
    supports = []
    for (x, z), base in bottom.items():
        if (x, z) not in cells:
            raise ValueError("Outside capture")
        if any(
            a <= x + ax <= u and b <= z + az <= v
            for a, b, u, v in limits.get("protect", [])
        ):
            raise ValueError("Protected footprint")
        low, col = cells[x, z]
        # Decorative canopies and eaves must not create support columns.
        # They can only overhang clear captured space, without clearance cuts.
        block = blocks[x, base, z].partition("[")[0]
        if block.endswith("_leaves") or base > limits.get("foundation_max_y", base):
            if any(kind(state) != "air" for state in col[base - low :]):
                raise ValueError("Obstructed overhang")
            continue
        if "bedrock" in {
            s.partition("[")[0].split(":")[-1] for s in col[max(0, base - low) :]
        }:
            raise ValueError("Bedrock")
        if low + len(col) <= base or low > base - 1:
            raise ValueError("Unknown foundation")
        support = None
        removed = 0
        for i in reversed(range(len(col))):
            y = i + low
            cat = kind(col[i])
            if (
                cat == "water"
                or cat == "protected"
                or (cat == "plant" and not limits.get("vegetation"))
            ):
                raise ValueError("Protected column")
            if y < base and cat == "soil":
                support = y
                if i + 1 < limits.get("support", 1) or any(
                    kind(s) != "soil"
                    for s in col[i + 1 - limits.get("support", 1) : i + 1]
                ):
                    raise ValueError("Unstable support")
                supports.extend(
                    [x, y - k, z, col[i - k]] for k in range(limits.get("support", 1))
                )
                break
            if cat != "air":
                removed += cat == "soil"
                expected.append([x, y, z, col[i]])
                if (x, y, z) not in blocks and y >= base:
                    digs.append([x, y, z])
            if y < base:
                fills.append([x, y, z, "stone_bricks"])
        if (
            support is None
            or base - support - 1 > limits.get("fill", 0)
            or removed > limits.get("cut", 0)
        ):
            raise ValueError("Earthworks limit")
    if len(fills) + len(expected) > limits.get("budget", 100000):
        raise ValueError("Earthworks budget")
    if not supports:
        raise ValueError("No supported footprint")
    old = spec["origin"][1]
    new = min([old] + [v[1] for v in fills])
    spec["origin"][1] = new
    spec["size"][1] += old - new
    if fills:
        spec["parts"].insert(0, dict(id="site_foundation", kind="blocks", rows=fills))
    spec["terrain"] = dict(
        snapshot=snapshot,
        anchor=anchor,
        expected=expected,
        supports=supports,
        excavate=digs,
        limits=limits,
    )
    return p.save(parent, spec, key)


def intervention(p, r, w, anchor, desired, prior):
    terrain = p.revision(r)[1].get("terrain")
    if not terrain:
        return
    cap = load(p, terrain["snapshot"])
    if (
        cap["server"] != w.id
        or cap["dimension"] != w.cap["dimension"]
        or list(anchor) != terrain["anchor"]
    ):
        raise ValueError("SITE_MISMATCH")

    def shift(pt):
        return tuple(a + b for a, b in zip(anchor, pt, strict=True))

    captured = {
        (x, y + i, z): state
        for x, z, y, col in cap["columns"]
        for i, state in enumerate(col)
    }
    if any(pos not in captured for pos in desired):
        raise ValueError("Structure exceeds authorized capture")
    supports = {shift((x, y, z)): s for x, y, z, s in terrain.get("supports", [])}
    if not supports or any(
        captured.get(pt) != s or pt in desired for pt, s in supports.items()
    ):
        raise ValueError("Unverified support")
    # Empty footprints may have been filled or undermined between planning and deployment.
    for start in range(0, len(supports), 8192):
        batch = list(itertools.islice(supports, start, start + 8192))
        if w.snapshot(batch) != [supports[pt] for pt in batch]:
            raise ValueError("SUPPORT_CHANGED")
    for x, y, z, s in terrain["expected"]:
        at = shift((x, y, z))
        if captured.get(at) != s or kind(s) not in ("soil", "plant"):
            raise ValueError("Unverified excavation")
        prior.setdefault(at, s)
    for pt in terrain["excavate"]:
        pos = shift(pt)
        if pos not in prior or pos in desired:
            raise ValueError("Invalid cut mask")
        desired[pos] = codec.AIR
