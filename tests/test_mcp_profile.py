"""A host need not forward the shell environment to its MCP child process."""

import json
import os
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

import pytest

CLI = Path(__file__).resolve().parents[1] / "bbbctl.py"


@pytest.mark.parametrize("client", ["codex", "claude", "generic"])
@pytest.mark.parametrize("explicit", [True, False])
def test_catalogue_in_profile(tmp_path, client, explicit):
    prefix = tmp_path / "Obras de verão"
    jar = tmp_path / "Jogo local 🧱.jar"
    with zipfile.ZipFile(jar, "w") as z:
        z.writestr("assets/minecraft/blockstates/stone.json", "{}")
    output = tmp_path / "config"
    args = [
        sys.executable,
        str(CLI),
        "--prefix",
        str(prefix),
        "setup",
        client,
        "--output",
        str(output),
    ]
    env = {**os.environ, "BBB_JAR": str(tmp_path / "missing" if explicit else jar)}
    if explicit:
        args.extend(["--jar", str(jar)])
    subprocess.run(args, env=env, check=True)
    content = output.read_text(encoding="utf-8")
    del env["BBB_JAR"]
    servers = (
        tomllib.loads(content)["mcp_servers"]
        if client == "codex"
        else json.loads(content)["mcpServers"]
    )
    assert servers["bigbangbuilder"]["env"] == {
        "BBB_CLIENT": client,
        "BBB_HOME": str(prefix.resolve() / "projects"),
        "BBB_JAR": str(jar.resolve()),
    }
    assert "missing" not in content
    assert (
        subprocess.run(args, env=env, capture_output=True, check=False).returncode != 0
    )
    assert output.read_text(encoding="utf-8") == content


def test_invalid_catalogue_leaves_no_profile(tmp_path):
    jar = tmp_path / "mods.jar"
    with zipfile.ZipFile(jar, "w") as z:
        z.writestr("readme", "Not a game catalogue")
    out = tmp_path / "profile.toml"
    result = subprocess.run(
        [
            sys.executable,
            str(CLI),
            "setup",
            "codex",
            "--jar",
            str(jar),
            "--output",
            str(out),
        ],
        capture_output=True,
        check=False,
    )
    assert result.returncode and b"blockstate catalogue" in result.stderr
    assert not out.exists()
