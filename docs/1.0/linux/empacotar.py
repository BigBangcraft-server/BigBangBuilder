"""Create a local, reproducible Linux zipapp with the exact RC wheels."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

from instalar import NAME, PIN


def build(archives, wheels, output):
    inputs = {NAME: archives / NAME}
    inputs.update({"wheels/" + p.name: p for p in sorted(wheels.glob("*.whl"))})
    hashes = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in inputs.items()}
    if hashes[NAME] != PIN or len(hashes) != 33:
        raise ValueError("Esperada a RC1 Linux com suas 32 dependências")
    with zipfile.ZipFile(output, "x") as z:

        def write(name, blob):
            z.writestr(zipfile.ZipInfo(name, (2026, 12, 15, 0, 0, 0)), blob)

        write("__main__.py", Path(__file__).with_name("instalar.py").read_bytes())
        write("hashes.json", json.dumps(hashes, sort_keys=True, indent=2).encode())
        for k, p in inputs.items():
            write(k, p.read_bytes())
    print(hashlib.sha256(output.read_bytes()).hexdigest() + "  " + output.name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("wheels", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--archives", type=Path, default=Path("dist"))
    a = cli.parse_args()
    build(a.archives, a.wheels, a.output)
