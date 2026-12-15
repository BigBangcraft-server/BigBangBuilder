#!/usr/bin/env python3
"""BigBangBuilder management CLI. Does not connect to a game or edit user configs."""

import argparse, hashlib, json, os, platform, shutil, sys, subprocess, venv, uuid, zipfile
from pathlib import Path

here = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def native(folder, name):
    return folder / "build" / (name + (".exe" if os.name == "nt" else ""))


def point(p, tag):
    temp = p / (".active-" + uuid.uuid4().hex)
    temp.write_text(tag)
    temp.replace(p / "active")


def active(root):
    name = (root / "active").read_text()
    folder = root / "releases" / name
    if (
        folder.resolve().parent != (root / "releases").resolve()
        or not (folder / "MANIFEST.json").is_file()
    ):
        raise ValueError("Invalid release")
    return folder


def py(folder):
    return (
        folder / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )


def install(args):
    root = args.prefix
    if len(args.sha256 or "") != 64 or sha(args.archive) != args.sha256:
        raise ValueError("Specify the expected sha256 from a trusted source")
    with zipfile.ZipFile(args.archive) as z:
        names = [x for x in z.namelist() if x.endswith("/MANIFEST.json")]
        if len(names) != 1:
            raise ValueError("Expected one release")
        manifest = json.loads(z.read(names[0]))
        stem = names[0].split("/")[0] + "/"
        folder = root / "releases" / uuid.uuid4().hex
        folder.mkdir(parents=True)
        try:
            for name, expected in manifest["sha256"].items():
                path = (folder / name).resolve()
                if not path.is_relative_to(folder.resolve()) or path.exists():
                    raise ValueError("Invalid member")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(z.read(stem + name))
                if sha(path) != expected:
                    raise ValueError(name)
                if name in (
                    "build/voxel",
                    "build/view",
                    "bigbangbuilder",
                    "bridge/gradlew",
                    "bbbctl.py",
                ) or name.endswith(".sh"):
                    path.chmod(0o755)
            (folder / "MANIFEST.json").write_bytes(z.read(names[0]))
            if manifest.get("native") != [platform.system(), platform.machine()]:
                for exe in ("view", "voxel", "view.exe", "voxel.exe"):
                    (folder / "build" / exe).unlink(missing_ok=True)
                for argv in [
                    ["-S", ".", "-B", "cmake-build"],
                    ["--build", "cmake-build", "--config", "Release"],
                    [
                        "--install",
                        "cmake-build",
                        "--config",
                        "Release",
                        "--prefix",
                        str(folder),
                    ],
                ]:
                    subprocess.run(["cmake", *argv], check=True, cwd=folder)
            for binary in ("voxel", "view"):
                if not native(folder, binary).is_file():
                    raise ValueError("Missing binary " + binary)
            subprocess.run(
                [native(folder, "voxel")],
                input=b"1 0 0 0 1 1 1 0\n",
                check=True,
                capture_output=True,
                timeout=10,
            )
            venv.EnvBuilder(with_pip=True).create(folder / ".venv")
            subprocess.run(
                [
                    py(folder),
                    "-m",
                    "pip",
                    "install",
                    "--disable-pip-version-check",
                    "-r",
                    "requirements.txt",
                    "-c",
                    "constraints.txt",
                ],
                cwd=folder,
                check=True,
            )
            subprocess.run(
                [
                    py(folder),
                    "-I",
                    "-c",
                    'import sys;sys.path.insert(0,".");from bbb.server import app; import asyncio;assert len(asyncio.run(app.list_tools()))>=70',
                ],
                check=True,
                cwd=folder,
            )
            if (root / "active").exists():
                (root / "previous").write_text(active(root).name)
            point(root, folder.name)
            print(folder)
        except BaseException:
            shutil.rmtree(folder, ignore_errors=True)
            raise


