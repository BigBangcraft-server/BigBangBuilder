"""Verify revision links before promoting a city or advertising the game tests."""

import json, shutil
from bbb import store
from tools.tower_lab import TRIAL, NEW, read, records


def verified():
    audit = read(TRIAL / "readback.json")
    package = NEW / "city-tower-paper.zip"
    assert store.hash_file(package) == audit["sha256"] and audit["blocks"] == 1090541
    assert audit["target"]["data_version"] == 5023 and audit["regions"] == 64
    hashes = {
        tuple(t["tile"]): t["hash"] for t in audit["readback"] if not t["differences"]
    }
    assert len(hashes) == 64
    trials = {}
    expected = list(records())
    for kind in ["fabric", "paper"]:
        root = TRIAL / kind
        proof = root / "evidence"
        guard = read(root / "guard-case/result.json")
        assert (
            guard["stale_preview_stopped"]
            and guard["changed_before_preview_applied"] == 0
        )
        assert (
            guard["independent_blocks"] == guard["reverted"] + 1
            and guard["preserved"] == 2
        )
        assert guard["observed"] == [
            "minecraft:blue_stained_glass",
            "minecraft:emerald_block",
        ]
        summary = trials[kind] = dict(regions={}, walks={}, guard=guard, changed={})
        for name, tile, anchor, delta in expected:
            digest = tile["hash"] if kind == "fabric" else hashes[tuple(tile["tile"])]
            for stage in ["apply", "verify"] if delta else ["verify"]:
                data = read(proof / (name + "." + stage))
                assert data["mode"] == stage and data["platform"] == kind
                assert data["version"] == ("1.21.1" if kind == "fabric" else "26.3")
                assert data["base"] == tile["hash"] and data["target"] == digest
                assert (
                    data["blocks"] == tile["blocks"]
                    and data["air"] == len(delta)
                    and not data["differences"]
                )
                summary["regions" if stage == "verify" else "changed"][name] = data
            if delta:
                for label, x, z in [
                    ("shelf", 13, 6),
                    ("nw", 6, 6),
                    ("ne", 20, 6),
                    ("sw", 6, 20),
                    ("se", 20, 20),
                ]:
                    key = name + "-" + label
                    step = read(proof / (key + ".json"))
                    assert step["passed"] and len(step["path"]) - 1 == step["reached"]
                    assert step["path"][-1] == [
                        anchor[0] + x + 0.5,
                        anchor[1] + 1,
                        anchor[2] + z + 0.5,
                    ]
                    assert all(
                        abs(a - b) < 0.69
                        for a, b in zip(step["end"], step["path"][-1], strict=True)
                    )
                    summary["walks"][key] = step
        assert len(summary["walks"]) == 10 and len(summary["changed"]) == 2
        assert sum(v["blocks"] for v in summary["regions"].values()) == 1090541
        assert sum(v["air"] for v in summary["regions"].values()) == 66
    return trials


def deliver(out):
    result = verified()
    (out / "torres.json").write_text(json.dumps(result, indent=2))
    shutil.copyfile(TRIAL / "readback.json", out / "leitura-torres-paper.json")
    shutil.copyfile(
        NEW / "city-tower-paper.zip", out / "Valdoria-ajustada-Paper-26.3.zip"
    )
    for kind in result:
        for f in (TRIAL / kind / "evidence").glob("*.png"):
            shutil.copyfile(f, out / (kind + "-" + f.name))
    return result


if __name__ == "__main__":
    for name, row in verified().items():
        print(name, len(row["regions"]), len(row["walks"]), row["guard"]["preserved"])
