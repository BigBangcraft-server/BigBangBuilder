"""BigBangBuilder para Linux x86-64. Instalação offline e perfis locais."""

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

NAME = "BigBangBuilder-1.0.0-rc1.zip"
PIN = "a8d8a24374363f63370afbdff2991f57d9890d038efcce918f3b95ec9bb125a4"


def unpack(archive, temp):
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        hashes = json.loads(z.read("hashes.json"))
        if (
            hashes.get(NAME) != PIN
            or len(names) != len(set(names))
            or set(names) != set(hashes) | {"hashes.json", "__main__.py"}
        ):
            raise ValueError("Inventário inválido")
        for name, digest in hashes.items():
            target = (temp / name).resolve()
            if not target.is_relative_to(temp) or target.exists():
                raise ValueError("Caminho inválido")
            blob = z.read(name)
            if hashlib.sha256(blob).hexdigest() != digest:
                raise ValueError("Conteúdo alterado em " + name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(blob)
    with zipfile.ZipFile(temp / NAME) as z:
        (temp / "bbbctl.py").write_bytes(z.read(Path(NAME).stem + "/bbbctl.py"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "action",
        choices=[
            "verificar",
            "instalar",
            "diagnostico",
            "perfis",
            "restaurar",
            "desativar",
        ],
    )
    cli.add_argument("--prefix", type=Path, help="Diretório da instalação")
    cli.add_argument("--jar", type=Path, help="Catálogo local do Minecraft 1.21.1")
    cli.add_argument("--saida", type=Path, help="Nova pasta para os três perfis")
    args = cli.parse_args()
    if (platform.system(), platform.machine(), sys.version_info[:2]) != (
        "Linux",
        "x86_64",
        (3, 12),
    ):
        cli.error("Use Linux x86-64 com Python 3.12")
    if not args.prefix and args.action != "verificar":
        cli.error("Informe --prefix")
    if args.action == "perfis" and (not args.saida or not args.jar):
        cli.error("Informe --saida e --jar")
    with tempfile.TemporaryDirectory(prefix="bbb-linux-") as td:
        temp = Path(td).resolve()
        unpack(Path(sys.argv[0]), temp)
        if args.action == "verificar":
            print(
                f"RC1 Linux x86-64 · {len(list((temp / 'wheels').glob('*.whl')))} pacotes · {PIN}"
            )
            return
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("BBB_", "PYTHON", "PIP_"))
        }
        env.update(
            PIP_CONFIG_FILE=os.devnull,
            PIP_NO_INDEX="1",
            PIP_ONLY_BINARY=":all:",
            PIP_NO_CACHE_DIR="1",
            PIP_NO_INPUT="1",
            PIP_DISABLE_PIP_VERSION_CHECK="1",
            PIP_FIND_LINKS=(temp / "wheels").as_uri(),
        )
        if args.jar:
            env["BBB_JAR"] = str(args.jar.expanduser().resolve(strict=True))
        root = args.prefix.expanduser().resolve()
        controller = temp / "bbbctl.py"

        def run(*argv, capture=False):
            return subprocess.run(
                [sys.executable, "-I", controller, "--prefix", root, *argv],
                env=env,
                cwd=temp,
                check=True,
                stdout=subprocess.PIPE if capture else None,
            ).stdout

        if args.action == "instalar":
            if (root / "active").exists() or (root / "previous").exists():
                cli.error("Instalação existente. Use uma pasta nova.")
            run("install", temp / NAME, "--sha256", PIN)
            run("doctor")
        else:
            if not (root / "active").is_file():
                cli.error("Instalação inativa ou ausente")
            if args.action == "perfis":
                active = (root / "active").read_text()
                controller = (root / "releases" / active / "bbbctl.py").resolve()
                if (
                    not controller.is_relative_to(root / "releases")
                    or controller.read_bytes() != (temp / "bbbctl.py").read_bytes()
                ):
                    cli.error("Controlador instalado divergente")
                files = {
                    client + ext: run("setup", client, capture=True)
                    for client, ext in [
                        ("codex", ".toml"),
                        ("claude", ".json"),
                        ("generic", ".json"),
                    ]
                }
                destination = args.saida.expanduser().resolve()
                destination.mkdir(parents=True, exist_ok=False)
                for name, data in files.items():
                    with (destination / name).open("xb") as f:
                        f.write(data)
                print(destination)
            else:
                run(
                    {
                        "restaurar": "rollback",
                        "desativar": "uninstall",
                        "diagnostico": "doctor",
                    }[args.action]
                )


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        ValueError,
        KeyError,
        zipfile.BadZipFile,
        subprocess.CalledProcessError,
    ) as exc:
        sys.exit(str(exc))
