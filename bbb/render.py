"""Orthographic colour/depth/object buffers produced from the exported schematic."""

import hashlib
import io
import json
import math
import os
import struct
import subprocess
import tempfile
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from .codec import JAR, load
from .runtime import native


@lru_cache(maxsize=24)
def _fingerprint(path, inode, size, modified, changed):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def resources():
    """Ordered content identifiers, independent of the user's install location."""
    paths = [JAR, *filter(None, os.getenv("BBB_RESOURCE_PACKS", "").split(os.pathsep))]
    result = []
    for name in [native("view"), *paths]:
        path = Path(name).resolve()
        st = path.stat()
        result.append(_fingerprint(path, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns))
    return {"renderer": result[0], "assets": result[1:]}


def material(n):
    n = n.removeprefix("waxed_")
    for suffix in ("_slab", "_stairs", "_fence"):
        if n.endswith(suffix):
            n = n[: -len(suffix)]
            if n in (
                "spruce",
                "birch",
                "dark_oak",
                "oak",
                "cherry",
                "warped",
                "crimson",
                "acacia",
                "jungle",
                "bamboo",
                "mangrove",
            ):
                n += "_planks"
            if n in (
                "stone_brick",
                "deepslate_tile",
                "quartz_brick",
                "red_nether_brick",
                "mud_brick",
                "brick",
                "prismarine_brick",
                "mossy_stone_brick",
            ):
                n += "s"
    return {
        "grass_block": "grass_block_side",
        "water": "water_still",
        "smooth_sandstone": "sandstone_top",
        "barrel": "barrel_side",
        "smooth_quartz": "quartz_block_bottom",
        "quartz_block": "quartz_block_side",
        "quartz": "quartz_block_side",
        "chain": "iron_block",
        "lightning_rod": "copper_block",
        "crafting_table": "crafting_table_front",
        "bell": "gold_block",
    }.get(n, n)


def parts(n, k):
    m = material(n)
    if n.endswith("_carpet"):
        yield n.removesuffix("_carpet")+"_wool",(0,0,0,16,1,16)
    elif n.endswith("_froglight"):
        yield n+"_side",(0,0,0,16,16,16)
    elif n.endswith("_slab") and "double" not in k:
        lo = 8 if "type=top" in k else 0
        yield m, (0, lo, 0, 16, lo + 8, 16)
    elif n.endswith("_stairs"):
        a = 8 if "half=top" in k else 0
        yield m, (0, a, 0, 16, a + 8, 16)
        yield (
            m,
            (
                8 if "east" in k else 0,
                8 - a,
                8 if "south" in k else 0,
                8 if "west" in k else 16,
                16 - a,
                8 if "north" in k else 16,
            ),
        )
    elif n.endswith("_fence"):
        yield "sea_lantern" if n=="end_rod" else m, (6, 0, 6, 10, 16, 10)
        for d, (x, z, u, v) in zip(
            ["east", "west", "north", "south"],
            [(10, 7, 16, 9), (0, 7, 6, 9), (7, 0, 9, 6), (7, 10, 9, 16)],
        ):
            if d + "=true" in k:
                for j in (6, 12):
                    yield m, (x, j, z, u, j + 3, v)
    elif n in ["lantern", "soul_lantern"]:
        y = 4 if "hanging=true" in k else 0
        yield "iron_block", (6, 8 + y, 6, 10, y + 12, 10)
        yield (
            "shroomlight" if n == "lantern" else "sea_lantern",
            (5, y, 5, 11, y + 8, 11),
        )
    elif n in ["lightning_rod", "chain", "end_rod"]:
        yield "sea_lantern" if n=="end_rod" else m, (6, 0, 6, 10, 16, 10)
    elif n == "ladder":
        yield m, (0, 0, 14, 16, 16, 16)
    else:
        yield m, (0, 0, 0, 16, 16, 16)


