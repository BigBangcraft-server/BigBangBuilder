"""Read-only, independent check of the two saved Valdoria laboratory worlds."""

import argparse
import base64
import gzip
import hashlib
import io
import json
import zipfile
import zlib
from collections import Counter, deque
from pathlib import Path

import nbtlib
import numpy as np

FLOORS = {
    "minecraft:" + name
    for name in [
        "blue_terracotta",
        "coarse_dirt",
        "cut_sandstone",
        "cyan_stained_glass",
        "light_blue_stained_glass",
        "moss_block",
        "ochre_froglight",
        "polished_andesite",
        "polished_diorite",
        "prismarine_bricks",
        "red_wool",
        "smooth_stone",
        "spruce_planks",
        "stone_bricks",
    ]
}
AIR = "minecraft:air"
GALLERY = Path("dist/BigBangBuilder-1.0.0-evidencias")
LAB = Path("local/v1/tower-proof")
PROFILES = {
    "fabric": ("Valdoria-ajustada.zip", 3955, "fabric/saves/BBB-Studio/region"),
    "paper": (
        "Valdoria-ajustada-Paper-26.3.zip",
        5023,
        "paper/server/world/dimensions/minecraft/overworld/region",
    ),
}


def require(test, why):
    if not test:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def state(block):
    if isinstance(block, str):
        name, _, attrs = block.partition("[")
        props = dict(kv.split("=", 1) for kv in attrs.rstrip("]").split(",") if kv)
    else:
        name = block.get("Name") or block.get("id") or block.get("")
        props = block.get("Properties", block.get("properties", {}))
    require(name and str(name).startswith("minecraft:"), f"unknown block {block}")
    return str(name), frozenset((str(k), str(v)) for k, v in props.items())


