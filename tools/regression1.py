"""Verify only disposable offline copies of the 0.2 acceptance projects."""

import json
from pathlib import Path
from bbb import graph, store
from mcschematic import MCSchematic

if __name__ == "__main__":
    matrix = json.loads(
        Path("dist/BigBangBuilder-0.2.0-evidencias/matrix.json").read_bytes()
    )
    for row in matrix:
        name = row["project"]
        copy = "Migrated" + name
        if not (store.HOME / copy).exists():
            graph.migrate_copy(store.HOME.parent / "baseline" / name, store.HOME / copy)
        p = store.Project(copy)
        r, s = p.revision()
        assert r == row["revision"]
        old = p.file(r).read_bytes()
        assert p.check(r)["passed"]
        assert old == Path(p.build(r)["file"]).read_bytes()
        variant = next(
            f
            for f in p.path(r).glob("variants/*/build.schem")
            if store.hash_file(f) == row["sha256"]
        )
        data = MCSchematic(str(variant))
        assert len(data.getStructure().getBlockStates()) == row["blocks"]
        print(name, row["platform"], row["blocks"], len(s["routes"]), row["sha256"])
