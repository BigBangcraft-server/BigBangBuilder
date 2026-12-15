"""Immutable revision graph, evidence and resumable work queue."""

from . import locking as fcntl
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import zlib
from pathlib import Path

from . import codec, design, render, world

HOME = Path(os.environ.get("BBB_HOME", world.ROOT / "local/projects")).resolve()


def pack(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def valid(name):
    if not re.fullmatch("[A-Za-z0-9_-]{1,90}", name):
        raise ValueError("Use a simple name")
    return name


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def migrate(db, folder):
    """Only add schema objects after a consistent, restorable SQLite snapshot."""
    with (folder / "schema.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 2:
            return
        if version != 0:
            raise RuntimeError("Unsupported project schema")
        backup = folder / "pre-v2.sqlite"
        if not backup.exists():
            tmp = folder / "pre-v2.sqlite.partial"
            with sqlite3.connect(tmp) as dest:
                db.backup(dest)
                if dest.execute("pragma integrity_check").fetchone()[0] != "ok":
                    raise RuntimeError("Backup integrity check failed")
            dest.close()
            tmp.replace(backup)
        db.executescript("""
        BEGIN IMMEDIATE;
        ALTER TABLE jobs ADD COLUMN client TEXT NOT NULL DEFAULT 'legacy';
        CREATE TABLE variants(id TEXT PRIMARY KEY,rev INTEGER,destination TEXT,manifest TEXT);
        PRAGMA user_version=2;
        COMMIT;
        """)


class Project:
    def __init__(self, name):
        self.client = valid(os.environ.get("BBB_CLIENT", "local"))
        self.name = valid(name)
        self.dir = HOME / name
        self.dir.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.dir / "project.db", timeout=20)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
  PRAGMA journal_mode=WAL;
  CREATE TABLE IF NOT EXISTS rev(id INTEGER PRIMARY KEY,parent INTEGER,spec TEXT,key TEXT UNIQUE,hash TEXT);
  CREATE TABLE IF NOT EXISTS asset(hash TEXT PRIMARY KEY,kind TEXT,label TEXT);
  CREATE TABLE IF NOT EXISTS evidence(rev INTEGER,kind TEXT,data TEXT,at REAL);
  CREATE TABLE IF NOT EXISTS review(id INTEGER PRIMARY KEY,rev INTEGER,scope TEXT,better INTEGER,passed INTEGER,note TEXT,streak INTEGER,winner INTEGER,request TEXT UNIQUE);
  CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,rev INTEGER,action TEXT,args TEXT,state TEXT,result TEXT,attempt INTEGER DEFAULT 0);
  """)

        migrate(self.db, self.dir)

    def row(self, sql, *args):
        row = self.db.execute(sql, args).fetchone()
        return dict(row) if row else {}

    def all(self, sql, *args):
        return [dict(r) for r in self.db.execute(sql, args)]

    def revision(self, r=0):
        row = (
            self.row("select * from rev where id=?", r)
            if r
            else self.row("select * from rev order by id desc limit 1")
        )
        if not row:
            raise KeyError("Missing revision")
        return row["id"], json.loads(row["spec"])

    def status(self):
        return dict(
            project=self.name,
            latest=self.row("select id,parent,hash from rev order by id desc limit 1"),
            assets=self.all("select * from asset limit 30"),
            reviews=self.all("select * from review order by id desc limit 12"),
            evidence=self.all(
                "select rev,kind,at from evidence order by at desc limit 12"
            ),
        )

    def add(self, path, label):
        path = Path(path).expanduser().resolve(strict=True)
        if path.stat().st_size > 64 * 1024**2:
            raise ValueError("Asset too large")
        if path.suffix == ".schem":
            codec.load(path)
            kind = "schem"
        else:
            from PIL import Image

            with Image.open(path) as img:
                if img.format not in ["PNG", "JPEG", "WEBP"]:
                    raise ValueError("Use PNG, JPEG or WebP")
                img.verify()
            kind = "reference"
        key = hash_file(path)
        codec.atomic(self.dir / "assets" / key, path.read_bytes())
        with self.db:
            self.db.execute(
                "insert or ignore into asset values (?,?,?)", (key, kind, label)
            )
        return key

    def asset(self, key):
        path = self.dir / "assets" / valid(key)
        if hash_file(path) != key:
            raise ValueError("Corrupt asset")
        return path

    def path(self, r):
        return self.dir / "revisions" / str(int(r))

    def save(self, parent, spec, key):
        valid(key)
        with self.db:
            self.db.execute("begin immediate")
            seen = self.row("select * from rev where key=?", key)
            if seen:
                if seen["spec"] != pack(spec) or seen["parent"] != parent:
                    raise ValueError("Request key reused")
                return seen["id"]
            if parent != self.row("select max(id) as n from rev")["n"] and not (
                parent == 0 and not self.row("select * from rev limit 1")
            ):
                raise ValueError("REVISION_CONFLICT")
            if not all(k in spec for k in ("parts", "origin", "size")):
                raise ValueError("Provide parts, origin and size")
            codec.length(spec["size"])
            from .graph import index
            prev = self.path(parent) / "graph.json"
            graph = index(spec,json.loads(prev.read_bytes()) if prev.exists() else None)
            rid = self.db.execute(
                "insert into rev(parent,spec,key) values (?,?,?)",
                (parent, pack(spec), key),
            ).lastrowid
            if parent:
                from .inspection import unresolved

                # Commit the snapshot with the revision. Never transfer a pass or
                # an old camera, and never mutate earlier review records.
                self.db.executemany(
                    "insert into evidence values (?,'inherited_block',?,?)",
                    ((rid, pack(item), time.time()) for item in unresolved(self, parent, spec, graph)),
                )
            codec.atomic(self.path(rid) / "design.json", pack(spec).encode())
            codec.atomic(self.path(rid) / "graph.json",pack(graph).encode())
            return rid

    def edit(self, rev, part, key, manual=False):
        _, spec = self.revision(rev)
        parts = spec.setdefault("manual" if manual else "parts", [])
        for i, c in enumerate(parts):
            if c["id"] == part["id"]:
                if part.get("delete"):
                    parts.pop(i)
                else:
                    parts[i] = {**c, **part}
                break
        else:
            parts.append(part)
        if "terrain" in spec:
            raise ValueError("Re-adapt the original source after changing its geometry")
        if not manual:
            if spec.get("script"):spec["script"]["detached"]=True
            from .edits import rebase

            rebase(spec, self.asset, self, rev)
        return self.save(rev, spec, key)

    def record(self, r, k, result):
        with self.db:
            self.db.execute(
                "insert into evidence values (?,?,?,?)",
                (r, k, pack(result), time.time()),
            )
        return result

    def build(self, rev):
        r, s = self.revision(rev)
        if "district_plan" in s:
            raise ValueError("Use job_submit with action districts")
        from .incremental import Geometry

        geometry = Geometry(self, r, s)
        model = design.compile_model(s, self.asset, geometry)
        folder = self.path(r)
        file = folder / "build.schem"
        codec.dump(file, model.blocks, s["origin"], s["size"], preserve=True)
        labels = list(dict.fromkeys(model.owners.values()))
        ids = {k: i for i, k in enumerate(labels)}
        codec.immutable(
            folder / "owners.z",
            zlib.compress(
                pack([labels, [[*p, ids[m]] for p, m in model.owners.items()]]).encode()
            ),
        )
        data = dict(
            revision=r,
            file=str(file),
            blocks=len(model.blocks),
            sectors=len(model.sectors),
            geometry=geometry.save(folder, s),
            palette=len(set(model.blocks.values())),
            components=labels[:80],
            sha256=hash_file(file),
            readback=True,
        )
        codec.atomic(folder / "manifest.json", pack(data).encode())
        with self.db:
            self.db.execute("update rev set hash=? where id=?", (data["sha256"], r))
        return self.record(r, "build", data)

    def file(self, r):
        p = self.path(r) / "build.schem"
        if hash_file(p) != self.row("select hash from rev where id=?", int(r))["hash"]:
            raise ValueError("Unverified schematic")
        return p

    def owners(self, r):
        labels, rows = json.loads(
            zlib.decompress((self.path(r) / "owners.z").read_bytes())
        )
        return {(x, y, z): labels[i] for x, y, z, i in rows}

    def view(self, r, **options):
        r, spec = self.revision(r)
        source = self.file(r)
        signature = dict(project=self.name, revision=r, variant="base",
                         schematic=hash_file(source), owners=hash_file(self.path(r) / "owners.z"),
                         design=world.digest(pack(spec).encode()), resources=render.resources())
        label = world.digest(pack([2, signature, options]).encode())[:20]
        target = self.path(r) / (label + ".png")
        result = render.view(source, target, self.owners(r), **options)
        receipt = dict(result, id=label, **signature)
        codec.atomic(target.with_suffix(".json"), pack(receipt).encode())
        return self.record(r, "view", receipt)

    def check(self, r):
        _, s = self.revision(r)
        data, o, size = codec.load(self.file(r))
        paths = {}
        issues = []
        for key, (a, b) in s.get("routes", {}).items():
            path = design.route(data, a, b)
            paths[key] = path
            if not path:
                issues.append("no route " + key)
        for zone in s.get("clear", []):
            if any(p in data for p in design.points(*zone)):
                issues.append("blocked " + str(zone))
        codec.atomic(self.path(r) / "paths.json", pack(paths).encode())
        return self.record(
            r,
            "geometry",
            dict(
                passed=not issues,
                issues=issues,
                routes={k: len(v) for k, v in paths.items()},
                size=size,
                origin=o,
            ),
        )

    def latest_test(self, r):
        return self.row(
            "select kind,data from evidence where rev=? and kind in ('verified','blocked') order by rowid desc limit 1",
            r,
        )

    def approved(self, r):
        from .inspection import coverage

        return (
            self.latest_test(r).get("kind") == "verified"
            and self.row(
                "select winner from review where scope='release' order by id desc limit 1"
            ).get("winner")
            == r
            and coverage(self, r)["complete"]
        )

    def review(self, r, scope, better, passed, note, key):
        self.file(r)
        if not note.strip():
            raise ValueError("Justify with evidence")
        if passed:
            if not self.check(r)["passed"]:
                raise ValueError("Geometry failed")
            if not self.row("select * from evidence where rev=? and kind='view'", r):
                raise ValueError("Visual inspection missing")
            ok = self.latest_test(r).get("kind") == "verified"
            if not ok:
                raise ValueError("Studio validation pending")
            if scope == "release":
                from .inspection import coverage

                if not coverage(self, r)["complete"]:
                    raise ValueError("Coverage incomplete")
        with self.db:
            self.db.execute("begin immediate")
            old = self.row("select * from review where request=?", key)
            if old:
                if (
                    old["rev"],
                    old["scope"],
                    old["better"],
                    old["passed"],
                    old["note"],
                ) != (r, scope, better, passed, note):
                    raise ValueError("Request key reused")
                return old
            last = self.row(
                "select * from review where scope=? order by id desc limit 1", scope
            )
            if last.get("streak", 0) >= 3:
                raise ValueError("Review ended. Start a new scope for further work.")
            win = last.get("winner")
            changed = passed and (better or not win)
            wins = r if changed else win
            streak = 0 if changed else last.get("streak", 0) + 1
            self.db.execute(
                "insert into review(rev,scope,better,passed,note,streak,winner,request) values (?,?,?,?,?,?,?,?)",
                (r, scope, better, passed, note, streak, wins, key),
            )
            return self.row("select * from review where request=?", key)

    def enqueue(self, r, action, args, key):
        self.revision(r)
        valid(key)
        if action not in ["build", "view", "check", "validate", "lab", "districts"]:
            raise ValueError(action)
        if action == "lab":
            args = dict(args)
            args["trial"] = valid(args.get("trial") or key)
        with self.db:
            self.db.execute(
                "insert or ignore into jobs(id,rev,action,args,state,client) values (?,?,?,?,?,?)",
                (key, r, action, pack(args), "queued", self.client),
            )
        row = self.row("select * from jobs where id=?", key)
        if row["client"] != self.client:
            raise ValueError("Key unavailable")
        if (r, action, pack(args)) != (row["rev"], row["action"], row["args"]):
            raise ValueError("Key used")
        if row["state"] == "queued":
            self.spawn(key)
        return row

    def spawn(self, key):
        with (self.dir / "worker.log").open("a") as log:
            subprocess.Popen(
                [sys.executable, "-m", "bbb.store", self.name, key],
                cwd=world.ROOT,
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
            )

    def job(self, key, op):
        if not self.row(
            "select id from jobs where id=? and client=?", key, self.client
        ):
            raise KeyError("Unknown private job")
        with self.db:
            if op == "cancel":
                self.db.execute(
                    "update jobs set state='cancelled',attempt=attempt+1 where id=? and state in ('queued','running')",
                    (key,),
                )
            if op == "resume":
                self.db.execute(
                    "update jobs set state='queued',attempt=attempt+1 where id=? and state!='done'",
                    (key,),
                )
        if op == "resume":
            self.spawn(key)
        job = self.row("select * from jobs where id=?", key)
        if job.get("action") == "districts":
            progress = self.path(job["rev"]) / "districts/progress.json"
            if progress.exists(): job["progress"] = json.loads(progress.read_bytes())
        if job.get("action") == "lab":
            trial = json.loads(job["args"]).get("trial", key)
            if trial:
                path = self.path(job["rev"]) / "labs" / valid(trial) / "report.json"
                if path.exists():
                    data = json.loads(path.read_text())
                    job["progress"] = dict(
                        trial=trial,
                        completed=len(data["routes"]),
                        total=len(self.revision(job["rev"])[1].get("routes", {})),
                    )
        return job

    def work(self, key):
        with self.db:
            if not self.db.execute(
                "update jobs set state='running' where id=? and state='queued' and client=?",
                (key, self.client),
            ).rowcount:
                return
            j = self.job(key, "status")
        try:
            from .operations import lab_test, validate
            from . import city

            def checkpoint():
                current = self.job(key, "status")
                if current["state"] != "running" or j["attempt"] != current["attempt"]:
                    raise RuntimeError("Validation cancelled or superseded")

            data = {
                "validate": lambda r, **kw: validate(
                    self, r, checkpoint=checkpoint, **kw
                ),
                "districts": lambda r: city.compile_city(self,r,checkpoint),
                "lab": lambda r, **kw: lab_test(self, r, checkpoint=checkpoint, **kw),
                "build": self.build,
                "check": self.check,
                "view": self.view,
            }[j["action"]](j["rev"], **json.loads(j["args"]))
            state = "done"
        except Exception as e:
            data = {"error": str(e)}
            state = "failed"
        with self.db:
            self.db.execute(
                "update jobs set state=?,result=? where id=? and attempt=? and state='running'",
                (state, pack(data), key, j["attempt"]),
            )


if __name__ == "__main__":
    Project(sys.argv[1]).work(sys.argv[2])
