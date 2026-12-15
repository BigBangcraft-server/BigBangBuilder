"""Local runtime discovery shared by the installer and the MCP service."""

import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def native(name, folder=ROOT):
    if name not in ("view", "voxel"):
        raise ValueError("Unknown native tool")
    return folder / "build" / (name + (".exe" if os.name == "nt" else ""))


def sdk_fingerprint(folder=ROOT):
    return hashlib.sha256(
        b"\0".join(
            (folder / "bbb" / name).read_bytes() for name in ("runner.py", "sdk.py")
        )
    ).hexdigest()


def features(folder=ROOT):
    headless = bool(os.environ.get("BBB_HEADLESS"))
    docker = not headless and bool(os.environ.get("BBB_SDK_IMAGE"))
    isolated = (
        not headless
        and sys.platform.startswith("linux")
        and bool(shutil.which("bwrap"))
        and Path("/usr/bin/python3").exists()
    )
    return dict(
        os=platform.system(),
        architecture=platform.machine(),
        python=sys.version.split()[0],
        binary=str(sys.executable),
        voxel=native("voxel", folder).is_file(),
        renderer=native("view", folder).is_file(),
        sdk_backend="docker" if docker else "bubblewrap" if isolated else "unavailable",
        local_bridge=not headless
        and all(
            Path(f).is_file()
            for f in ("/proc/sys/kernel/random/boot_id", "/proc/self/mountinfo")
        ),
        declarative=True,
        refresh="Restart the MCP client after installing a new package.",
    )


def docker_local():
    """Pin a local socket so a context switch cannot redirect an execution."""
    if not shutil.which("docker"):
        raise RuntimeError("Docker CLI unavailable")
    endpoint = os.environ.get("DOCKER_HOST")
    if not endpoint:
        endpoint = subprocess.check_output(
            ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
            timeout=5,
            text=True,
        ).strip()
    if not (
        re.fullmatch(r"unix:///[^\n]+", endpoint)
        or re.fullmatch(r"npipe:////\./pipe/[A-Za-z0-9_-]+", endpoint)
    ):
        raise PermissionError("Local Docker socket required")
    return ["docker", "--host", endpoint]


def container_command():
    image = os.environ.get("BBB_SDK_IMAGE", "")
    if not re.fullmatch("sha256:[0-9a-f]{64}", image):
        raise ValueError("BBB_SDK_IMAGE requires the full trusted local image ID")
    cli = docker_local()
    label = subprocess.check_output(
        [
            *cli,
            "image",
            "inspect",
            "--format",
            '{{index .Config.Labels "bbb.sdk"}}',
            image,
        ],
        timeout=5,
        text=True,
    ).strip()
    if label != sdk_fingerprint():
        raise ValueError("SDK image mismatch. Rebuild the local sandbox.")
    return [
        *cli,
        "run",
        "--rm",
        "-i",
        "--pull=never",
        "--network=none",
        "--read-only",
        "--pids-limit=4",
        "--memory=320m",
        "--memory-swap=320m",
        "--cpus=1",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=65534:65534",
        "--log-driver=none",
        image,
    ]
