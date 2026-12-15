"""Exercise project policy against a dedicated localhost Paper lab in disposable storage."""

import json
import shutil
import sys
import tempfile
from pathlib import Path

from bbb import operations as ops
from bbb import store, studio


def blocked(p, key):
    try:
        ops.apply(p, key)
    except PermissionError as e:
        assert "HUMAN_APPROVAL_PENDING" in str(e)
        return
    raise AssertionError("Unapproved preview executed")


def run(spool, source):
    lab = studio.Lab(spool)
    if not lab.w.cap.get("lab"):
        raise PermissionError("Requires paper-lab")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        ops.HOME = store.HOME = root / "projects"
        shutil.copytree(source, ops.HOME / "Prefeitura")
        (root / "destinations.json").write_text(
            json.dumps(
                dict(
                    target=dict(
                        server=lab.w.id, mode="paper", folder=str(lab.root.resolve())
                    )
                )
            )
        )
        cfg = root / "policies" / "Prefeitura.json"
        cfg.parent.mkdir()
        cfg.write_text('{"mode":"review"}')
        p = store.Project("Prefeitura")
        anchor = [-60, 46, -65]
        a = ops.preview(p, 2, "target", anchor)
        assert a["conflicts"] == 0
        blocked(p, a["preview"])
        blocked(store.Project("Prefeitura"), a["preview"])
        cfg.write_text('{"mode":"auto"}')
        b = ops.preview(p, 2, "target", anchor)
        result = ops.apply(p, b["preview"])
        assert ops.apply(p, b["preview"])["already_applied"]
        undo = ops.reverse(p, b["preview"])
        assert undo["protected"] == 0
        ops.apply(p, undo["preview"])
        print(
            json.dumps(
                dict(
                    pending_blocked=True,
                    reopened_blocked=True,
                    auto=result,
                    undo=undo["blocks"],
                )
            )
        )


if __name__ == "__main__":
    run(*sys.argv[1:])
