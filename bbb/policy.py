"""An operator sets policy outside projects. No MCP method grants approval."""

import json
import re
from pathlib import Path


def local_folder(cfg):
    folder = Path(cfg["folder"]).resolve(strict=True)
    if not folder.is_dir() or folder.stat().st_mode & 0o022:
        raise PermissionError("Use a private local directory")
    mounts = Path("/proc/self/mountinfo")
    if not mounts.exists():
        raise PermissionError("Unable to verify local filesystem")
    matches = []
    for line in mounts.read_text().splitlines():
        head, tail = line.split(" - ", 1)
        mount = Path(head.split()[4].replace("\\040", " "))
        if folder.is_relative_to(mount):
            matches.append((len(mount.parts), tail.split()[0]))
    if not matches or max(matches)[1] not in {
        "ext4",
        "ext3",
        "ext2",
        "btrfs",
        "xfs",
        "tmpfs",
        "overlay",
        "zfs",
        "f2fs",
    }:
        raise PermissionError("Local filesystem required")
    if cfg["mode"] == "observe" and not re.fullmatch(
        r"(127\.0\.0\.1|localhost)(:[0-9]{1,5})?", cfg["server"]
    ):
        raise PermissionError("Observer requires loopback")
    return folder


def config(p):
    path = p.dir.parent.parent / "policies" / (p.name + ".json")
    if not path.exists():
        return {"mode": "legacy"}
    value = json.loads(path.read_text())
    if value.get("mode") not in ("auto", "review"):
        raise PermissionError("Unknown project policy")
    return value


def verify(p, r, variant=None, preview=None):
    rules = config(p)
    if rules["mode"] == "legacy":
        if not p.approved(r):
            raise PermissionError("Validated and reviewed version required")
        return
    if r != p.revision()[0]:
        raise PermissionError("STALE_REVISION")
    if not variant:
        raise PermissionError("No target variant")
    if not p.check(r)["passed"]:
        raise PermissionError("Invalid geometry")
    ok = False
    for record in p.all(
        "select kind,data from evidence where rev=? and kind in ('verified','blocked','recheck') order by rowid desc",
        r,
    ):
        info = json.loads(record["data"])
        if not info.get("variant"):
            if record["kind"] == "blocked":
                break
            continue
        source = p.row("select manifest from variants where id=?", info["variant"])
        if (
            not source
            or json.loads(source["manifest"]).get("sha256") != variant["sha256"]
        ):
            continue
        ok = (
            record["kind"] != "blocked"
            and info["passed"]
            and not info["differences"]
            and bool(info["routes"])
            and all(v["passed"] for v in info["routes"].values())
        )
        break
    if not ok:
        raise PermissionError("MATCHING_LAB_TEST_REQUIRED")
    if (
        preview
        and rules["mode"] == "review"
        and preview not in rules.get("approved", [])
    ):
        raise PermissionError("HUMAN_APPROVAL_PENDING " + preview)
