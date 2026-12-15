"""Keep fine edits attached to their parent in local coordinates."""

from . import codec, design


def patch(p, rev, rows, key):
    data = codec.load(p.file(rev))[0]
    owners = p.owners(rev)
    _, s = p.revision(rev)
    if "terrain" in s:raise ValueError("Patch before adapting terrain")
    parts = {part["id"]: part for part in s["parts"]}
    grouped = {}
    for x, y, z, old, new in rows:
        point = (x, y, z)
        if data.get(point, codec.AIR) != codec.state(old):
            raise ValueError("Block conflict")
        owner = owners.get(point, "").partition("/")[0]
        source = parts.get(owner, {})
        at = source.get("at", [0, 0, 0])
        n = source.get("rotation", 0) // 90
        u, v = design.rot(x - at[0], z - at[2], -n)
        group = grouped.setdefault(
            owner, dict(kind="blocks", at=at, rotation=n * 90, rows=[], expected=[])
        )
        if source:
            group["attached_to"] = owner
        group["rows"].append([u, y - at[1], v, design.turn(codec.state(new), -n)])
        group["expected"].append(design.turn(codec.state(old), -n))
    if not grouped:
        raise ValueError("Empty patch")
    for i, part in enumerate(grouped.values()):
        part["id"] = f"patch-{key}-{i}"
        s.setdefault("manual", []).append(part)
    return p.save(rev, s, key)


def rebase(spec, asset, project=None, parent=None):
    parts = {p["id"]: p for p in spec["parts"]}
    overlays = spec.get("manual", [])
    if not any("attached_to" in x for x in overlays):
        return
    from .incremental import Geometry
    base = {**spec, "manual": []}
    geometry = Geometry(project, None, base, parent=parent) if project and parent else None
    model = design.compile_model(base, asset, geometry)
    for patch in overlays:
        if "attached_to" not in patch:
            continue
        owner = patch["attached_to"]
        if owner not in parts:
            raise ValueError("ORPHAN_PATCH " + patch["id"])
        source = parts[owner]
        patch["at"] = source.get("at", [0, 0, 0])
        patch["rotation"] = source.get("rotation", 0)
        n = patch["rotation"] // 90
        for (x, y, z, new), old in zip(patch["rows"], patch["expected"], strict=True):
            dx, dz = design.rot(x, z, n)
            point = tuple(a + b for a, b in zip(patch["at"], (dx, y, dz)))
            if model.owners.get(point, "").partition("/")[
                0
            ] != owner or model.blocks.get(point) != design.turn(old, n):
                raise ValueError("PATCH_CONFLICT " + patch["id"] + " " + str(point))
