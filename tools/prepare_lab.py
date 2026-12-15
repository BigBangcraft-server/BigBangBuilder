"""Prepare a fresh, single-user loopback test directory. No public listener or EULA changes."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("lab", type=Path)
parser.add_argument("jar", type=Path)
parser.add_argument("accepted_eula", type=Path)
parser.add_argument("--port", type=int, default=25683)
parser.add_argument(
    "--urban",
    action="store_true",
    help="Create a new isolated flat urban test world for the 512-block acceptance run",
)
args = parser.parse_args()
expected = "7b1ede07ecd07adea3b6fa1f6438a4e05c9ad7884306f9f91529e702be66c425"
if hashlib.sha256(args.jar.read_bytes()).hexdigest() != expected:
    raise SystemExit("Expected Paper 26.3 build 277")
if not 1024 <= args.port <= 65535:
    raise SystemExit("Invalid port")
if "eula=true" not in args.accepted_eula.read_text().splitlines():
    raise SystemExit("Provide your accepted EULA")
args.lab.mkdir(mode=0o700)
folder = args.lab / "server"
policy = folder / "plugins" / "BigBangBuilder"
policy.mkdir(parents=True)
(args.lab / "spool").mkdir(mode=0o700)
shutil.copyfile(args.jar, folder / "paper.jar")
shutil.copyfile(args.accepted_eula, folder / "eula.txt")
shutil.copyfile(
    "paper/build/libs/bigbangbuilder-paper-1.0.0-rc1.jar",
    folder / "plugins" / "bigbangbuilder-paper-1.0.0-rc1.jar",
)
(folder / "server.properties").write_text(f"""server-ip=127.0.0.1
server-port={args.port}
online-mode=false
enforce-secure-profile=false
white-list=true
max-players=1
level-type=minecraft:flat
level-seed=42
generate-structures=false
difficulty=peaceful
spawn-protection=0
view-distance=5
simulation-distance=3
sync-chunk-writes=true
enable-rcon=false
motd=BBB-Lab
""")
(folder / "whitelist.json").write_text(
    json.dumps([dict(uuid="a1b1b4de-45be-3659-b2e1-5c9a1693e63b", name="Builder")])
)
(policy / "policy.json").write_text(
    json.dumps(
        dict(
            server="paper-lab",
            regions=[dict(min=[-256, -62, -256], max=[255, 100, 255], mode="auto")]
            if args.urban
            else [
                dict(min=[-120, -32, -120], max=[120, 210, 120], mode="auto"),
                dict(min=[111, 50, 111], max=[113, 61, 113], mode="deny"),
                dict(min=[100, 60, 100], max=[105, 65, 105], mode="review"),
            ],
            allowBlocks=[],
            approved=[],
        )
    )
)
