"""Disk-backed regional deliveries. No volume-sized allocation across the whole scene."""

import json, zipfile, zlib, os, hashlib, tempfile
from pathlib import Path
from . import codec, graph
from .store import pack, hash_file


def split(p, r, edge=64, vertical=96, checkpoint=lambda: None):
    """Stream one region at a time. Sidecars describe every exception to implicit KEEP."""
    if not 8 <= edge <= 64 or not 8 <= vertical <= 128:
        raise ValueError("Tile size")
    r, s = p.revision(r)
    out = p.path(r) / "regions" / f"{edge}-{vertical}"
    out.mkdir(parents=True, exist_ok=True)
    low = s["origin"]
    high = [x + w - 1 for x, w in zip(low, s["size"])]
    terrain = s.get("terrain", {})
    cuts = {tuple(x) for x in terrain.get("excavate", [])}
    if cuts:
        for i in range(3):
            low[i] = min(low[i], min(q[i] for q in cuts))
            high[i] = max(high[i], max(q[i] for q in cuts))
    data, _, _ = codec.load(p.file(r))
    owners = p.owners(r)
    cells = {}
    for pos in set(data) | cuts:
        x, y, z = pos
        cells.setdefault((x // edge, y // vertical, z // edge), []).append(pos)
    rows = []
    for idx, positions in sorted(cells.items()):
        checkpoint()
        start = [a * b for a, b in zip(idx, [edge, vertical, edge])]
        lo = [max(a, b) for a, b in zip(low, start)]
        size = [
            min(b + t, c + 1) - a
            for a, b, c, t in zip(lo, start, high, [edge, vertical, edge])
        ]
        selected = {q: data[q] for q in sorted(positions) if q in data}
        mask = dict(
            default="keep",
            filled="place",
            excavate=sorted(set(positions) & cuts),
            components=[[*q, owners[q]] for q in selected],
        )
        key = graph.digest([lo, size, list(selected.values()), mask])
        folder = p.dir / "region-cache" / key
        file = folder / "piece.schem"
        if not file.exists() or codec.load(file) != (selected, tuple(lo), tuple(size)):
            codec.dump(file, selected, lo, size)
        side = folder / "mask.json.z"
        codec.atomic(side, zlib.compress(pack(mask).encode()))
        rows.append(
            dict(
                index=idx,
                id=key,
                origin=lo,
                size=size,
                blocks=len(selected),
                excavate=len(mask["excavate"]),
                schematic=hash_file(file),
                mask=hash_file(side),
            )
        )
    manifest = dict(
        format=1,
        version=3955,
        project=p.name,
        revision=r,
        source=hash_file(p.file(r)),
        anchor=terrain.get("anchor"),
        tiles=rows,
        expected=terrain.get("expected", []),
        terrain=terrain.get("snapshot"),
    )
    codec.atomic(out / "manifest.json", pack(manifest).encode())
    path = out / "package.zip"
    with tempfile.NamedTemporaryFile(dir=out, delete=False) as temp:
        with zipfile.ZipFile(temp, "w") as z:
            z.write(out / "manifest.json", "manifest.json")
            for row in rows:
                for name in ["piece.schem", "mask.json.z"]:
                    z.write(
                        p.dir / "region-cache" / row["id"] / name,
                        row["id"] + "/" + name,
                    )
    os.replace(temp.name, path)
    return dict(
        package=str(path),
        regions=len(rows),
        blocks=len(data),
        cuts=len(cuts),
        sha256=hash_file(path),
    )


def assemble(path):
    """Independent audit for a bounded package, including negative coordinates."""
    with zipfile.ZipFile(path) as z:
        manifest = json.loads(z.read("manifest.json"))
        seen = set()
        for row in manifest["tiles"]:
            files = [
                z.read(row["id"] + "/" + f) for f in ["piece.schem", "mask.json.z"]
            ]
            if any(
                hashlib.sha256(data).hexdigest() != row[k]
                for data, k in zip(files, ["schematic", "mask"])
            ):
                raise ValueError("Bad tile")
            with tempfile.TemporaryDirectory() as folder:
                part = Path(folder) / "part.schem"
                part.write_bytes(files[0])
                blocks, lo, size = codec.load(part)
            mask = json.loads(zlib.decompress(files[1]))
            if list(lo) != row["origin"] or list(size) != row["size"]:
                raise ValueError("Coordinates")
            for pos, state in list(blocks.items()) + [
                (tuple(t), codec.AIR) for t in mask["excavate"]
            ]:
                if pos in seen:
                    raise ValueError("Double write")
                seen.add(pos)
                yield pos, state
