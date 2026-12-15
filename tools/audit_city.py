"""Validate a resolved city ZIP with a second, optional schematic reader."""

from pathlib import Path
import argparse, json, zipfile, tempfile, hashlib
from bbb import store, city, palette


def run(p, r, destination):
    from mcschematic import MCSchematic

    result = city.export_variant(p, r, destination)
    rows = []
    with (
        zipfile.ZipFile(result["package"]) as z,
        tempfile.TemporaryDirectory() as scratch,
    ):
        path = Path(scratch) / "build.schem"
        assert z.testzip() is None
        manifest = json.loads(z.read("manifest.json"))
        for item in reversed(manifest["tiles"]):
            i, j = item["tile"]
            content = z.read(f"{i}_{j}/build.schem")
            assert hashlib.sha256(content).hexdigest() == item["hash"]
            path.write_bytes(content)
            data = MCSchematic(str(path))
            actual = {
                k: data.getBlockDataAt(k) for k in data.getStructure().getBlockStates()
            }
            child = store.Project(item["project"])
            try:
                expected, _, _ = palette.read(
                    child, item["variant"], revision=item["revision"]
                )
            finally:
                child.db.close()
            if actual != expected:
                raise ValueError(f"Mismatched states on {i}_{j}")
            rows.append(
                dict(
                    tile=item["tile"],
                    hash=item["hash"],
                    blocks=len(actual),
                    differences=0,
                    substitutions=item["substitutions"],
                )
            )
    assert (
        len(rows) == result["regions"]
        and sum(t["blocks"] for t in rows) == result["blocks"]
    )
    result.pop("package")
    return dict(**result, readback=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("rev", type=int)
    parser.add_argument("destination")
    args = parser.parse_args()
    print(json.dumps(run(store.Project(args.project), args.rev, args.destination)))
