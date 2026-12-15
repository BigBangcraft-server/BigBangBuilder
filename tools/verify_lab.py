"""Replay the post-restart phase and import the schematics with a separate reader."""

import json
import sys
from importlib.metadata import version
from pathlib import Path

from mcschematic import MCSchematic

from bbb import operations, palette, store, studio
from bbb.codec import atomic


def verify(spool, platform):
    lab = studio.Lab(spool)
    suffix = {"paper": "26", "fabric": "21"}[platform]
    if lab.w.cap["version"] != {"26": "26.3", "21": "1.21.1"}[suffix]:
        raise ValueError("Unexpected server")
    for name, trial, anchor in [
        ("CentroP03", "centro", [0 if platform == "paper" else 30, 70, 0]),
        ("Prefeitura", "Prefeitura", [-42, 68, -26]),
        ("Bairro", "Bairro", [-48, 62, 62]),
    ]:
        p = store.Project(name)
        report = studio.run(
            p, 0, lab, anchor, lab.w.id, resume=trial + suffix, verify=True
        )
        assert report["passed"], report["sample"][:3]
        folder = Path(report["capture"]).parent
        file = (
            p.path(report["revision"]) / "variants" / report["variant"] / "build.schem"
        )
        imported = MCSchematic(str(file))
        states = imported.getStructure().getBlockStates()
        independent = {k: imported.getBlockDataAt(k) for k in states}
        expected = palette.read(p, report["variant"], lab.w)[0]
        assert expected == independent
        shifted = operations.shift(independent, [anchor[0], anchor[1] + 60, anchor[2]])
        journal = folder / "independent.json"
        plan = (
            json.loads(journal.read_text())
            if journal.exists()
            else lab.w.plan(shifted, {})
        )
        lab.w.execute(plan, journal)
        diffs = sum(
            not studio.world.equal(s, v)
            for s, v in zip(lab.w.snapshot(shifted), shifted.values(), strict=True)
        )
        assert not diffs
        result = dict(
            reader="mcschematic",
            version=version("mcschematic"),
            blocks=len(independent),
            differences=diffs,
        )
        atomic(folder / "independent-result.json", store.pack(result).encode())
        print(
            platform, name, report["passed"], len(report["routes"]), result, flush=True
        )


if __name__ == "__main__":
    verify(*sys.argv[1:])
