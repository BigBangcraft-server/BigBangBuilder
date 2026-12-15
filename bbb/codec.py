"""Sponge v2 for Java editions with destination-specific palettes. Coordinates are relative to the paste anchor."""

import gzip
import io
import os
import re
import tempfile
import zipfile
from functools import lru_cache
from pathlib import Path

import nbtlib as n
import numpy as np

AIR = "minecraft:air"
JAR = Path(
    os.environ.get(
        "BBB_JAR",
        Path.home()
        / "Documents/curseforge/minecraft/Install/versions/1.21.1/1.21.1.jar",
    )
)
LIMIT = 16_777_216


@lru_cache
def ids():
    if not JAR.is_file():
        raise ValueError("Set BBB_JAR to the Minecraft 1.21.1 client jar")
    with zipfile.ZipFile(JAR) as f:
        return {
            Path(x).stem
            for x in f.namelist()
            if x.startswith("assets/minecraft/blockstates/")
        }


@lru_cache(maxsize=8192)
def state(v):
    v = v.removeprefix("minecraft:")
    if (
        not re.fullmatch(
            r"[a-z0-9_]+(\[[a-z0-9_]+=[a-z0-9_]+(,[a-z0-9_]+=[a-z0-9_]+)*\])?", v
        )
        or v.split("[")[0] not in ids()
    ):
        raise ValueError("Invalid vanilla block: " + v)
    return "minecraft:" + v


def atomic(file, data):
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=file.parent, delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, file)


def immutable(path, data):
    """Publish a project artifact once. A racing writer must never be replaced."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
            scratch = Path(file.name)
            try:
                file.write(data)
                file.flush()
                os.fsync(file.fileno())
            except OSError:
                file.close()
                scratch.unlink(missing_ok=True)
                raise
        try:
            os.link(scratch, path)
        except FileExistsError:
            pass
        except OSError as exc:
            raise ValueError(f"Cannot publish {path.name} without replacement") from exc
        finally:
            scratch.unlink(missing_ok=True)
    if path.is_symlink() or not path.is_file() or path.read_bytes() != data:
        raise ValueError(
            f"REGION_CONFLICT: preserve {path.name} and reconcile before retrying"
        )


def length(size):
    w, h, d = map(int, size)
    if min(size) < 1 or max(size) > 32767 or w * h * d > LIMIT:
        raise ValueError("Split the selection into smaller lots")
    return w * h * d


def encode(v):
    a = bytearray()
    while v >= 128:
        a.append((v & 127) | 128)
        v >>= 7
    a.append(v)
    return a


def decode(data, count):
    result = []
    num = shift = 0
    for v in data:
        num |= (v & 127) << shift
        if v < 128:
            result.append(num)
            num = shift = 0
            if len(result) > count:
                raise ValueError("extra block data")
        else:
            shift += 7
            if shift > 28:
                raise ValueError("invalid VarInt")
    if shift or len(result) != count:
        raise ValueError("incomplete block data")
    return np.asarray(result, dtype=np.int64)


def reference(s):
    if not re.fullmatch(
        r"[a-z0-9_.-]+:[a-z0-9_/.-]+(\[[a-z0-9_]+=[a-z0-9_]+(,[a-z0-9_]+=[a-z0-9_]+)*\])?",
        s,
    ):
        raise ValueError("Invalid block state " + s)
    return s


def dump(path, blocks, origin, size, *, data_version=3955, registry=None, preserve=False):
    ox, oy, oz = origin
    w, h, d = size
    indices = np.zeros(length(size), dtype="i")
    pal = {AIR: 0}
    for (x, y, z), s in blocks.items():
        x -= ox
        y -= oy
        z -= oz
        if not (0 <= x < w and 0 <= y < h and 0 <= z < d):
            raise ValueError(f"Outside lot {(x + ox, y + oy, z + oz)}")
        v = state(s) if registry is None else reference(s)
        if registry is not None and v.partition("[")[0] not in registry:
            raise ValueError("Outside registry")
        indices[x + w * (z + d * y)] = pal.setdefault(v, len(pal))
    if len(pal) <= 128:
        raw = indices.astype("b")
    else:
        codes = [encode(i) for i in range(len(pal))]
        buf = bytearray()
        for i in indices:
            buf.extend(codes[i])
        raw = np.frombuffer(buf, "b")
    meta = n.Compound({"WEOffset" + k: n.Int(v) for k, v in zip("XYZ", origin)})
    f = n.File(
        {
            "Width": n.Short(w),
            "Height": n.Short(h),
            "Length": n.Short(d),
            "DataVersion": n.Int(data_version),
            "Version": n.Int(2),
            "Metadata": meta,
            "Offset": n.IntArray([0, 0, 0]),
            "BlockEntities": n.List[n.Compound](),
            "Palette": n.Compound({k: n.Int(v) for k, v in pal.items()}),
            "PaletteMax": n.Int(len(pal)),
            "BlockData": n.ByteArray(raw),
        },
        root_name="Schematic",
    )
    out = io.BytesIO()
    f.write(out)
    write = immutable if preserve else atomic
    write(path, gzip.compress(out.getvalue(), mtime=0))
    if load(path, data_version=data_version, registry=registry) != (
        blocks,
        tuple(origin),
        tuple(size),
    ):
        raise ValueError("Readback mismatch")


def load(path, *, data_version=3955, registry=None):
    with gzip.open(path, "rb") as f:
        buf = f.read(96 * 1024**2 + 1)
    if len(buf) > 96 * 1024**2:
        raise ValueError("Oversized file")
    f = n.File.parse(io.BytesIO(buf))
    if (
        f["Version"] != 2
        or f["DataVersion"] != data_version
        or f.get("BlockEntities")
        or f.get("Entities")
        or "BiomeData" in f
    ):
        raise ValueError("Expected Sponge v2, matching DataVersion, blocks only")
    size = w, h, d = tuple(int(f[k]) for k in ["Width", "Height", "Length"])
    total = length(size)
    meta = f.get("Metadata", {})
    origin = ox, oy, oz = tuple(
        int(meta.get("WEOffset" + k, v))
        for k, v in zip("XYZ", f.get("Offset", [0] * 3))
    )
    pal = {
        int(v): state(k) if registry is None else reference(str(k))
        for k, v in f["Palette"].items()
    }
    if registry is not None and any(
        v.partition("[")[0] not in registry for v in pal.values()
    ):
        raise ValueError("Outside registry")
    if len(pal) != len(f["Palette"]) or set(pal) != set(range(len(pal))):
        raise ValueError("Invalid palette")
    data = bytes(f["BlockData"])
    idx = (
        np.frombuffer(data, "B")
        if len(data) == total and len(pal) <= 128
        else decode(data, total)
    )
    if int(idx.max()) >= len(pal):
        raise ValueError("Palette index")
    result = {}
    for i in np.flatnonzero(
        idx != next((j for j, v in pal.items() if v == AIR), -1)
    ).tolist():
        result[i % w + ox, i // (w * d) + oy, i // w % d + oz] = pal[int(idx[i])]
    return result, origin, size
