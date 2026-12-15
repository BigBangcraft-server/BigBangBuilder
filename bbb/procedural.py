"""Bounded scene generation and typed native rasterization."""

import json, os, sys, tempfile, subprocess, shutil
from functools import lru_cache
import numpy as np
from . import codec, graph, runtime
from .world import ROOT, digest
from .store import pack, valid


def xyz(p):
    if (
        type(p) not in (list, tuple)
        or len(p) != 3
        or any(type(x) != int or abs(x) > 32000000 for x in p)
    ):
        raise ValueError("Invalid XYZ")
    return tuple(p)


def bounds(op):
    k, x, y, z, a, b, c, block, t = op
    xyz((k, t, 0))
    xyz((x, y, z))
    xyz((a, b, c))
    if not 0 <= k <= 3 or not 0 <= t <= 32767 or type(block) != str or len(block) > 512:
        raise ValueError("Invalid operation")
    codec.state(block)
    if k == 1:
        if min(a, c) < 0 or y > b or max(a, c) > 32767:
            raise ValueError("profile")
        r = max(a, c)
        return (x - r, y, z - r), (x + r, b, z + r)
    return tuple(map(min, (x, y, z), (a, b, c))), tuple(map(max, (x, y, z), (a, b, c)))


def drawing(source, params=None, seed=0):
    if os.environ.get("BBB_HEADLESS"):
        raise PermissionError("Scripts disabled in headless mode")
    docker = bool(os.environ.get("BBB_SDK_IMAGE"))
    if not docker and (
        not sys.platform.startswith("linux") or not shutil.which("bwrap")
    ):
        raise RuntimeError("No verified isolation backend. Use declarative parts.")
    if len(source) > 262144 or len(pack(params)) > 262144 or type(seed) != int:
        raise ValueError("Invalid source or parameters")
    cmd = [
        "bwrap",
        "--unshare-all",
        "--unshare-user",
        "--disable-userns",
        "--die-with-parent",
        "--new-session",
        "--clearenv",
        "--ro-bind",
        "/usr",
        "/usr",
        "--symlink",
        "usr/lib",
        "/lib",
        "--symlink",
        "usr/lib64",
        "/lib64",
    ]
    for name in ("runner.py", "sdk.py"):
        cmd += ["--ro-bind", str(ROOT / "bbb" / name), "/sdk/" + name]
    cmd += ["--remount-ro", "/", "/usr/bin/python3", "-I", "-B", "-S", "/sdk/runner.py"]
    if docker:
        cmd = runtime.container_command()
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        ret = subprocess.run(
            cmd,
            input=pack(dict(source=source, params=params or {}, seed=seed)).encode(),
            stdout=out,
            stderr=err,
            timeout=8,
        )
        if ret.returncode or out.tell() > 8 * 1024**2:
            err.seek(0)
            raise ValueError("SCRIPT_FAILED " + err.read(1024).decode(errors="replace"))
        out.seek(0)
        s = json.load(out)
    if (
        set(s) != {"origin", "size", "seed", "rooms", "parts", "routes", "clear"}
        or s["seed"] != seed
    ):
        raise ValueError("Scene schema")
    xyz(s["origin"])
    codec.length(xyz(s["size"]))
    if not 1 <= len(s["parts"]) <= 512:
        raise ValueError("Part limit")
    cost = 0
    for c in s["parts"]:
        if (
            set(c) != {"kind", "id", "at", "uses", "ops", "rotation"}
            or c["kind"] != "native"
            or c["rotation"] not in (0, 90, 180, 270)
        ):
            raise ValueError("Native parts only")
        xyz(c["at"])
        valid(c["id"])
        for op in c["ops"]:
            lo, hi = bounds(op)
            cost += (hi[0] - lo[0] + 1) * (hi[1] - lo[1] + 1) * (hi[2] - lo[2] + 1)
        if cost > 4000000:
            raise ValueError("Scene operation budget")
    for a, b in s["clear"]:
        xyz(a)
        xyz(b)
        if any(abs(x - y) > 256 for x, y in zip(a, b)):
            raise ValueError("Clear bounds")
    if len(s["clear"]) > 256 or len(s["routes"]) > 128:
        raise ValueError("Scene metadata")
    for key, (a, b) in s["routes"].items():
        valid(key)
        xyz(a)
        xyz(b)
    graph.index(s)
    s["script"] = dict(
        source=digest(source.encode()),
        params=params or {},
        sdk=digest((ROOT / "bbb/sdk.py").read_bytes()),
        kernel=digest(runtime.native("voxel").read_bytes()),
    )
    return s


def register(p, source, params=None, seed=0):
    s = drawing(source, params, seed)
    key = graph.digest(s)
    codec.atomic(p.dir / "scripts" / s["script"]["source"], source.encode())
    codec.atomic(p.dir / "proposals" / key, pack(s).encode())
    return dict(
        id=key, parts=len(s["parts"]), size=s["size"], source=s["script"]["source"]
    )


def select(p, parent, key, proposal):
    from .edits import rebase

    s = json.loads((p.dir / "proposals" / valid(proposal)).read_bytes())
    if graph.digest(s) != proposal:
        raise ValueError("Candidate changed")
    if parent:
        old = p.revision(parent)[1]
        if "terrain" in old:
            raise ValueError("Re-adapt the original source after changing its geometry")
        for name in ("manual", "references", "materials", "intent"):
            if name in old:
                s[name] = old[name]
        rebase(s, p.asset, p, parent)
    return p.save(parent, s, key)


def raster(ops, clip=None):
    if not ops:
        return
    if len(ops) > 100000:
        raise ValueError("Operation limit")
    ranges = [bounds(op) for op in ops]
    minimum = tuple(map(min, zip(*(a for a, b in ranges))))
    maximum = tuple(map(max, zip(*(b for a, b in ranges))))
    if clip:
        minimum = tuple(map(max, minimum, clip[0]))
        maximum = tuple(map(min, maximum, clip[1]))
    size = tuple(b - a + 1 for a, b in zip(minimum, maximum))
    if min(size) < 1:
        return
    volume = codec.length(size)
    materials = {}
    rows = [[1, *minimum, *size, len(ops)]]
    for op in ops:
        rows.append([*op[:7], materials.setdefault(op[7], len(materials) + 1), op[8]])
    payload = "\n".join(" ".join(map(str, row)) for row in rows).encode()
    data = kernel(payload) if volume < 250000 else run(payload)
    indices = np.frombuffer(data, dtype=np.int32).reshape(size[1], size[2], size[0])
    palette = [None, *materials]
    ys, zs, xs = np.nonzero(indices)
    for x, y, z, m in zip(
        xs + minimum[0], ys + minimum[1], zs + minimum[2], indices[ys, zs, xs]
    ):
        yield (int(x), int(y), int(z)), palette[m]


def run(data):
    return subprocess.run(
        [runtime.native("voxel")],
        input=data,
        timeout=6,
        capture_output=True,
        check=True,
    ).stdout


kernel = lru_cache(24)(run)
