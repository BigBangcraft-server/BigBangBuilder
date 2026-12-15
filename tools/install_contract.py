"""Exercise installation and three stdio profiles in a temporary path. No game process."""

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from pathlib import Path
from uuid import uuid4

BASE = Path(__file__).resolve().parents[1]


def audit_package(archive, digest):
    """Bind a host test to every byte of a release, including its verifier."""
    if hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
        raise ValueError("Unexpected archive digest")
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        manifests = [n for n in names if n.endswith("/MANIFEST.json")]
        if len(manifests) != 1 or len(names) != len(set(names)):
            raise ValueError("Duplicate package entry or invalid manifest")
        root = manifests[0].removesuffix("MANIFEST.json")
        data = json.loads(z.read(manifests[0]))
        if data["native"] != [platform.system(), platform.machine()]:
            raise ValueError(
                "Package must match host. Refusing to test a fallback rebuild."
            )
        checks = data["sha256"]
        if set(names) != {root + key for key in checks} | set(manifests):
            raise ValueError("Package inventory mismatch")
        for name, expected in checks.items():
            if hashlib.sha256(z.read(root + name)).hexdigest() != expected:
                raise ValueError("Content mismatch: " + name)
        for name in (
            "bbbctl.py",
            "tools/install_contract.py",
            "tools/mcp_contract.py",
            "tools/native_contract.py",
        ):
            if (
                checks.get(name)
                != hashlib.sha256((BASE / name).read_bytes()).hexdigest()
            ):
                raise ValueError("Use the verifier from the same release: " + name)
        return {
            "version": data["version"],
            "members": len(checks),
            "manifest_sha256": hashlib.sha256(z.read(manifests[0])).hexdigest(),
        }


def candidate(binary, archive, tag):
    files = {
        str(f.relative_to(BASE).as_posix()): f for f in (BASE / "bbb").glob("*.py")
    }
    files.update(
        {
            name: BASE / name
            for name in ["constraints.txt", "requirements.txt", "bbbctl.py"]
        }
    )
    suffix = ".exe" if platform.system() == "Windows" else ""
    for program in ["view", "voxel"]:
        name = program + suffix
        files["build/" + name] = binary / name
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        hashes = {}
        for name, source in files.items():
            data = source.read_bytes()
            hashes[name] = hashlib.sha256(data).hexdigest()
            z.writestr("candidate/" + name, data)
        z.writestr(
            "candidate/MANIFEST.json",
            json.dumps(
                {
                    "version": tag,
                    "native": [platform.system(), platform.machine()],
                    "sha256": hashes,
                }
            ),
        )
    return hashlib.sha256(archive.read_bytes()).hexdigest()


def contract(folder, binary, package=None, digest=None, jar=None):
    prefix = folder / "Local Builder"

    def run(*argv, fail=False):
        completed = subprocess.run(
            [sys.executable, str(BASE / "bbbctl.py"), "--prefix", prefix, *argv],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=False,
            timeout=240,
        )
        if bool(completed.returncode) != fail:
            raise RuntimeError((completed.stdout[-2000:], completed.stderr[-2000:]))
        return completed.stdout.decode("utf-8")

    def current():
        return prefix / "releases" / (prefix / "active").read_text()

    archive = package or (folder / "client.zip")
    inventory = audit_package(package, digest) if package else None
    a = digest if package else candidate(binary, archive, "contract-1")
    run("install", archive, "--sha256", a)
    initial = current()
    marker = prefix / "projects" / "keep.txt"
    marker.parent.mkdir(exist_ok=True)
    sentinel = uuid4().hex
    marker.write_text(sentinel)
    mode = "minecraft" if jar else "fixture"
    if not jar:
        jar = folder / "catalog.jar"
        with zipfile.ZipFile(jar, "w") as z:
            for block in ("air", "stone", "granite"):
                z.writestr(f"assets/minecraft/blockstates/{block}.json", "{}")
    profiles = []
    for client in ["codex", "claude", "generic"]:
        out = folder / (client + ".config")
        run("setup", client, "--jar", jar, "--output", out)
        profiles.append(out)
        before = out.read_bytes()
        run("setup", client, "--output", out, fail=True)
        assert out.read_bytes() == before
        cfg = (
            tomllib.loads(out.read_text(encoding="utf-8"))
            if client == "codex"
            else json.loads(out.read_text(encoding="utf-8"))
        )
        service = cfg["mcp_servers" if client == "codex" else "mcpServers"][
            "bigbangbuilder"
        ]
        assert service["env"]["BBB_CLIENT"] == client
        assert Path(service["env"]["BBB_JAR"]) == jar.resolve()
        assert Path(service["env"]["BBB_HOME"]) == marker.parent
    b = a if package else candidate(binary, archive, "contract-2")
    bad_hash = ("1" if b[0] == "0" else "0") + b[1:]
    run("update", archive, "--sha256", bad_hash, fail=True)
    assert current() == initial
    run("update", archive, "--sha256", b)
    assert current() != initial and (
        package
        or json.loads((current() / "MANIFEST.json").read_bytes())["version"]
        == "contract-2"
    )
    run("rollback")
    assert current() == initial
    d = json.loads(run("doctor"))
    assert d["voxel"] and d["renderer"] and d["environment"]
    core = json.loads(
        subprocess.check_output(
            [
                sys.executable,
                "-I",
                BASE / "tools/native_contract.py",
                initial / "build",
            ],
            timeout=300,
        )
    )
    core.pop("emulation")  # A runner outside Python (e.g. Wine) is not detectable here.
    assert (
        core["voxels"] == 100 and core["pixel_map"] == 2 and len(core["renders"]) == 2
    )
    # Exercise all three actual generated profiles after rollback. The CI catalog
    # supplies names only. Real textures require an explicitly supplied client jar.
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("BBB_") and k != "PYTHONPATH"
    }
    env.update(PYTHONUTF8="1")
    test = subprocess.run(
        [d["python"], "-I", BASE / "tools/mcp_contract.py", mode, *profiles],
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        check=False,
        timeout=180,
    )
    if test.returncode:
        raise RuntimeError(test.stderr.decode(errors="replace")[-4500:])
    mcp = json.loads(test.stdout)
    run("uninstall")
    run("serve", fail=True)
    assert marker.read_text() == sentinel and not (prefix / "active").exists()
    return {
        "host": platform.system(),
        "machine": platform.machine(),
        "fixture": not bool(package),
        "python": platform.python_version(),
        "package_sha256": a if package else None,
        "inventory": inventory,
        "installed_core": core,
        "execution": os.environ.get("BBB_TEST_HOST", "unclassified"),
        "update_kind": "same-release reinstall"
        if package
        else "fixture version change",
        "mcp": mcp,
        "profiles": 3,
        "update": True,
        "invalid_hash_rejected": True,
        "rollback": True,
        "deactivated": True,
        "projects_preserved": True,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    if not __debug__:
        parser.error("Run without -O so contract checks remain active.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("binary_dir", nargs="?", type=Path)
    source.add_argument("--archive", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--jar", type=Path)
    args = parser.parse_args()
    if bool(args.archive) != bool(args.sha256):
        parser.error("--archive requires --sha256 and vice versa")
    if args.jar and not args.jar.is_file():
        parser.error("Missing client jar")
    with tempfile.TemporaryDirectory() as scratch:
        print(
            json.dumps(
                contract(
                    Path(scratch).resolve(),
                    args.binary_dir.resolve() if args.binary_dir else None,
                    args.archive.resolve() if args.archive else None,
                    args.sha256,
                    args.jar.resolve() if args.jar else None,
                )
            )
        )