def view(schem, target, owners=None, az=34, el=23, res=640, clip=None, samples=5,level=2,night=False,eye=None,fov=65):
    if not 64 <= res <= 1600 or not 1 <= samples <= 24:
        raise ValueError("Resolution/samples")
    data, o, size = load(schem)
    target = Path(target)
    target.parent.mkdir(exist_ok=True, parents=True)
    coords = []
    names = []
    boxes = bytearray()
    surfaces = []
    missing = set()
    from contextlib import ExitStack
    from .models import Models
    if level not in (1,2) or not 15<=fov<=125:raise ValueError('camera')
    if eye is not None and (len(eye)!=3 or not all(math.isfinite(x) for x in eye)):raise ValueError('eye')
    with ExitStack() as stack:
        jars=[stack.enter_context(zipfile.ZipFile(path)) for path in [JAR,*filter(None,os.getenv("BBB_RESOURCE_PACKS","").split(os.pathsep))]]
        models=Models(jars)
        paths = {
            Path(p).stem: p
            for p in models.files
            if p.startswith("assets/minecraft/textures/block/") and p.endswith(".png")
        }

        @lru_cache(None)
        def tex(t):
            if t not in paths and level!=1:
                missing.add(t)
                t = "magenta_concrete"
            if level==1:
                rgb=hashlib.sha256(t.encode()).digest()
                arr=np.full((16,16,4),[80+v//2 for v in rgb[:3]]+[255],dtype=np.uint8)
            else:
                src=models.files[paths[t]]
                if src.getinfo(paths[t]).file_size>16777216:raise ValueError("Texture too large")
                pic=Image.open(io.BytesIO(src.read(paths[t])))
                if pic.width*pic.height>16777216:raise ValueError("Texture dimensions")
                arr=np.array(pic.crop((0,0,pic.width,min(pic.width,pic.height))).convert("RGBA").resize((16,16),Image.Resampling.NEAREST)).copy()
            if t in {"oak_leaves","birch_leaves","spruce_leaves","jungle_leaves","acacia_leaves","dark_oak_leaves","mangrove_leaves","grass_block_top"}:
                arr[:, :, :3] = arr[:, :, :3] * [0.53, 0.86, 0.28]
            if t == "water_still":
                arr[:, :, :3] = [42, 129, 210]
            surfaces.append(arr.tobytes())
            return len(surfaces) - 1

        for p, k in data.items():
            if clip and any(v < clip[i] or v > clip[i + 3] for i, v in enumerate(p)):
                continue
            n = k.split(":")[1].split("[")[0]
            idx = len(coords)
            coords.append(p)
            names.append((owners or {}).get(p, "import"))
            geometry=models.parts(n,k) if level==2 else [(n,(0,0,0,16,16,16),n)]
            for m, shape, upper in geometry or [(m,shape,None) for m,shape in parts(n,k)]:
                top = {
                    "grass_block": "grass_block_top",
                    "cut_sandstone": "sandstone_top",
                    "bookshelf": "oak_planks",
                    "barrel": "barrel_top",
                }.get(n, m + "_top" if m + "_top" in paths else m)
                top=upper or top
                light = (
                    3
                    if n in ["lantern","end_rod","ochre_froglight"] or m in ["shroomlight", "glowstone", "sea_lantern"]
                    else 2
                    if m in ["orange_stained_glass", "yellow_stained_glass"]
                    else 0
                )
                boxes.extend(
                    struct.pack(
                        "6f4i",
                        *(p[i % 3] + v / 16 for i, v in enumerate(shape)),
                        tex(m),
                        tex(top),
                        light,
                        idx,
                    )
                )
    if not coords:
        raise ValueError("Empty view")
    a = math.radians(az) + 1e-7
    e = math.radians(el) + 1e-7
    ca, sa, ce, se = math.cos(a), math.sin(a), math.cos(e), math.sin(e)
    xyz = np.array(coords) + 0.5
    right, up, depth = (
        xyz
        @ np.array([[-ca, 0, -sa], [-sa * se, ce, ca * se], [sa * ce, se, -ca * ce]]).T
    ).T

    def mid(v):
        return (v.max() + v.min()) * 0.5

    scale = max(np.ptp(right) + 2, np.ptp(up) + 2) * 1.06
    args = [res, res, samples, a, e, scale, mid(up), mid(right), depth.max() + 16]
    args.extend([level,int(night)])
    if eye is not None:args.extend([*eye,math.radians(fov)])
    with tempfile.TemporaryDirectory() as work:
        Path(work, "model.dat").write_bytes(
            struct.pack("ii", len(surfaces), len(boxes) // 40)
            + b"".join(surfaces)
            + boxes
        )
        out = subprocess.check_output(
            [native("view"), *map(str, args), "--pick"],
            cwd=work,
            env=dict(os.environ, OMP_NUM_THREADS="8"),
        )
    n = res**2
    if len(out) != 32 * n:
        raise ValueError("Incompatible renderer. Rebuild the native view binary.")
    details = np.frombuffer(out, "<i4,<f4,u1,u1,u1,u1", n, n * 20).reshape(res, res)
    colors = np.frombuffer(out, "f", 3 * n).reshape(res, res, 3)
    pic = np.clip(colors / (1 + np.maximum(colors - 0.72, 0) * 0.8), 0, 1) ** 0.484
    Image.fromarray((pic * 255).astype("uint8")).save(target)
    hits = np.frombuffer(out, "i", n, n * 12).reshape(res, res)
    dep = np.frombuffer(out, "f", n, n * 16).reshape(res, res)
    labels = list(dict.fromkeys(names))
    indices = {k: i for i, k in enumerate(labels)}
    obj = np.array([indices[k] for k in names])
    palette = np.array(
        [list(hashlib.sha256(label.encode()).digest()[:3]) for label in labels],
        dtype="uint8",
    )
    mask = palette[obj[hits]]
    mask[hits < 0] = 0
    Image.fromarray(mask).save(target.with_suffix(".mask.png"))
    np.savez_compressed(
        target.with_suffix(".npz"),
        coords=coords,
        hits=hits,
        depth=dep,
        surfaces=details,
        obj=obj,
        labels=labels,
    )
    regions = sorted({(int(x)//16,int(z)//16) for x,_,z in np.array(coords)[np.unique(hits[hits>=0])]})
    meta = dict(
        pick_version=2,
        projection="perspective" if eye is not None else "orthographic",
        visible_chunks_xz=regions,
        lighting="night" if night else "day",
        hashes={suffix:hashlib.sha256(target.with_suffix(suffix).read_bytes()).hexdigest()
                for suffix in (".png",".mask.png",".npz")},
        level=level,night=night,eye=eye,fov=fov,approximate=sorted(models.approx),view=str(target),
        az=az,
        el=el,
        res=res,
        samples=samples,
        clip=clip,
        missing=sorted(missing),
        parts=labels,
    )
    target.with_suffix(".json").write_text(json.dumps(meta))
    return meta


FACES = ("west", "east", "down", "up", "north", "south")


def pixel(image, x, y):
    """The centre ray selects the front surface, even at a transparent texel."""
    with np.load(Path(image).with_suffix(".npz")) as f:
        hits = f["hits"]
        if not (0 <= x < hits.shape[1] and 0 <= y < hits.shape[0]):
            raise ValueError("Pixel outside image")
        i = hits[y, x]
        if i < 0:
            return None
        if "surfaces" not in f:
            raise ValueError("Legacy pixel map. Render this revision again.")
        coords, labels, objects = f["coords"], f["labels"], f["obj"]
        def point(index, distance, face):
            if not (0 < face <= 6):
                raise ValueError("Invalid surface")
            return dict(xyz=coords[index].tolist(), component=str(labels[objects[index]]),
                        distance=float(distance), face=FACES[face-1])

        other, depth, face, alpha, back, layers = f["surfaces"][y, x].tolist()
        result = point(i, f["depth"][y, x], face)
        result.update(alpha=alpha, transparent_layers=layers, occludes=not layers)
        if layers:
            result["behind"] = (point(other, depth, back) if other >= 0 else
                                {"background": True} if other == -1 else {"truncated": True})
        return result
