"""Resolve variants from a real registry without modifying the original revision."""

import json
from collections import defaultdict

from . import codec, world
from .store import hash_file, pack, valid

ALIASES = {
    "minecraft:chain": "minecraft:iron_chain",
    "minecraft:iron_chain": "minecraft:chain",
}
WOODS = (
    "oak",
    "spruce",
    "dark_oak",
    "birch",
    "jungle",
    "acacia",
    "mangrove",
    "cherry",
    "bamboo",
    "pale_oak",
)
SHAPES = (
    "stairs",
    "slab",
    "planks",
    "fence",
    "door",
    "trapdoor",
    "fence_gate",
    "log",
    "wood",
    "button",
    "pressure_plate",
)


def catalog(w):
    if w.channel != "world" or w.cap.get("protocol") != 2:
        raise ValueError("Need a protocol v2 adapter")
    info = world.rpc(
        "world", "catalog", w.spool, server=w.id, dimension=w.cap.get("dimension")
    )
    raw = set(info["blocks"])
    allowed = (
        raw
        if w.cap.get("lab") or w.cap["mode"] == "studio"
        else raw.intersection(info["allowed"]) | {codec.AIR}
    )
    key = world.digest(
        pack(
            [w.cap["version"], w.cap["dataVersion"], sorted(raw), sorted(allowed)]
        ).encode()
    )
    return raw, allowed, key


# Approximate plank colours used only to rank functionally compatible candidates.
# Custom families can supply a measured RGB swatch under materials.tones.
TONES = {
    "oak": (162, 130, 79),
    "spruce": (115, 85, 49),
    "dark_oak": (67, 43, 20),
    "birch": (192, 175, 121),
    "jungle": (160, 115, 80),
    "acacia": (169, 91, 51),
    "mangrove": (119, 54, 48),
    "cherry": (226, 178, 172),
    "bamboo": (195, 176, 79),
    "pale_oak": (229, 220, 213),
}


def options(block, available, rules):
    base, _, props = block.partition("[")

    def augment(name):
        return name + ("[" + props if props else "")

    if base in available:
        yield block, "exact"
    if base in rules.get("required", []):
        return
    candidates = rules.get("alternatives", {}).get(base, [])
    if isinstance(candidates, str):
        candidates = [candidates]
    for candidate in candidates:
        if candidate != codec.AIR and candidate in available:
            yield augment(candidate), "project"
    if ALIASES.get(base) in available:
        yield augment(ALIASES[base]), "renamed"
    for shape in SHAPES:
        if not base.endswith("_" + shape):
            continue
        family = base.split(":")[1].removesuffix("_" + shape)
        preference = rules.get("woods", {}).get(family, [])
        tone = rules.get("tones", {}).get(family, TONES.get(family))
        if tone is None and not preference:
            break
        ordered = (
            sorted(
                WOODS,
                key=lambda wood: sum(
                    (a - b) ** 2 for a, b in zip(tone, TONES[wood], strict=True)
                ),
            )
            if tone is not None
            else []
        )
        for wood in dict.fromkeys([*preference, *ordered]):
            name = f"minecraft:{wood}_{shape}"
            if name in available and name != base:
                yield augment(name), "same-shape"
        break


def resolve(p, r, w, destination):
    r, s = p.revision(r)
    source, origin, size = codec.load(p.file(r))
    rules = s.get("materials", {})
    names = rules.get("overrides", {})
    raw, allowed, registry_id = catalog(w)
    owners = p.owners(r)
    requested = {}
    for pos, state in source.items():
        key = owners[pos]
        requested[pos] = names.get(key, names.get(key.partition("/")[0], {})).get(
            state, state
        )
    choices = {
        state: list(options(state, allowed, rules))
        for state in sorted(set(requested.values()))
    }
    candidates = sorted({a for row in choices.values() for a, _ in row})
    known = {}
    for group in world.chunks(candidates):
        result = world.rpc(
            "world",
            "states",
            w.spool,
            server=w.id,
            dimension=w.cap.get("dimension"),
            states=group,
        )["states"]
        known.update(zip(group, result, strict=True))
    selected = {
        v: next(((a, why) for a, why in opts if known[a]), None)
        for v, opts in choices.items()
    }
    grouped = defaultdict(list)
    target = {}
    for pos, block in requested.items():
        value = selected[block]
        if value:
            target[pos] = value[0]
        if not value or value[0] != block or block != source[pos]:
            new, reason = value or (None, "unavailable")
            grouped[
                owners[pos], block, new, "override" if reason == "exact" else reason
            ].append(list(pos))
    changes = [
        dict(component=k, source=v, target=a, reason=why, positions=locs)
        for (k, v, a, why), locs in grouped.items()
    ]
    pending = sorted(
        set(item["component"] for item in changes if item["target"] is None)
    )
    info = dict(
        revision=r,
        source=hash_file(p.file(r)),
        server=w.id,
        destination=valid(destination),
        dimension=w.cap.get("dimension"),
        version=w.cap["version"],
        data_version=w.cap["dataVersion"],
        catalog=registry_id,
        substitutions=len(changes),
        pending=pending,
        blocks=len(target),
    )
    key = world.digest(pack([info, changes]).encode())
    folder = p.path(r) / "variants" / key
    codec.atomic(folder / "changes.json", pack(changes).encode())
    if not pending:
        path = folder / "build.schem"
        codec.dump(
            path, target, origin, size, data_version=info["data_version"], registry=raw
        )
        info.update(sha256=hash_file(path), file=str(path))
    info["variant"] = key
    codec.atomic(folder / "manifest.json", pack(info).encode())
    with p.db:
        p.db.execute(
            "insert or replace into variants values(?,?,?,?)",
            (key, r, destination, pack(info)),
        )
    return info


def read(p, key, w=None, *, revision=None):
    row = p.row("select manifest,rev from variants where id=?", valid(key))
    if not row or (revision is not None and row["rev"] != revision):
        raise ValueError("Unknown variant for this revision")
    info = json.loads(row["manifest"])
    if info["pending"]:
        raise ValueError("MATERIAL_UNAVAILABLE " + str(info["pending"][:5]))
    path = p.path(row["rev"]) / "variants" / key / "build.schem"
    if (
        hash_file(path) != info["sha256"]
        or hash_file(p.file(row["rev"])) != info["source"]
    ):
        raise ValueError("Variant modified")
    if w is not None:
        if w.cap.get("scopedBatch") and info.get("dimension") != w.cap["dimension"]:
            raise ValueError("VARIANT_DIMENSION_CHANGED")
        registry, _, fingerprint = catalog(w)
        if fingerprint != info["catalog"] or w.id != info["server"]:
            raise ValueError("CATALOG_CHANGED")
    else:
        import gzip

        import nbtlib

        with gzip.open(path, "rb") as stream:
            registry = {
                i.partition("[")[0] for i in nbtlib.File.parse(stream)["Palette"]
            }
    return codec.load(path, data_version=info["data_version"], registry=registry)
