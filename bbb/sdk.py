"""Script API, also available as the pre-bound 'scene' in an isolated run."""

import math, random


class Scene:
    def __init__(self, params, seed):
        self.params = params
        self.random = random.Random(seed)
        self.drawing = dict(seed=seed, parts=[], routes={}, rooms=[], clear=[])

    def bounds(self, origin, size):
        self.drawing.update(origin=origin, size=size)

    def part(self, name, at=(0, 0, 0), uses=(), rotation=0):
        self.ops = []
        self.drawing["parts"].append(
            dict(
                id=name,
                kind="native",
                ops=self.ops,
                at=at,
                uses=uses,
                rotation=rotation,
            )
        )

    def box(self, a, b, material, mode="replace"):
        self.ops.append(
            [{"replace": 0, "paint": 2, "empty": 3}[mode], *a, *b, material, 0]
        )

    def block(self, x, y, z, material):
        self.box((x, y, z), (x, y, z), material)

    def cut(self, a, b):
        self.box(a, b, "air")

    def revolve(self, x, z, profile, material, wall=0):
        for (r, y), (s, b) in zip(profile, profile[1:]):
            self.ops.append([1, x, y, z, r, b, s, material, wall])

    def extrude(self, polygon, y, height, material):
        for z in range(min(p[1] for p in polygon), max(p[1] for p in polygon) + 1):
            xs = sorted(
                x + (z - a) * (u - x) / (b - a)
                for (x, a), (u, b) in zip(polygon, polygon[1:] + polygon[:1])
                if min(a, b) <= z < max(a, b)
            )
            for x, u in zip(xs[::2], xs[1::2]):
                if math.ceil(x) <= math.floor(u):
                    self.box(
                        (math.ceil(x), y, z),
                        (math.floor(u), y + height - 1, z),
                        material,
                    )

    def sweep(self, points, material, width=0, height=1):
        for p, q in zip(points, points[1:]):
            steps = max(1, *[abs(i - j) for i, j in zip(p, q)])
            for step in range(steps + 1):
                x, y, z = (round(i + (j - i) * step / steps) for i, j in zip(p, q))
                self.box(
                    (x - width, y, z - width),
                    (x + width, y + height - 1, z + width),
                    material,
                )

    def bezier(self, points, material, width=0, height=1, samples=64):
        path = []
        for i in range(samples + 1):
            arr = points
            while len(arr) > 1:
                arr = [
                    tuple(x + (y - x) * i / samples for x, y in zip(p, q))
                    for p, q in zip(arr, arr[1:])
                ]
            path.append(tuple(map(round, arr[0])))
        self.sweep(path, material, width, height)

    def route(self, name, start, end):
        self.drawing["routes"][name] = [start, end]

    def room(self, name, part, bounds):
        self.drawing["rooms"].append(dict(id=name, part=part, bounds=bounds))
