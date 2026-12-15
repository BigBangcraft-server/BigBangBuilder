"""Private hierarchical atlas of a compiled city. Never writes to the shared projects."""

from pathlib import Path
import json, sys
from concurrent.futures import ProcessPoolExecutor
from bbb import city, codec, render, store


def draw(args):
    source, target, tile = args
    i, j = tile["tile"]
    name = f"{i}_{j}"
    directory = source / name
    schem = directory / "build.schem"
    if store.hash_file(schem) != tile["hash"]:
        raise ValueError(name)
    design_data = json.loads((directory / "design.json").read_bytes())
    blocks = codec.load(schem)[0]
    city.validate(design_data, blocks)
    rooms = []
    for room in design_data["rooms"]:
        x0, y0, z0, x1, y1, z1 = room["bounds"]
        ends = [
            tuple(end)
            for _, end in design_data["routes"].values()
            if x0 <= end[0] <= x1 and z0 <= end[2] <= z1 and end[1] == y0 - 1
        ]
        valid = {
            (x, y0 - 1, z)
            for x in range(x0, x1 + 1)
            for z in range(z0, z1 + 1)
            if (x, y0 - 1, z) in blocks
            and all((x, y0 + h, z) not in blocks for h in [0, 1])
        }
        seen = set()
        pending = list(ends)
        while pending:
            q = pending.pop()
            if q in seen or q not in valid:
                continue
            seen.add(q)
            x, y, z = q
            pending.extend([(x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1)])
        rooms.append(
            dict(
                id=room["id"],
                part=room["part"],
                bounds=room["bounds"],
                entrances=len(ends),
                floor_clear=len(valid),
                reachable=len(seen),
                anchor=[i * 64 + (x0 + x1) // 2, y0, j * 64 + (z0 + z1) // 2],
            )
        )
    record = dict(
        tile=[i, j],
        district=tile["district"],
        hash=tile["hash"],
        blocks=tile["blocks"],
        routes=tile["routes"],
        rooms=rooms,
        views={},
    )
    for label, opts in [
        ("exterior", dict(az=26, el=34)),
        ("cut", dict(az=180, el=78, clip=[0, 0, 0, 63, 2, 63])),
    ]:
        path = target / f"{name}-{label}.png"
        meta = path.with_suffix(".json")
        if (
            not path.exists()
            or not meta.exists()
            or json.loads(meta.read_bytes()).get("source") != tile["hash"]
        ):
            render.view(schem, path, res=512, samples=3, level=2, **opts)
            data = json.loads(meta.read_bytes())
            data["source"] = tile["hash"]
            codec.atomic(meta, store.pack(data).encode())
        data = json.loads(meta.read_bytes())
        record["views"][label] = dict(
            file=path.name,
            sha256=store.hash_file(path),
            approximate=data["approximate"],
            missing=data["missing"],
        )
    codec.atomic(target / (name + ".receipt"), store.pack(record).encode())
    return name


def run(source, target):
    manifest = json.loads((source / "manifest.json").read_bytes())
    target.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(2) as pool:
        for name in pool.map(
            draw, [(source, target, tile) for tile in manifest["tiles"]]
        ):
            print(name, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
