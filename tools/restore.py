"""Restore a v1 project into an unoccupied directory without rewriting the source."""

import shutil
import sqlite3
import sys
from pathlib import Path

source, destination = map(Path, sys.argv[1:])
backup = source / "pre-v2.sqlite"
if destination.resolve().is_relative_to(source.resolve()):
    raise ValueError("Use another location")
with sqlite3.connect(backup.resolve().as_uri() + "?mode=ro", uri=True) as db:
    if (
        db.execute("pragma integrity_check").fetchone()[0] != "ok"
        or db.execute("pragma user_version").fetchone()[0] != 0
    ):
        raise ValueError("Not a valid v1 backup")
    destination.mkdir()
    shutil.copy2(backup, destination / "project.db")
    for (r,) in db.execute("select id from rev"):
        path = Path("revisions") / str(r)
        shutil.copytree(source / path, destination / path)
    if (source / "assets").exists():
        shutil.copytree(source / "assets", destination / "assets")
