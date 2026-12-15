"""Hierarchical, resumable city projects. One child revision per editable 64x64 region."""

import hashlib
import io
import json
import os
import tempfile
import time
import zipfile

from PIL import Image

from . import codec, graph, procedural, design, world
from .store import Project, pack, valid, hash_file


_OUTPUTS = ("build.schem", "owners.z", "design.json", "graph.json")


def _conflict(path):
    raise ValueError(
        f"REGION_CONFLICT: preserve {path.name} and reconcile before retrying"
    )


def _receipt(folder):
    return folder.parent / ".receipts" / (folder.name + ".json")


def _publish_zip(scratch, target):
    """A revision is immutable. Reuse equivalent archives regardless of ZIP timestamps."""
    try:
        os.link(scratch, target)
    except FileExistsError:
        if target.is_symlink() or not target.is_file():
            _conflict(target)
        try:
            with zipfile.ZipFile(target) as old, zipfile.ZipFile(scratch) as new:
                if sorted(old.namelist()) != sorted(new.namelist()):
                    _conflict(target)
                for name in new.namelist():
                    if old.getinfo(name).file_size != new.getinfo(name).file_size:
                        _conflict(target)
                    with old.open(name) as a, new.open(name) as b:
                        if (
                            hashlib.file_digest(a, "sha256").digest()
                            != hashlib.file_digest(b, "sha256").digest()
                        ):
                            _conflict(target)
        except (zipfile.BadZipFile, RuntimeError, EOFError) as exc:
            raise ValueError(f"REGION_CONFLICT: unreadable {target.name}") from exc
    with target.open("rb") as archive:
        return hashlib.file_digest(archive, "sha256").hexdigest()


def _seal(folder, row, files):
    hashes = {name: world.digest(data) for name, data in files.items()}
    if hashes["build.schem"] != row.get("hash"):
        _conflict(folder / "build.schem")
    codec.immutable(_receipt(folder), pack(dict(row=row, hashes=hashes)).encode())


def _publish(folder, row, files):
    # Check surviving files before even recreating a missing completion marker.
    for name, data in files.items():
        path = folder / name
        if path.exists() and (not path.is_file() or path.read_bytes() != data):
            _conflict(path)
    _seal(folder, row, files)
    for name, data in files.items():
        codec.immutable(folder / name, data)
    codec.immutable(folder / "tile.json", pack(row).encode())


