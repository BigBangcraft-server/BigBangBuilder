"""Persistent component geometry. Replay the ordered writes, including air and overlaps."""

import json
import zlib
from . import codec, graph, world
from .store import pack

VERSION = 1
MAX_WRITES = 100000
MAX_BYTES = 16 * 1024 * 1024


def stream(path, digest):
    data = path.read_bytes()
    if len(data) > MAX_BYTES or world.digest(data) != digest:
        raise ValueError("Stale geometry")
    decoder = zlib.decompressobj()
    raw = decoder.decompress(data, MAX_BYTES)
    if not decoder.eof or decoder.unused_data:
        raise ValueError("Invalid geometry")
    return json.loads(raw)


class Geometry:
    def __init__(self, p, r, spec, *, parent=None):
        self.root = p.dir / "geometry"
        self.old = {}
        self.nodes = {}
        self.reused = 0
        self.affected = set()
        self.parent = (
            p.row("select parent from rev where id=?", r)["parent"]
            if parent is None
            else parent
        )
        current = graph.index(spec)
        self.dirty = set(current["nodes"])
        if not self.parent:
            return
        previous = p.revision(self.parent)[1]
        if any(previous.get(k) != spec.get(k) for k in ["size", "origin", "seed"]):
            return
        data = p.row(
            "select data from evidence where rev=? and kind='build' order by rowid desc limit 1",
            self.parent,
        )
        if not data:
            return
        try:
            digest = json.loads(data["data"])["geometry"]["index"]
            raw = (p.path(self.parent) / "geometry.json").read_bytes()
            if world.digest(raw) != digest:
                return
            old = json.loads(raw)
            before = graph.index(previous)
            if old["schema"] != VERSION or old["source"] != before["source"]:
                return
            a = list(before["nodes"])
            b = list(current["nodes"])
            if [v for v in a if v in current["nodes"]] != [
                v for v in b if v in before["nodes"]
            ]:
                return
            self.old = old["nodes"]
            self.dirty = set(graph.index(spec, before)["dirty"])
            for name in self.dirty:
                self.affected.update(
                    map(tuple, self.old.get(name, {}).get("sectors", []))
                )
        except (OSError, ValueError, KeyError, TypeError):
            self.old = {}
            self.dirty = set(current["nodes"])

    def emit(self, model, c, generate):
        name = c["id"]
        prior = self.old.get(name, {})
        if name not in self.dirty and prior.get("digest") and c["kind"] != "import":
            try:
                writes = stream(self.root / prior["digest"], prior["digest"])
            except (OSError, ValueError, zlib.error):
                pass
            else:
                for x, y, z, v, label in writes:
                    model.put((x, y, z), v, label)
                self.reused += 1
                self.nodes[name] = prior
                return
        rows = []
        sectors = set()

        def record(pos, state, owner):
            sectors.add(tuple(x // 16 for x in pos))
            if len(rows) <= MAX_WRITES and c["kind"] != "import":
                rows.append((*pos, state, owner))
            model.put(pos, state, owner)

        generate(record)
        digest = None
        if len(rows) <= MAX_WRITES and c["kind"] != "import":
            raw = pack(rows).encode()
            if len(raw) < MAX_BYTES:
                blob = zlib.compress(raw, 2)
                digest = world.digest(blob)
                codec.atomic(self.root / digest, blob)
        self.nodes[name] = dict(digest=digest, sectors=sorted(sectors))
        self.affected.update(sectors)

    def save(self, folder, spec):
        raw = pack(
            dict(
                schema=VERSION,
                nodes=self.nodes,
                source=graph.digest(spec),
                invalidated=sorted(self.affected),
            )
        ).encode()
        codec.atomic(folder / "geometry.json", raw)
        return dict(
            index=world.digest(raw),
            parent=self.parent,
            reused=self.reused,
            generated=len(self.nodes) - self.reused,
            invalidated_sectors=len(self.affected),
            dirty=sorted(self.dirty)[:80],
        )
