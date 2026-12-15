"""Optional laboratory audit with a second library, installed separately."""

import json
from mcschematic import MCSchematic
from bbb import store, codec, regions


def audit(f, version=3955):
    reader = MCSchematic(str(f))
    independent = {
        pos: reader.getBlockDataAt(pos)
        for pos in reader.getStructure().getBlockStates()
    }
    states = set(s.partition("[")[0] for s in independent.values()) | {codec.AIR}
    actual = codec.load(f, data_version=version, registry=states)[0]
    assert independent == actual, f
    print(
        f.relative_to(store.HOME), version, len(actual), store.hash_file(f), flush=True
    )
    return actual


if __name__ == "__main__":
    p = store.Project("CentroV1")
    for r in (4, 5):
        base = audit(p.file(r))
        assert base == dict(regions.assemble(p.path(r) / "regions/16-16/package.zip"))
        for f in (p.path(r) / "variants").glob("*/manifest.json"):
            audit(f.parent / "build.schem", json.loads(f.read_bytes())["data_version"])
    folder = store.Project("Valdoria512").path(1) / "districts"
    count = 0
    for tile in json.loads((folder / "manifest.json").read_bytes())["tiles"]:
        i, j = tile["tile"]
        count += len(audit(folder / f"{i}_{j}" / "build.schem"))
    print("City", count)
