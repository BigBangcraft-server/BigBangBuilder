"""Build per-host candidates with a private Zig toolchain. Never implies native validation."""

import argparse
import hashlib
import json
from pathlib import Path
import os
import subprocess
import zipfile
import stat
from tempfile import TemporaryDirectory

TARGETS = {
    "aarch64-linux-musl": ("Linux", "aarch64", "linux-arm64"),
    "aarch64-macos": ("Darwin", "arm64", "macos-arm64"),
    "x86_64-macos": ("Darwin", "x86_64", "macos-x64"),
    "x86_64-windows-gnu": ("Windows", "AMD64", "windows-x64"),
}
LICENSES = {
    "zig": "LICENSE",
    "libcxx": "lib/libcxx/LICENSE.TXT",
    "libcxxabi": "lib/libcxxabi/LICENSE.TXT",
    "libunwind": "lib/libunwind/LICENSE.TXT",
}


def run(base, zig):
    zig = zig.resolve(strict=True)
    if subprocess.check_output([zig, "version"], text=True).strip() != "0.14.1":
        raise ValueError("Expected Zig 0.14.1")
    with zipfile.ZipFile(base) as ref:
        name = next(p for p in ref.namelist() if p.endswith("/MANIFEST.json"))
        prefix = name.split("/")[0] + "/"
        manifest = json.loads(ref.read(name))
        if manifest["native"] != ["Linux", "x86_64"]:
            raise ValueError("Use the Linux x86-64 reference package")
        sources = {k: ref.read(prefix + k) for k in manifest["sha256"]}
    if any(
        hashlib.sha256(v).hexdigest() != manifest["sha256"][k]
        for k, v in sources.items()
    ):
        raise ValueError("Changed reference package")
    for tool in ["view", "voxel"]:
        if (
            sources["native/" + tool + ".cpp"]
            != Path("native", tool + ".cpp").read_bytes()
        ):
            raise ValueError("Rebuild reference package")
        sources.pop("build/" + tool)
    for target, (system, machine, label) in TARGETS.items():
        files = sources.copy()
        licenses = LICENSES.copy()
        if system == "Windows":
            licenses["mingw"] = "lib/libc/mingw/COPYING"
        if system == "Linux":
            licenses["musl"] = "lib/libc/musl/COPYRIGHT"
        for lib, path in licenses.items():
            files["licenses/" + lib + ".txt"] = (zig.parent / path).read_bytes()
        with TemporaryDirectory() as scratch:
            for tool in ["view", "voxel"]:
                binary = tool + (".exe" if system == "Windows" else "")
                path = Path(scratch) / binary
                subprocess.run(
                    [
                        zig,
                        "c++",
                        "-std=c++17",
                        "-O2",
                        "-s",
                        "-target",
                        target,
                        "native/" + tool + ".cpp",
                        "-o",
                        path,
                    ],
                    check=True,
                )
                files["build/" + binary] = path.read_bytes()
        hashes = {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}
        inventory = dict(
            manifest,
            native=[system, machine],
            target=target,
            validated_host=None,
            compiler="Zig 0.14.1",
            sha256=hashes,
        )
        files["MANIFEST.json"] = json.dumps(inventory, indent=2).encode()
        path = base.with_name(base.stem + "-" + label + ".zip")
        with zipfile.ZipFile(path, "w") as z:
            for k, v in sorted(files.items()):
                entry = zipfile.ZipInfo(prefix + k, (2026, 12, 15, 0, 0, 0))
                entry.compress_type = zipfile.ZIP_DEFLATED
                entry.external_attr = (
                    stat.S_IFREG
                    | (
                        0o755
                        if k.startswith("build/") or os.access(k, os.X_OK)
                        else 0o644
                    )
                ) << 16
                z.writestr(entry, v)
        with zipfile.ZipFile(path) as z:
            assert z.testzip() is None
        print(path, label, flush=True)
    base.with_suffix(".sha256").write_text(
        "".join(
            hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name + "\n"
            for f in sorted(base.parent.glob(base.stem + "*.zip"))
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("base", type=Path)
    p.add_argument("zig", type=Path)
    args = p.parse_args()
    run(args.base, args.zig)