def unpack_section(section):
    palette = section["palette"]
    require(0 < len(palette) <= 4096, "empty section palette")
    if len(palette) == 1:
        require("data" not in section or len(section["data"]) == 0, "ambiguous section")
        return np.zeros((16, 16, 16), dtype=np.uint16)
    bits = max(4, (len(palette) - 1).bit_length())
    span = 64 // bits
    words = np.asarray(section["data"], dtype=np.int64).view(np.uint64)
    require(len(words) == (4096 + span - 1) // span, "bad section length")
    shifted = words[:, None] >> (np.arange(span, dtype=np.uint64) * bits)
    data = (shifted.flatten()[:4096] & ((1 << bits) - 1)).astype(np.uint16)
    require(data.max() < len(palette), "bad block reference")
    return data.reshape(16, 16, 16)


def read_chunk(file, x, z, version):
    slot = (x % 32) + 32 * (z % 32)
    file.seek(4 * slot)
    header = file.read(4)
    offset = int.from_bytes(header[:3], "big")
    require(len(header) == 4 and offset >= 2 and header[3] > 0, f"absent chunk {x},{z}")
    file.seek(offset * 4096)
    length = int.from_bytes(file.read(4), "big")
    require(
        1 < length <= 4096 * header[3] - 4 and file.read(1) == bytes([2]),
        "unsupported chunk",
    )
    stream = zlib.decompressobj()
    raw = stream.decompress(file.read(length - 1), 32 * 1024 * 1024)
    require(stream.eof and not stream.unused_data, "truncated or oversized chunk")
    chunk = nbtlib.File.parse(io.BytesIO(raw))
    require(
        (chunk["xPos"], chunk["zPos"], chunk["DataVersion"], chunk["Status"])
        == (x, z, version, "minecraft:full"),
        f"unexpected chunk {x},{z}",
    )
    return chunk


def actual_tile(file, i, j, version):
    # Keep one 64x48x64 tile in YZX order. Only four sections intersect the build.
    actual = np.full((48, 64, 64), -1, dtype=np.int32)
    lookup = {}
    for dz in range(4):
        for dx in range(4):
            chunk = read_chunk(file, 4 * i + dx - 16, 4 * j + dz - 16, version)
            sections = set()
            for sec in chunk["sections"]:
                y = int(sec["Y"])
                if not -4 <= y <= -1:
                    continue
                require(y not in sections, "duplicate vertical section")
                sections.add(y)
                states = sec["block_states"]
                ids = np.array(
                    [
                        lookup.setdefault(state(v), len(lookup))
                        for v in states["palette"]
                    ]
                )
                first = y * 16 + 62
                lo, hi = max(0, first), min(48, first + 16)
                actual[lo:hi, 16 * dz : 16 * dz + 16, 16 * dx : 16 * dx + 16] = ids[
                    unpack_section(states)[lo - first : hi - first]
                ]
    require(actual.min() >= 0, "unobserved vertical section")
    return actual, list(lookup)


def schematic(data, version):
    root = nbtlib.File.parse(io.BytesIO(gzip.decompress(data)))
    require(
        [int(root[k]) for k in ("Version", "DataVersion", "Width", "Height", "Length")]
        == [2, version, 64, 48, 64],
        "unexpected schematic",
    )
    require(
        [root["Metadata"]["WEOffset" + a] for a in "XYZ"] == [0, -4, 0], "wrong origin"
    )
    entries = sorted(root["Palette"].items(), key=lambda kv: kv[1])
    require(
        0 < len(entries) <= 128
        and [v for k, v in entries] == list(range(len(entries))),
        "Valdoria requires consecutive one-byte palette indices",
    )
    blocks = np.asarray(root["BlockData"], dtype=np.uint8).reshape(48, 64, 64)
    require(blocks.max() < len(entries), "unknown palette index")
    states = [state(k) for k, v in entries]
    require(states[0] == (AIR, frozenset()), "air palette")
    return blocks, states


def compare(actual, levels, design, expected):
    # Minecraft persists extra default properties. Check every explicitly requested one.
    match = np.array([[a == b and p <= q for b, q in levels] for a, p in expected])
    wrong = (design != 0) & ~match[design, actual]
    air = np.array([a == AIR for a, _ in levels])[actual]
    extra = (design == 0) & ~air
    floor = np.array([a in FLOORS for a, _ in levels])[actual[4]]
    free = floor & air[5] & air[6]
    return free, wrong, extra


def span(a, b):
    x, y, z = a
    u, v, w = b
    require(y == v == 0 and ((x == u) != (z == w)), "unexpected street geometry")
    require(all(0 <= q < 64 for q in (x, z, u, w)), "street outside tile")
    for t in range(abs(u - x) + abs(w - z) + 1):
        yield x + t * ((u > x) - (u < x)), z + t * ((w > z) - (w < z))


def flood(free, start):
    x, z = start
    require(free[z, x], f"blocked start {start}")
    dist = np.full(free.shape, -1, dtype=np.int32)
    dist[z, x] = 0
    queue = deque([start])
    h, w = free.shape
    while queue:
        x, z = queue.popleft()
        for a, b in [(x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)]:
            if 0 <= a < w and 0 <= b < h and free[b, a] and dist[b, a] < 0:
                dist[b, a] = dist[z, x] + 1
                queue.append((a, b))
    return dist


def local_routes(plan, free):
    routes = plan["routes"]
    require(
        routes["across"] == [[0, 0, 32], [63, 0, 32]]
        and routes["along"] == [[32, 0, 0], [32, 0, 63]],
        "street missing",
    )
    points = {}
    for key, (a, b) in routes.items():
        for x, z in span(a, b):
            require(free[z, x], f"blocked {key} at {x},{z}")
        if key not in ("across", "along"):
            require(a[2] == 32, "portal disconnected from main street")
            points[key] = [b[0], b[2]]
    rooms = []
    for room in plan["rooms"]:
        x, y, z, u, v, w = room["bounds"]
        require(
            0 <= x <= u < 64 and 0 <= z <= w < 64 and y == 1 and v >= 2, "bad floor"
        )
        ends = [k for k, (a, b) in points.items() if x <= a <= u and z <= b <= w]
        require(len(ends) == 1, "missing or ambiguous room route")
        k = ends[0]
        a, b = points[k]
        area = free[z : w + 1, x : u + 1]
        dist = flood(area, (a - x, b - z))
        count = int(area.sum())
        require((dist >= 0).sum() == count, f"disconnected floor {room['id']}")
        rooms.append(
            {"room": room["id"], "route": k, "free": count, "furthest": int(dist.max())}
        )
    return points, rooms


def streets(free):
    seams = []
    for i in range(8):
        for j in range(1, 8):
            k = 64 * i + 30
            b = 64 * j
            for direction, view in [("x", free), ("z", free.T)]:
                require(
                    view[k : k + 4, b - 1 : b + 1].all(), f"seam {i},{j},{direction}"
                )
                seams.append([direction, i, j])
    for i in range(8):
        for view in [free, free.T]:
            require(view[64 * i + 30 : 64 * i + 34, :].all(), f"blocked artery {i}")
    return len(seams)


def audit(gallery, lab, key, arcades=False):
    file, version, folder = PROFILES[key]
    if arcades:
        file = f"rotas-{key}.zip"
    source = gallery / file
    initial_hash = sha(source.read_bytes())
    saved = lab / folder
    receipts = json.loads((gallery / "torres.json").read_bytes())[key]["regions"]
    if arcades:
        updated = json.loads((gallery / "rotas-trajetos.json").read_bytes())[key]
        require(set(updated) == {"3_3", "4_3"}, "wrong sectors")
        receipts.update(updated)
    tiles = []
    files = {}
    counts = Counter()
    walk = np.zeros((512, 512), dtype=bool)
    with zipfile.ZipFile(source) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        require(
            manifest["base"] == version and len(manifest["tiles"]) == 64,
            "wrong revision",
        )
        for index, t in enumerate(manifest["tiles"]):
            i, j = index % 8, index // 8
            name = f"{i}_{j}"
            require(
                t["tile"] == [i, j] and t["translation"] == [64 * i, 0, 64 * j],
                "bad offset",
            )
            content = archive.read(name + "/build.schem")
            require(
                sha(content) == t["hash"] == receipts[name]["target"], "wrong build"
            )
            plan = json.loads(archive.read(name + "/design.json"))
            f = saved / f"r.{i // 4 - 1}.{j // 4 - 1}.mca"
            if f.name not in files:
                files[f.name] = sha(f.read_bytes())
            with f.open("rb") as region:
                actual, states = actual_tile(region, i, j, version)
            design, expected = schematic(content, version)
            free, wrong, extra = compare(actual, states, design, expected)
            if wrong.any():
                y, z, x = map(int, np.argwhere(wrong)[0])
                raise ValueError(
                    f"{name} {x},{y - 4},{z}: {states[actual[y, z, x]]} vs {expected[design[y, z, x]]}"
                )
            require(np.count_nonzero(design) == t["blocks"], "wrong density")
            counts["placed"] += int(np.count_nonzero(design))
            counts["unwritten"] += int((design == 0).sum())
            counts["additional"] += int(extra.sum())
            counts["additional_above_floor"] += int(extra[5:].sum())
            points, rooms = local_routes(plan, free)
            counts["rooms"] += len(rooms)
            counts["rooms_free"] += sum(r["free"] for r in rooms)
            counts["routes"] += len(plan["routes"])
            counts["chunks"] += 16
            tiles.append(
                {
                    "tile": name,
                    "district": t["district"],
                    "schematic": t["hash"],
                    "points": points,
                    "rooms": rooms,
                }
            )
            walk[j * 64 : j * 64 + 64, i * 64 : i * 64 + 64] = free
    for name, before in files.items():
        require(
            sha((saved / name).read_bytes()) == before, "world changed while reading"
        )
    require(sha(source.read_bytes()) == initial_hash, "archive changed while reading")
    counts["seams"] = streets(walk)
    dist = flood(walk, (224, 224))
    for t in tiles:
        i, j = map(int, t["tile"].split("_"))
        for x, z in t["points"].values():
            require(dist[64 * j + z, 64 * i + x] >= 0, "unreachable interior")
            counts["endpoints"] += 1
    counts["walkable"] = int(walk.sum())
    counts["connected"] = int((dist >= 0).sum())
    counts["arteries"] = 16
    counts["checked"] = counts["placed"] + counts["unwritten"]
    require(
        counts["rooms"] == manifest["rooms"]
        and counts["routes"] == manifest["routes"]
        and counts["seams"] == manifest["edges"]
        and counts["placed"] == manifest["blocks"],
        "manifest counts",
    )
    if arcades:
        require(counts["connected"] == counts["walkable"], "isolated floor")
        for name, row in updated.items():
            require(row["differences"] == 0 and len(row["walks"]) == 4, "missing walk")
            i, j = map(int, name.split("_"))
            goals = set()
            for path in row["walks"]:
                result = path["result"]
                points = path["points"]
                require(
                    result["passed"]
                    and result["reached"] == len(points) - 1
                    and result["trail"],
                    "walk failed",
                )
                previous = None
                for x, y, z in points:
                    a, b = int(x + 256), int(z + 256)
                    require(
                        y == -57 and a // 64 == i and b // 64 == j and walk[b, a],
                        "waypoint off walkable floor",
                    )
                    if previous:
                        require(
                            abs(previous[0] - a) + abs(previous[1] - b) == 1,
                            "invalid step",
                        )
                    else:
                        require((a % 64, b % 64) == (13, 13), "unexpected start")
                    previous = (a, b)
                require(
                    all(
                        abs(u - v) < 0.69
                        for u, v in zip(result["end"], points[-1], strict=True)
                    ),
                    "wrong arrival",
                )
                goals.add((a % 64, b % 64))
            require(goals == {(4, 4), (4, 22), (22, 4), (22, 22)}, "unvisited corner")
        counts["in_game_walks"] = 8
    return {
        "profile": key,
        "source": file,
        "sha256": sha(source.read_bytes()),
        "version": version,
        "worlds": files,
        "counts": counts,
        "tiles": tiles,
        "floor": base64.b64encode(
            np.packbits(walk, bitorder="little").tobytes()
        ).decode(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gallery", type=Path, default=GALLERY)
    parser.add_argument("--lab", type=Path, default=LAB)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--arcades", action="store_true")
    args = parser.parse_args()
    result = {}
    for profile in PROFILES:
        result[profile] = audit(args.gallery, args.lab, profile, args.arcades)
        print(profile, result[profile]["counts"], flush=True)
    require(result["fabric"]["floor"] == result["paper"]["floor"], "floor mismatch")
    require(
        result["fabric"]["counts"] == result["paper"]["counts"], "coverage mismatch"
    )
    args.output.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True))
