"""Reproducible assembly instructions and comparisons from read-back, not source recipes."""

import json
import zipfile
from collections import Counter

from . import codec
from .inspection import coverage
from .store import hash_file, pack


def compare(project, a, b):
    left, right = [codec.load(project.file(r))[0] for r in (a, b)]
    previous, current = project.owners(a), project.owners(b)
    diffs = []
    counts = Counter()
    for pos in sorted(left.keys() | right.keys()):
        x = left.get(pos, codec.AIR)
        y = right.get(pos, codec.AIR)
        if x != y:
            label = current.get(pos) or previous.get(pos)
            diffs.append([*pos, x, y, label])
            counts[label] += 1
    report = project.path(b) / f"diff-{a}.json"
    codec.atomic(report, pack(diffs).encode())
    return dict(
        changes=len(diffs),
        components=counts.most_common(50),
        sample=diffs[:8],
        file=str(report),
    )


def bundle(p, r):
    _, spec = p.revision(r)
    source = p.file(r)
    data, origin, size = codec.load(source)
    base = p.path(r) / "worldedit"
    base.mkdir(exist_ok=True)
    meta = dict(
        project=p.name,
        revision=r,
        minecraft="1.21.1",
        sponge=2,
        origin=origin,
        size=size,
        sha256=hash_file(source),
        approved=bool(p.approved(r)),
        coverage=coverage(p, r),
        parts=[],
        instruction="Paste assembled once OR place pieces at anchor + at with -a, no extra rotation.",
    )
    components = {x["id"]: x for x in spec["parts"] + spec.get("manual", [])}
    parts = {}
    for point, label in p.owners(r).items():
        key = label.split("/")[0]
        parts.setdefault(key, {})[point] = data[point]
    for idx, (name, blocks) in enumerate(sorted(parts.items())):
        part = components[name]
        at = part.get("at", [0, 0, 0])
        pos = {
            tuple(v - u for v, u in zip(pt, at)): value for pt, value in blocks.items()
        }
        low = list(map(min, zip(*pos)))
        extent = [u - v + 1 for u, v in zip(map(max, zip(*pos)), low)]
        file = base / f"part-{idx:04d}.schem"
        codec.dump(file, pos, low, extent)
        meta["parts"].append(
            dict(
                id=name,
                file=file.name,
                at=at,
                origin=low,
                size=extent,
                rotation_baked=part.get("rotation", 0),
                front=part.get("front", "north" if part["kind"] == "house" else None),
                blocks=len(blocks),
                sha256=hash_file(file),
            )
        )
    path = base / "package.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(source, "assembled.schem")
        for part in meta["parts"]:
            z.write(base / part["file"], part["file"])
        z.writestr("manifest.json", json.dumps(meta, indent=2, ensure_ascii=False))
        z.writestr("design.json", pack(spec))
        for part in spec["parts"]:
            if part["kind"] == "import":
                z.write(p.asset(part["asset"]), "assets/" + part["asset"] + ".schem")
    return dict(
        parts=len(parts),
        file=str(path),
        approved=meta["approved"],
        sha256=hash_file(path),
    )
