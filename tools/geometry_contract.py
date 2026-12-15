"""Reproduce the Centro tower change in a fresh temporary project."""

import tempfile, zipfile
import time
import json
from pathlib import Path
from bbb import codec, store, edits, design, procedural, regions


def contract():
    p = store.Project("IncrementalCentre")
    source = Path("examples/centro.py").read_text()

    def propose(parent, h):
        prop = procedural.register(p, source, dict(tower=h, courtyard=True), 42)
        return procedural.select(p, parent, "tower" + str(h), prop["id"])

    r = propose(0, 22)
    p.build(r)
    r = edits.patch(
        p, r, [[-10, 2, 2, "yellow_stained_glass", "blue_stained_glass"]], "window"
    )
    p.build(r)

    def keys(pkg):
        with zipfile.ZipFile(pkg["package"]) as z:
            return {t["id"] for t in json.loads(z.read("manifest.json"))["tiles"]}

    old = keys(regions.split(p, r, 16, 16))
    r = propose(r, 24)
    start = time.perf_counter()
    info = p.build(r)
    duration = time.perf_counter() - start
    spec = p.revision(r)[1]
    start = time.perf_counter()
    full = design.compile_model(spec, p.asset)
    expected = p.dir / "full.schem"
    codec.dump(expected, full.blocks, spec["origin"], spec["size"])
    elapsed = time.perf_counter() - start
    assert full.blocks[-10, 2, 2] == "minecraft:blue_stained_glass"
    assert full.owners == p.owners(r)
    assert store.hash_file(expected) == info["sha256"]
    assert info["geometry"]["reused"] > 0
    assert p.check(r)["passed"]
    package = regions.split(p, r, 16, 16)
    return dict(
        sha256=info["sha256"],
        blocks=info["blocks"],
        same_bytes=True,
        same_owners=True,
        window=full.blocks[-10, 2, 2],
        incremental_with_receipt_seconds=duration,
        full_model_and_encoding_seconds=elapsed,
        geometry=info["geometry"],
        reused_regions=len(old & keys(package)),
        regions=package["regions"],
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        store.HOME = Path(folder)
        print(json.dumps(contract()))