def main():
    parser = argparse.ArgumentParser(prog="bbb")
    parser.add_argument(
        "--prefix", type=Path, default=Path.home() / ".local/share/BigBangBuilder"
    )
    tasks = parser.add_subparsers(dest="op", required=True)
    for name in ("install", "update"):
        command = tasks.add_parser(name)
        command.add_argument("archive", type=Path)
        command.add_argument("--sha256", required=True)
    for name in ("rollback", "uninstall", "doctor", "serve"):
        tasks.add_parser(name)
    cfg = tasks.add_parser("setup")
    cfg.add_argument("client", choices=["codex", "claude", "generic"])
    cfg.add_argument(
        "--jar",
        type=Path,
        default=os.getenv("BBB_JAR") or None,
        help="Pin the Minecraft client catalogue in the MCP environment",
    )
    cfg.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = args.prefix = args.prefix.expanduser().resolve()
    if args.op in ("install", "update"):
        return install(args)
    if args.op == "rollback":
        prev = (root / "previous").read_text()
        if (
            len(prev) != 32
            or not prev.isalnum()
            or not (root / "releases" / prev / "MANIFEST.json").exists()
        ):
            raise ValueError("No previous version")
        current = active(root)
        point(root, prev)
        (root / "previous").write_text(current.name)
        return
    if args.op == "uninstall":
        name = active(root).name
        (root / "previous").write_text(name)
        (root / "active").unlink()
        print(
            "Deactivated. Releases retained in",
            root / "releases",
            "and projects in",
            root / "projects",
        )
        return
    if (
        args.op == "serve"
        and (root / "previous").exists()
        and not (root / "active").exists()
    ):
        parser.error("Installation deactivated")
    folder = active(root) if (root / "active").exists() else here
    if args.op == "doctor":
        print(
            json.dumps(
                dict(
                    system=platform.system(),
                    architecture=platform.machine(),
                    location=str(folder),
                    python=str(py(folder)),
                    environment=py(folder).is_file(),
                    renderer=native(folder, "view").is_file(),
                    voxel=native(folder, "voxel").is_file(),
                    sandbox_candidate=bool(
                        sys.platform.startswith("linux") and shutil.which("bwrap")
                    ),
                    local_bridge=Path("/proc/sys/kernel/random/boot_id").exists(),
                    minecraft=Path(
                        os.getenv(
                            "BBB_JAR",
                            Path.home()
                            / "Documents/curseforge/minecraft/Install/versions/1.21.1/1.21.1.jar",
                        )
                    ).is_file(),
                ),
                indent=2,
            )
        )
        return
    if args.op == "serve":
        os.chdir(folder)
        os.environ.setdefault("BBB_HOME", str(root / "projects"))
        cmd = [str(py(folder)), "-B", "-m", "bbb.server"]
        os.environ.pop("PYTHONPATH", None)
        if os.name == "nt":
            raise SystemExit(subprocess.call(cmd))
        os.execv(py(folder), cmd)
    command = str(Path(sys.executable).absolute())
    argv = [str(here / "bbbctl.py"), "--prefix", str(root), "serve"]
    env = dict(BBB_CLIENT=args.client, BBB_HOME=str(root / "projects"))
    if args.jar is not None:
        jar = args.jar.expanduser().resolve()
        if not jar.is_file() or not zipfile.is_zipfile(jar):
            parser.error("Expected a local Minecraft client JAR")
        with zipfile.ZipFile(jar) as archive:
            if "assets/minecraft/blockstates/stone.json" not in archive.namelist():
                parser.error("Missing Minecraft blockstate catalogue")
        env["BBB_JAR"] = str(jar)
    config = json.dumps(
        {"mcpServers": {"bigbangbuilder": dict(command=command, args=argv, env=env)}},
        indent=2,
    )
    if args.client == "codex":
        config = "\n".join(
            [
                "[mcp_servers.bigbangbuilder]",
                "command = " + json.dumps(command, ensure_ascii=False),
                "args = " + json.dumps(argv, ensure_ascii=False),
                "[mcp_servers.bigbangbuilder.env]",
                *(
                    key + " = " + json.dumps(value, ensure_ascii=False)
                    for key, value in env.items()
                ),
            ]
        )
    if args.output:
        with args.output.open("x", encoding="utf-8") as f:
            f.write(config + "\n")
    else:
        print(config)


if __name__ == "__main__":
    main()