def _snapshot(folder, i, j):
    """Check and return the same bytes used for the map, inheritance and export."""
    marker = folder / "tile.json"
    receipt = _receipt(folder)
    try:
        seal = json.loads(receipt.read_bytes()) if receipt.is_file() else None
        if marker.is_file():
            row = json.loads(marker.read_bytes())
        elif seal is not None:
            row = seal["row"]
        else:
            raise ValueError("Missing regional manifest")
        if (
            not isinstance(row, dict)
            or row.get("tile") != [i, j]
            or row.get("translation") != [64 * i, 0, 64 * j]
        ):
            _conflict(marker)
        if seal is not None and row != seal["row"]:
            _conflict(marker)
        files = {}
        for name in _OUTPUTS:
            path = folder / name
            if path.is_symlink() or not path.is_file():
                _conflict(path)
            files[name] = path.read_bytes()
            if seal is not None and world.digest(files[name]) != seal["hashes"][name]:
                _conflict(path)
        if world.digest(files["build.schem"]) != row.get("hash"):
            _conflict(folder / "build.schem")
        if seal is None:
            # Migrate published 0.2/RC projects without changing their ZIP entries.
            previous = folder.parent / "city.zip"
            if previous.is_file():
                with zipfile.ZipFile(previous) as archive:
                    manifest = json.loads(archive.read("manifest.json"))
                    idx = j * (manifest["plan"]["side"] // 64) + i
                    if manifest["tiles"][idx] != row:
                        _conflict(marker)
                    for name, data in files.items():
                        if archive.read(folder.name + "/" + name) != data:
                            _conflict(folder / name)
            _seal(folder, row, files)
        if not marker.exists():
            codec.immutable(marker, pack(row).encode())
        return row, files
    except (
        KeyError,
        IndexError,
        TypeError,
        zipfile.BadZipFile,
        json.JSONDecodeError,
        UnicodeDecodeError,
    ) as exc:
        raise ValueError("REGION_CONFLICT: invalid regional records") from exc


def district(i, j):
    return ("harbor", "market", "grove", "heights")[(i // 2 + j // 2 * 3) % 4]


def city_root(p, r):
    r, spec = p.revision(r)
    plan = spec["district_plan"]
    return p.path(r) / "districts", plan


def create(p, parent, key, side=512, seed=42, source=None):
    if type(seed) != int:
        raise ValueError("Invalid seed")
    if type(side) != int or side < 64 or side % 64:
        raise ValueError("Use multiples of 64")
    if source is None:
        source = (procedural.ROOT / "examples/district.py").read_text()
    if len(source) > 262144:
        raise ValueError("Source too large")
    asset = graph.digest(source)
    codec.immutable(p.dir / "city-sources" / asset, source.encode())
    return p.save(
        parent,
        dict(
            origin=[0, 0, 0],
            size=[1, 1, 1],
            parts=[],
            district_plan=dict(side=side, seed=seed, source=asset, edge=64),
        ),
        key,
    )


def update(p, parent, key, i, j, child_revision):
    """Pin a compiled child revision. The previous master and its files stay intact."""
    if parent <= 0 or child_revision <= 0:
        raise ValueError("Explicit revisions required")
    _, spec = p.revision(parent)
    old = region(p, parent, i, j)
    child = Project(old["project"])
    try:
        version, scene = child.revision(child_revision)
        if version <= old["revision"]:
            raise ValueError("Expected a newer regional revision")
        if "terrain" in scene:
            raise ValueError("Site-specific changes require their own anchor")
        child.build(version)
        validate(scene, codec.load(child.file(version))[0])
        entry = dict(revision=version, hash=hash_file(child.file(version)))
    finally:
        child.db.close()
    spec.setdefault("tile_overrides", {})[f"{i}_{j}"] = entry
    spec.setdefault("city_root_revision", parent)
    return p.save(parent, spec, key)


def region(p, r, i, j):
    r, spec = p.revision(r)
    n = spec["district_plan"]["side"] // 64
    if not (type(i) is type(j) is int and 0 <= i < n and 0 <= j < n):
        raise ValueError("Outside master plan")
    marker = p.path(r) / "districts" / f"{i}_{j}" / "blocked.json"
    try:
        result = _region(p, r, i, j)
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        codec.atomic(
            marker,
            pack(dict(tile=[i, j], status="blocked", reason=str(exc)[:200])).encode(),
        )
        if isinstance(exc, FileNotFoundError):
            raise ValueError("Missing regional input") from exc
        raise
    marker.unlink(missing_ok=True)
    return result


def tile_status(folder, i, j):
    root = folder / f"{i}_{j}"
    for name in ("blocked.json", "tile.json"):
        try:
            return json.loads((root / name).read_bytes())
        except FileNotFoundError:
            continue
    return dict(tile=[i, j], status="pending")


def _region(p, r, i, j):
    r, master = p.revision(r)
    folder, plan = city_root(p, r)
    if not (0 <= i < plan["side"] // 64 and 0 <= j < plan["side"] // 64):
        raise ValueError("Outside master plan")
    stem = f"{i}_{j}"
    output = folder / stem
    result = output / "tile.json"
    if result.exists() or (
        _receipt(output).is_file() and all((output / k).is_file() for k in _OUTPUTS)
    ):
        row, _ = _snapshot(output, i, j)
        return dict(row, cached=True)
    root = master.get("city_root_revision", r)
    if root != r:
        if root >= r or p.revision(root)[1].get("district_plan") != plan:
            raise ValueError("Broken city lineage")
        pinned = master.get("tile_overrides", {}).get(stem)
        if not pinned:
            region(p, root, i, j)
            src = p.path(root) / "districts" / stem
            row, files = _snapshot(src, i, j)
            _publish(output, row, files)
            return dict(row, cached=True)
    else:
        pinned = None
    owner = "Tile_" + graph.digest([p.name, root, plan, i, j])[:22]
    child = Project(owner)
    try:
        source = (p.dir / "city-sources" / valid(plan["source"])).read_text()
        if graph.digest(source) != plan["source"]:
            raise ValueError("Source mismatch")
        if pinned:
            rev = pinned["revision"]
            if hash_file(child.file(rev)) != pinned["hash"]:
                raise ValueError("Pinned region changed")
        else:
            prop = procedural.register(
                child,
                source,
                dict(tile=[i, j], district=district(i, j), side=plan["side"]),
                plan["seed"] + int(graph.digest([i, j])[:8], 16),
            )
            rev = procedural.select(child, 0, "original", prop["id"])
        _, s = child.revision(rev)
        if s["origin"] != [0, -4, 0] or s["size"] != [64, 48, 64]:
            raise ValueError("Expected tile extent")
        info = child.build(rev)
        blocks, _, _ = codec.load(child.file(rev))
        validate(s, blocks)
        output.mkdir(parents=True, exist_ok=True)
        files = {f: (child.path(rev) / f).read_bytes() for f in _OUTPUTS}
        row = dict(
            project=owner,
            revision=rev,
            tile=[i, j],
            translation=[64 * i, 0, 64 * j],
            district=district(i, j),
            blocks=len(blocks),
            rooms=len(s["rooms"]),
            routes=len(s["routes"]),
            hash=info["sha256"],
            default="keep",
            filled="place",
            excavate=[],
        )
    finally:
        child.db.close()
    _publish(output, row, files)
    return row


def overview(tile):
    blocks, _, _ = codec.load(tile)
    im = Image.new("RGB", (64, 64), "#37605b")
    colors = {
        "moss_block": "#65965e",
        "cherry_leaves": "#ecb5ab",
        "flowering_azalea_leaves": "#377b55",
        "deepslate_tiles": "#30385b",
        "dark_prismarine": "#276269",
        "warped_planks": "#398e87",
        "gold_block": "#ffcf71",
        "polished_deepslate": "#474c6b",
        "bricks": "#cb6356",
        "red_terracotta": "#b55147",
        "mud_bricks": "#bb8860",
        "dark_oak_planks": "#7a5145",
        "smooth_stone": "#e2d6bd",
        "sea_lantern": "#bce9ff",
        "light_blue_stained_glass": "#55bcc8",
        "coarse_dirt": "#bd9467",
    }
    for (x, y, z), v in blocks.items():
        if y >= 0:
            im.putpixel(
                (x, z),
                tuple(
                    bytes.fromhex(
                        colors.get(v.split(":")[1].split("[")[0], "#b1a895")[1:]
                    )
                ),
            )
    return im


def compile_city(p, r, checkpoint=lambda: None):
    from . import locking

    r, _ = p.revision(r)
    folder, plan = city_root(p, r)
    folder.mkdir(exist_ok=True, parents=True)
    n = plan["side"] // 64
    if n > 128:
        raise ValueError("Use region_compile for sparse projects")
    with (folder / "compile.lock").open("a+b") as lock:
        locking.flock(lock, locking.LOCK_EX)
        return _compile_city(p, r, checkpoint, folder, n)


def _compile_city(p, r, checkpoint, folder, n):
    start = time.monotonic()
    failures = []
    blocked_count = 0
    computed = 0

    def save_progress(phase):
        codec.atomic(
            folder / "progress.json",
            pack(
                dict(
                    completed=computed,
                    total=n * n,
                    blocked=failures,
                    blocked_count=blocked_count,
                    phase=phase,
                )
            ).encode(),
        )

    checkpoint()
    save_progress("building")
    for j in range(n):
        for i in range(n):
            checkpoint()
            try:
                region(p, r, i, j)
                computed += 1
            except (ValueError, RuntimeError) as exc:
                blocked_count += 1
                if len(failures) < 32:
                    failures.append([i, j, str(exc)[:200]])
            save_progress("building")
    if blocked_count:
        save_progress("blocked")
        raise ValueError(f"{blocked_count} blocked regions: {failures[:3]}")
    save_progress("packaging")
    result = package(p, r, checkpoint, start)
    save_progress("complete")
    return result


def package(p, r, checkpoint=lambda: None, start=None):
    folder, plan = city_root(p, r)
    n = plan["side"] // 64
    if n > 128:
        raise ValueError("Export individual regional packages for this extent")
    rows = []
    image = Image.new("RGB", (64 * n, 64 * n))
    path = folder / "city.zip"
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as handle:
        tmp = type(folder)(handle.name)
    try:
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for j in range(n):
                for i in range(n):
                    checkpoint()
                    f = folder / f"{i}_{j}"
                    if (f / "blocked.json").exists():
                        raise ValueError("Blocked tile")
                    item, files = _snapshot(f, i, j)
                    rows.append(item)
                    image.paste(
                        overview(io.BytesIO(files["build.schem"])), (64 * i, 64 * j)
                    )
                    for name, data in files.items():
                        zf.writestr(f"{i}_{j}/" + name, data)
            manifest = dict(
                plan=plan,
                format=1,
                base=3955,
                tiles=rows,
                edges=2 * n * (n - 1),
                routes=sum(t["routes"] for t in rows),
                blocks=sum(t["blocks"] for t in rows),
                rooms=sum(t["rooms"] for t in rows),
            )
            zf.writestr("manifest.json", pack(manifest))
            source = (p.dir / "city-sources" / valid(plan["source"])).read_text()
            if graph.digest(source) != plan["source"]:
                raise ValueError("Source mismatch")
            zf.writestr("district.py", source)
            zf.writestr(
                "README.txt",
                "Each folder uses local coordinates. Paste at base anchor + translation from manifest.json. Preserve air. Inspect target protections before any paste.",
            )
        checkpoint()
        digest = _publish_zip(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    image.resize((min(2048, 128 * n),) * 2, Image.Resampling.NEAREST).save(
        folder / "map.png"
    )
    codec.atomic(folder / "manifest.json", pack(manifest).encode())
    result = dict(
        package=str(path),
        sha256=digest,
        seconds=time.monotonic() - start if start else None,
        regions=n * n,
        **{k: manifest[k] for k in ["blocks", "rooms", "routes", "edges"]},
    )
    return p.record(r, "districts", result)


def validate(s, blocks):
    if s["origin"] != [0, -4, 0] or s["size"] != [64, 48, 64]:
        raise ValueError("Expected tile extent")
    # Check every straight street and portal by its actual cells, with full player clearance.
    for route, (a, b) in s["routes"].items():
        if any(not 0 <= v < 64 for pt in (a, b) for v in pt):
            raise ValueError("Route out of bounds")
        for x, y, z in design.line(a, b):
            if (x, y, z) not in blocks or any((x, y + k, z) in blocks for k in (1, 2)):
                raise ValueError(f"Blocked route {route} at {x},{y},{z}")
    if s["routes"].get("across") != [[0, 0, 32], [63, 0, 32]] or s["routes"].get(
        "along"
    ) != [[32, 0, 0], [32, 0, 63]]:
        raise ValueError("Missing street")
    for x, z in [(0, 32), (63, 32), (32, 0), (32, 63)]:
        if (x, 0, z) not in blocks or (x, 1, z) in blocks or (x, 2, z) in blocks:
            raise ValueError("Broken connector")


def export_variant(p, r, destination, checkpoint=lambda: None):
    """Package resolved children offline, preserving the source and the placement masks."""
    from . import palette

    destination = valid(destination)
    r, _ = p.revision(r)
    folder, plan = city_root(p, r)
    manifest = json.loads((folder / "manifest.json").read_bytes())
    side = plan["side"] // 64
    if manifest["plan"] != plan or len(manifest["tiles"]) != side**2:
        raise ValueError("Incomplete city")
    target = folder / ("city-" + destination + ".zip")
    profile = None
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
        scratch = type(folder)(tmp.name)
    try:
        with zipfile.ZipFile(scratch, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for idx, tile in enumerate(manifest["tiles"]):
                checkpoint()
                i, j = idx % side, idx // side
                name = f"{i}_{j}"
                f = folder / name
                row, files = _snapshot(f, i, j)
                if (f / "blocked.json").exists() or tile != row:
                    raise ValueError("Inconsistent tile " + name)
                child = Project(tile["project"])
                rev = tile["revision"]
                try:
                    matches = child.db.execute(
                        "select manifest from variants where rev=? and destination=? limit 2",
                        (rev, destination),
                    ).fetchall()
                    if len(matches) != 1:
                        raise ValueError("Missing or ambiguous destination for " + name)
                    info = json.loads(matches[0][0])
                    identity = {
                        k: info[k]
                        for k in (
                            "destination",
                            "server",
                            "catalog",
                            "version",
                            "data_version",
                        )
                    }
                    if profile is None:
                        profile = identity
                    if (
                        identity != profile
                        or info["source"] != tile["hash"]
                        or identity["destination"] != destination
                    ):
                        raise ValueError("Incompatible tile " + name)
                    key = info["variant"]
                    blocks, origin, size = palette.read(child, key, revision=rev)
                    if (
                        len(blocks) != tile["blocks"]
                        or list(origin) != [0, -4, 0]
                        or list(size) != [64, 48, 64]
                    ):
                        raise ValueError("Geometry changed " + name)
                    root = child.path(rev) / "variants" / key
                    changes = json.loads((root / "changes.json").read_bytes())
                    core = {
                        k: v
                        for k, v in info.items()
                        if k not in ("variant", "sha256", "file")
                    }
                    if world.digest(pack([core, changes]).encode()) != key:
                        raise ValueError("Invalid changes " + name)
                    data = (root / "build.schem").read_bytes()
                    if world.digest(data) != info["sha256"]:
                        raise ValueError("Modified export " + name)
                    zf.writestr(name + "/build.schem", data)
                    zf.writestr(name + "/changes.json", pack(changes))
                    for file in ("owners.z", "design.json", "graph.json"):
                        zf.writestr(name + "/" + file, files[file])
                    tile.update(
                        source_hash=tile["hash"],
                        hash=info["sha256"],
                        variant=key,
                        substitutions=info["substitutions"],
                    )
                finally:
                    child.db.close()
            manifest.update(
                format=2,
                source_base=manifest["base"],
                base=profile["data_version"],
                target=profile,
            )
            zf.writestr("manifest.json", pack(manifest))
            source = (p.dir / "city-sources" / valid(plan["source"])).read_text()
            if graph.digest(source) != plan["source"]:
                raise ValueError("Source mismatch")
            zf.writestr("district.py", source)
            zf.writestr(
                "README.txt",
                "Use anchor + translation per tile. Keep air. Check protections before pasting. Designs use the source palette. See each changes.json for target substitutions.",
            )
        checkpoint()
        digest = _publish_zip(scratch, target)
        return p.record(
            r,
            "district_export",
            dict(
                package=str(target),
                sha256=digest,
                regions=side**2,
                blocks=manifest["blocks"],
                target=profile,
            ),
        )
    finally:
        scratch.unlink(missing_ok=True)
