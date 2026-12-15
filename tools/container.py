"""Build local SDK or headless MCP images. No secrets, game assets or Docker socket in a container."""

import argparse, subprocess, tempfile, shutil, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from bbb import runtime


def build(kind, wheels=None):
    cli = runtime.docker_local()
    with tempfile.TemporaryDirectory() as tmp:
        context = Path(tmp)
        files = ["Dockerfile", "bbb/sdk.py", "bbb/runner.py"]
        if kind == "service":
            if not wheels or not wheels.is_dir():
                raise ValueError("Supply a private Linux wheelhouse")
            files += ["constraints.txt", "requirements.txt"] + [
                str(f.relative_to(root))
                for d in ["bbb", "examples"]
                for f in (root / d).glob("*.py")
            ]
            (context / "wheels").mkdir()
            for f in wheels.glob("*.whl"):
                shutil.copyfile(f, context / "wheels" / f.name)
            (context / "build").mkdir()
            for tool in ("view", "voxel"):
                subprocess.run(
                    [
                        "g++",
                        "-std=c++17",
                        "-O3",
                        "-static",
                        "-o",
                        context / "build" / tool,
                        root / "native" / (tool + ".cpp"),
                    ],
                    check=True,
                )
        for name in files:
            dest = context / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(root / name, dest)
        iid = context.parent / (context.name + ".iid")
        try:
            subprocess.run(
                [
                    *cli,
                    "build",
                    "--target",
                    kind,
                    "--network",
                    "none",
                    "--build-arg",
                    "SDK_ID=" + runtime.sdk_fingerprint(),
                    "--iidfile",
                    iid,
                    context,
                ],
                check=True,
                stdout=sys.stderr,
            )
            print(iid.read_text().strip())
        finally:
            iid.unlink(missing_ok=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("target", choices=["service", "sdk"])
    p.add_argument("--wheels", type=Path)
    args = p.parse_args()
    build(args.target, args.wheels)
