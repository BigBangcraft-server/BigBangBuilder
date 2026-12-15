"""Resolve local vanilla blockstate variants and cuboid models. Report fallbacks."""

import json
from functools import lru_cache


class Models:
    def __init__(self, archives):
        self.files = {
            p: z
            for z in archives
            for p in z.namelist()
            if p.startswith("assets/minecraft/")
        }
        self.approx = set()
        self.get = lru_cache(None)(self.get)
        self.parts = lru_cache(None)(self.parts)

    def get(self, name):
        path = "assets/minecraft/" + name + ".json"
        src = self.files[path]
        if src.getinfo(path).file_size > 2**20:
            raise ValueError("Model exceeds 1 MiB")
        return json.loads(src.read(path))

    def parts(self, n, k):
        try:
            variants = self.get("blockstates/" + n)["variants"]
            props = dict(
                p.split("=") for p in k.partition("[")[2].rstrip("]").split(",") if p
            )
            defaults = dict(
                facing="north",
                half="bottom",
                shape="straight",
                type="bottom",
                axis="y",
                hanging="false",
                open="false",
                snowy="false",
                lit="false",
                powered="false",
                waterlogged="false",
            )
            key = next(
                key
                for key in variants
                if all(
                    props.get(a, defaults.get(a)) == b
                    for a, b in (p.split("=") for p in key.split(",") if p)
                )
            )
            variant = variants[key]
            if isinstance(variant, list):
                variant = variant[0]
            name = variant["model"]
            textures = {}
            elements = None
            for depth in range(16):
                data = self.get("models/" + name.removeprefix("minecraft:"))
                textures = {**data.get("textures", {}), **textures}
                if elements is None:
                    elements = data.get("elements")
                if "parent" not in data:
                    break
                name = data["parent"]
            if not elements or len(elements) > 128:
                raise KeyError()

            def resolve(ref):
                for _ in range(12):
                    if not ref.startswith("#"):
                        return ref.split("/")[-1]
                    ref = textures[ref[1:]]
                raise KeyError()

            parts = []
            for obj in elements:
                if "rotation" in obj:
                    raise KeyError()
                a, b = obj["from"], obj["to"]

                def rotate(p):
                    x, y, z = p
                    for _ in range(variant.get("x", 0) // 90):
                        y, z = z, 16 - y
                    for _ in range(variant.get("y", 0) // 90):
                        x, z = 16 - z, x
                    return x, y, z

                u, v = rotate(a), rotate(b)
                box = (*map(min, u, v), *map(max, u, v))
                if any(box[t] >= box[t + 3] for t in range(3)):
                    continue
                faces = obj["faces"]
                side = next(
                    (
                        faces[t]
                        for t in ["north", "east", "west", "south"]
                        if t in faces
                    ),
                    next(iter(faces.values())),
                )
                top = faces.get("up", side)
                parts.append((resolve(side["texture"]), box, resolve(top["texture"])))
            if not parts:
                raise KeyError()
            return parts
        except (KeyError, StopIteration, ValueError, IndexError, TypeError):
            self.approx.add(n)
            return []
