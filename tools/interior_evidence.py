"""Offline comparison for the four private style studies. Run after both rechecks."""

import json
import shutil
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from bbb import codec, store

PLATFORMS = {"fabric": ("1.21.1", 3955), "paper": ("26.3", 5023)}
ROOMS = {
    "Castle": ("Castelo", {"keep": "Salão do trono"}),
    "Village": (
        "Vila japonesa",
        {
            "pavilion0": "Casa de chá",
            "pavilion1": "Biblioteca",
            "pavilion2": "Tecelagem",
            "pavilion3": "Cartografia",
        },
    ),
    "House": ("Mansão", {"living": "Sala de estar", "studio": "Estúdio"}),
    "Ridge": (
        "Vila de montanha",
        {
            "chalet0": "Despensa",
            "chalet1": "Leitura",
            "chalet2": "Oficina",
            "chalet3": "Mapas",
        },
    ),
}


def read(path):
    return json.loads(path.read_bytes())


def check(project, platform, source, rooms):
    from mcschematic import MCSchematic

    trial = project / "labs" / platform
    report = read(trial / "report.json")
    version, data_version = PLATFORMS[platform]
    assert report["destination"] == report["trial"] == platform
    assert report["version"] == version and report["revision"] == 1
    assert report["passed"] and report["differences"] == 0 and not report["sample"]
    assert report["started"] < report["finished"] < report["recheck"]
    folder = project / "variants" / store.valid(report["variant"])
    schematic = folder / "build.schem"
    variant = read(folder / "manifest.json")
    assert (
        variant["variant"] == report["variant"] and variant["destination"] == platform
    )
    assert (
        variant["source"]
        == source["sha256"]
        == store.hash_file(project / "build.schem")
    )
    assert not variant["pending"] and variant["data_version"] == data_version
    assert store.hash_file(schematic) == variant["sha256"]
    importer = MCSchematic(str(schematic))
    imported = {
        p: importer.getBlockDataAt(p) for p in importer.getStructure().getBlockStates()
    }
    expected = codec.load(project / "build.schem")[0]
    changes = read(folder / "changes.json")
    for group in changes:
        for pt in group["positions"]:
            assert expected[tuple(pt)] == group["source"]
            expected[tuple(pt)] = group["target"]
    assert expected == imported
    assert len(imported) == source["blocks"] == variant["blocks"] == report["blocks"]
    paths = read(project / "paths.json")
    assert set(paths) == set(report["routes"]) == set(source["routes"])
    walks = {}
    for key, points in paths.items():
        assert len(points) == source["routes"][key] and len(points) >= 2
        route = read(trial / (store.valid(key) + ".json"))
        summary = report["routes"][key]
        assert summary["passed"] and route["passed"] and route["trail"]
        assert summary["reached"] == route["reached"] == len(points) - 1
        assert summary["end"] == route["end"]
        expected_end = [
            a + b for a, b in zip(report["anchor"], points[-1], strict=True)
        ]
        assert all(
            abs(a - b) < 0.69 for a, b in zip(expected_end, route["end"], strict=True)
        )
        walks[key] = dict(goal=expected_end, **route)
    cameras = read(trial / "cameras.json")
    screenshots = {}
    for key in ["day", "night", *rooms]:
        f = trial / ("shot-" + key + ".png")
        with Image.open(f) as img:
            assert img.format == "PNG" and img.width >= 900 and img.height >= 540
            img.verify()
        screenshots[key] = store.hash_file(f)
        if key in ("day", "night"):
            assert screenshots[key] == cameras[key]["sha256"]
    assert screenshots["day"] != screenshots["night"]
    return {
        "version": version,
        "sha256": variant["sha256"],
        "source": variant["source"],
        "anchor": report["anchor"],
        "blocks": len(imported),
        "changes": changes,
        "walks": walks,
        "finished": report["finished"],
        "recheck": report["recheck"],
        "differences": report["differences"],
        "cameras": cameras,
        "images": screenshots,
    }, schematic


def publish(root, out):
    source = read(out / "salas.json")
    report = {}
    for style, (label, rooms) in ROOMS.items():
        project = root / ("Study" + style) / "revisions/1"
        report[style] = {}
        for platform in PLATFORMS:
            result, schem = check(project, platform, source[style], rooms)
            report[style][platform] = result
            name = f"jogo-{style}-{platform}"
            shutil.copyfile(schem, out / (name + ".schem"))
            for shot in result["images"]:
                shutil.copyfile(
                    project / "labs" / platform / ("shot-" + shot + ".png"),
                    out / (name + "-" + shot + ".png"),
                )
        a, b = report[style].values()
        assert a["anchor"] == b["anchor"]
        for when in ("day", "night"):
            assert all(
                a["cameras"][when][k] == b["cameras"][when][k]
                for k in ("pos", "yaw", "pitch", "world_time")
            )
    assert (
        sum(len(info["walks"]) for row in report.values() for info in row.values())
        == 50
    )
    (out / "percursos-salas.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2)
    )
    with ZipFile(
        out.parent / "BigBangBuilder-interiores-jogo.zip", "w", ZIP_DEFLATED
    ) as z:
        for file in [
            out / "percursos-salas.json",
            out / "salas-gerador.py",
            *sorted(out.glob("jogo-*.schem")),
        ]:
            z.write(file, file.name)
    return report


if __name__ == "__main__":
    data = publish(
        Path("local/v1/salas-ensaio/projects"),
        Path("dist/BigBangBuilder-1.0.0-evidencias"),
    )
    print(
        {style: [len(p["walks"]) for p in row.values()] for style, row in data.items()}
    )
