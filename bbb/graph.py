"""Additive revision index. No rewriting of legacy revisions or receipts."""

import hashlib, json
from . import codec
from .store import pack


def digest(value):
    return hashlib.sha256(pack(value).encode()).hexdigest()


def index(spec, previous=None):
    nodes = {}
    for obj in spec["parts"] + spec.get("manual", []):
        key = obj["id"]
        if key in nodes:
            raise ValueError("duplicate component " + key)
        deps = list(obj.get("uses", []))
        if obj.get("attached_to"):
            deps.append(obj["attached_to"])
        nodes[key] = dict(
            hash=digest(obj),
            depends=deps,
            kind=obj["kind"],
            at=obj.get("at", [0, 0, 0]),
        )
    done = set()

    def visit(k, path):
        if k in done:
            return
        if k not in nodes or k in path or len(path) > 128:
            raise ValueError("Invalid dependency " + k)
        for dep in nodes[k]["depends"]:
            visit(dep, path | {k})
        done.add(k)

    for k in nodes:
        visit(k, set())
    old = (previous or {}).get("nodes", {})
    dirty = {k for k in set(nodes) | set(old) if nodes.get(k) != old.get(k)}
    while True:
        more = {k for k, v in nodes.items() if dirty.intersection(v["depends"])}
        if more <= dirty:
            break
        dirty.update(more)
    return dict(
        schema=1,
        nodes=nodes,
        dirty=sorted(dirty),
        source=digest(spec),
        origin=spec["origin"],
        size=spec["size"],
    )


def migrate_copy(source, destination):
    """Offline copy into a previously unused project. Never change the source DB."""
    import shutil, tempfile, sqlite3

    source = source.resolve(strict=True)
    dest = destination.resolve()
    if dest.exists() or dest.is_relative_to(source):
        raise FileExistsError(dest)
    if not (source / "project.db").is_file():
        raise ValueError("Missing project")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as root:
        folder = dest.__class__(root) / "project"
        shutil.copytree(source, folder)
        with sqlite3.connect(folder / "project.db") as db:
            if db.execute("pragma integrity_check").fetchone()[0] != "ok":
                raise ValueError("Damaged source")
            for rid, parent, data in db.execute(
                "select id,parent,spec from rev order by id"
            ):
                spec = json.loads(data)
                out = folder / "revisions" / str(rid)
                prev = out.parent / str(parent) / "graph.json"
                graph = index(
                    spec, json.loads(prev.read_bytes()) if prev.exists() else None
                )
                codec.atomic(out / "graph.json", pack(graph).encode())
        db.close()
        folder.rename(dest)
    return str(dest)
