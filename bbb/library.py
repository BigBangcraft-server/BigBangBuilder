"""Content-addressed local catalogue. Loading an entry never executes its source."""

import json
from collections import Counter
from . import codec, graph, spatial
from .store import valid, pack


def learn(p, r, name, author, license, origin, notes):
    if not all(s.strip() for s in (name, author, license, origin, notes)):
        raise ValueError("Provenance required")
    r, s = p.revision(r)
    source = s["script"]["source"]
    if s["script"].get("detached"):
        raise ValueError("Unreconciled manual generator changes")
    data = p.dir / "scripts" / valid(source)
    from .store import hash_file

    if hash_file(data) != source:
        raise ValueError("Invalid script hash")
    root = p.dir.parent.parent / "library"
    item = dict(
        name=valid(name),
        author=author,
        license=license,
        origin=origin,
        notes=notes,
        project=p.name,
        revision=r,
        script=s["script"],
        seed=s["seed"],
        size=s["size"],
    )
    identity = graph.digest(item)
    codec.atomic(root / "sources" / source, data.read_bytes())
    codec.atomic(root / "entries" / identity, pack(item).encode())
    return dict(entry=identity)


def browse(p, cursor):
    root = p.dir.parent.parent / "library"
    entries = sorted((root / "entries").glob("*"))
    return spatial.page(
        (
            dict(entry=f.name, **json.loads(f.read_bytes()))
            for f in entries
            if len(f.name) == 64
        ),
        [f.name for f in entries],
        cursor,
        20,
    )


def measure(p, asset):
    data, origin, size = codec.load(p.asset(asset))
    columns = Counter((x, z) for x, y, z in data)
    return dict(
        blocks=len(data),
        origin=origin,
        size=size,
        footprint=len(columns),
        palette=Counter(data.values()).most_common(20),
        density=round(len(data) / codec.length(size), 4),
        width_height=round(size[0] / size[1], 3),
    )


def reuse(p, entry, params):
    from . import procedural
    from .store import hash_file

    root = p.dir.parent.parent / "library"
    item = json.loads((root / "entries" / valid(entry)).read_bytes())
    if graph.digest(item) != entry:
        raise ValueError("Changed entry")
    source = root / "sources" / valid(item["script"]["source"])
    if hash_file(source) != source.name:
        raise ValueError("Changed source")
    return procedural.register(
        p, source.read_text(), {**item["script"]["params"], **params}, item["seed"]
    )
