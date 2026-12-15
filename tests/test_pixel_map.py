"""Exercise the actual renderer, receipt binding and the public MCP handler."""

import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from bbb import store
from bbb.inspection import source_pixel
from bbb.server import inspect_pixel


@pytest.fixture
def scene(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "HOME", tmp_path)

    def build(*states):
        p = store.Project("Pick")
        parts = [
            {"id": "piece" + str(i), "kind": "blocks", "rows": [[0, 0, i, mat]]}
            for i, mat in enumerate(states)
        ]
        r = p.save(
            0,
            {
                "origin": [0, 0, 0],
                "size": [1, 1, len(parts)],
                "parts": parts,
                "lots": [{"district": "port", "id": "piece0"}],
                "rooms": [
                    {"id": "hall", "part": "piece0", "bounds": [0, 0, 0, 0, 0, 0]}
                ],
            },
            "base",
        )
        p.build(r)
        return p

    return build


@pytest.mark.parametrize(
    ("az", "el", "face"),
    [
        (0, 0, "north"),
        (180, 0, "south"),
        (-90, 0, "west"),
        (90, 0, "east"),
        (0, 90, "up"),
        (0, -90, "down"),
    ],
)
def test_all_faces(scene, az, el, face):
    p = scene("stone")
    receipt = p.view(1, res=65, level=1, samples=1, az=az, el=el)
    key = receipt["id"]
    point = inspect_pixel(p.name, 1, key, 2, 2, crop=[28, 28, 9, 9], display=[5, 5])
    assert point["source_pixel"] == [32, 32] and point["face"] == face
    assert point["state"] == "minecraft:stone" and point["occludes"]
    assert point["rooms"] == ["hall"]
    assert point["lineage"] == [
        "part/piece0",
        "lot/piece0",
        "district/port",
        "whole",
        "project",
    ]
    assert "behind" not in point
    assert inspect_pixel(p.name, 1, key, 0, 0)["background"]
    assert (
        json.loads(Path(receipt["view"]).with_suffix(".json").read_text())["revision"]
        == 1
    )


@pytest.mark.parametrize("layers", [1, 2, 5])
def test_glass_depth(scene, layers):
    p = scene(*(["light_blue_stained_glass"] * layers + ["granite"]))
    view = p.view(1, res=65, samples=1, eye=[0.5, 0.5, -4], az=0, el=0)
    hit = inspect_pixel(p.name, 1, view["id"], 32, 32)
    assert hit["alpha"] < 250 and not hit["occludes"]
    assert hit["transparent_layers"] == min(layers, 4)
    assert hit["face"] == "north" and hit["xyz"] == [0, 0, 0]
    behind = hit["behind"]
    if layers > 4:
        assert behind == {"truncated": True}
    else:
        assert behind["state"] == "minecraft:granite"
        assert behind["face"] == "north" and behind["xyz"] == [0, 0, layers]
        assert behind["distance"] == pytest.approx(hit["distance"] + layers, abs=1e-4)


def test_transparent_sky_and_stale_hashes(scene, tmp_path, monkeypatch):
    p = scene("glass")
    v = p.view(1, res=65, samples=1, az=0, el=0)
    args = (v["id"], 32, 32)
    assert inspect_pixel(p.name, 1, *args)["behind"] == {"background": True}
    p.edit(
        1,
        {"id": "piece0", "kind": "blocks", "rows": [[0, 0, 0, "stone"]]},
        "replacement",
    )
    p.build(2)
    with pytest.raises(ValueError, match="Stale"):
        inspect_pixel(p.name, 2, *args)
    for suffix in [".npz", ".png", ".mask.png"]:
        path = Path(v["view"]).with_suffix(suffix)
        original = path.read_bytes()
        path.write_bytes(original + b"edited")
        with pytest.raises(ValueError, match="Stale"):
            inspect_pixel(p.name, 1, *args)
        path.write_bytes(original)
    pack = tmp_path / "custom.zip"
    with ZipFile(pack, "w") as z:
        z.writestr("pack.mcmeta", "{}")
    monkeypatch.setenv("BBB_RESOURCE_PACKS", str(pack))
    with pytest.raises(ValueError, match="Stale"):
        inspect_pixel(p.name, 1, *args)
    assert p.view(1, res=65, samples=1, az=0, el=0)["id"] != v["id"]


@pytest.mark.parametrize(
    ("x", "crop", "display"),
    [
        (-1, None, None),
        (65, None, None),
        (0, [64, 64, 2, 2], None),
        (1, [0, 0, 1, 1], [1, 2]),
        (0, None, [0, 2]),
    ],
)
def test_invalid_crop(x, crop, display):
    with pytest.raises(ValueError):
        source_pixel(65, x, 0, crop, display)
