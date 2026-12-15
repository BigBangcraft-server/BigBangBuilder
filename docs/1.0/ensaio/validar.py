"""One-shot local RC test. Does not modify user profiles or start Minecraft."""

import argparse
import json
import os
import platform
import subprocess
import sys
import tempfile
import zipfile
from hashlib import sha256
from pathlib import Path

BASE = Path(__file__).resolve().parent
VERSION = "BigBangBuilder-1.0.0-rc1"
TARGETS = {
    ("Linux", "x86_64"): (
        "",
        "a8d8a24374363f63370afbdff2991f57d9890d038efcce918f3b95ec9bb125a4",
    ),
    ("Linux", "aarch64"): (
        "-linux-arm64",
        "b90fa100f5f04211082d8f077024149f51f9ddf4b91a9c33b5f0d34818b51d24",
    ),
    ("Darwin", "x86_64"): (
        "-macos-x64",
        "33cd5c36ed1164e7d097ba671c9654749a39aaa042ffd9767c6e9b7cab02b4f6",
    ),
    ("Darwin", "arm64"): (
        "-macos-arm64",
        "d2789261564e9317ca9f53fddc53a9455cea9b10cc39ae76a82eabb85bc4feed",
    ),
    ("Windows", "AMD64"): (
        "-windows-x64",
        "ab49c1775862bc458e01fd8e5674cccc66f0ae9903404042d14837e29ed061b8",
    ),
}


def check(condition, name):
    if not condition:
        raise ValueError(name)


def archive(folder, host):
    check(host in TARGETS, "Plataforma sem pacote")
    suffix, expected = TARGETS[host]
    path = folder / (VERSION + suffix + ".zip")
    check(sha256(path.read_bytes()).hexdigest() == expected, "ZIP diferente da RC1")
    with zipfile.ZipFile(path) as z:
        manifest = z.read(VERSION + "/MANIFEST.json")
        data = json.loads(manifest)
        check(
            data["native"] == list(host) and data["version"] == "1.0.0-rc1",
            "Inventário",
        )
        check(
            set(z.namelist())
            == {VERSION + "/" + k for k in data["sha256"]}
            | {VERSION + "/MANIFEST.json"},
            "Entradas",
        )
        for name, value in data["sha256"].items():
            check(sha256(z.read(VERSION + "/" + name)).hexdigest() == value, name)
    return path, expected, sha256(manifest).hexdigest()


def run(folder, jar, environment, wheels):
    host = (platform.system(), platform.machine())
    path, digest, manifest = archive(folder, host)
    check(sys.version_info[:2] == (3, 12), "Use Python 3.12")
    check(not jar or jar.is_file(), "JAR ausente")
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("BBB_", "PYTHON", "PIP_"))
    }
    env.update(
        BBB_TEST_HOST=environment,
        PYTHONUTF8="1",
        PIP_CONFIG_FILE=os.devnull,
        PIP_DISABLE_PIP_VERSION_CHECK="1",
        PIP_NO_INPUT="1",
        PIP_NO_CACHE_DIR="1",
        PIP_ONLY_BINARY=":all:",
    )
    if wheels:
        check(wheels.is_dir(), "Pasta de wheels ausente")
        env.update(PIP_NO_INDEX="1", PIP_FIND_LINKS=wheels.resolve().as_uri())
    with tempfile.TemporaryDirectory() as folder_name:
        temp = Path(folder_name).resolve()
        with zipfile.ZipFile(path) as z:
            for name in (
                "bbbctl.py",
                "tools/install_contract.py",
                "tools/native_contract.py",
                "tools/mcp_contract.py",
            ):
                target = temp / name
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(z.read(VERSION + "/" + name))
        cmd = [
            sys.executable,
            "-I",
            temp / "tools/install_contract.py",
            "--archive",
            path,
            "--sha256",
            digest,
        ]
        if jar:
            cmd.extend(["--jar", jar.resolve()])
        data = json.loads(subprocess.check_output(cmd, cwd=temp, env=env, timeout=900))
    check(
        (data["host"], data["machine"]) == host and data["package_sha256"] == digest,
        "Máquina ou pacote",
    )
    check(data["execution"] == environment and data["fixture"] is False, "Origem")
    check(data["inventory"]["manifest_sha256"] == manifest, "Manifesto da instalação")
    check(
        all(
            data[k] is True
            for k in (
                "update",
                "invalid_hash_rejected",
                "rollback",
                "deactivated",
                "projects_preserved",
            )
        ),
        "Ciclo incompleto",
    )
    m = data["mcp"]
    check(
        data["profiles"] == 3
        and m["tools"] == 78
        and m["blocks"] == 16
        and m["revision"] == 2,
        "MCP",
    )
    check(m["queue_private"] and m["stale_rejected"] and m["text_client"], "Sessões")
    check(m["assets"] == ("minecraft" if jar else "fixture"), "Materiais")
    if jar:
        check(
            m["cross_client_pick"] == {"1": ["up", [2, 0, 0]], "2": ["up", [2, 0, 0]]},
            "Seleção por pixel",
        )
    data["environment_source"] = "operator declaration only"
    return data


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--jar", type=Path)
    cli.add_argument("--wheels", type=Path)
    cli.add_argument(
        "--environment", choices=["native", "emulated", "unknown"], default="unknown"
    )
    cli.add_argument("--verify-all", action="store_true")
    opts = cli.parse_args()
    if opts.verify_all:
        for target in TARGETS:
            print(archive(BASE, target)[0].name, "OK")
    else:
        print(json.dumps(run(BASE, opts.jar, opts.environment, opts.wheels), indent=2))
