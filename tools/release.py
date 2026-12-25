"""Package a reviewed allowlist. No launcher assets, saves or config from a home directory."""

import hashlib
import json
import os
import platform
import re
import stat
from pathlib import Path
from posixpath import normpath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root = Path(__file__).resolve().parents[1]
os.chdir(root)
base = "BigBangBuilder-1.0.0-rc1.dim1"
target = Path("dist") / (base + ".zip")
target.parent.mkdir(exist_ok=True)
patterns = [
    "bbb/*.py",
    "native/*.cpp",
    "CMakeLists.txt",
    "Dockerfile",
    "build/voxel",
    "bbbctl.py",
    "LICENSE",
    "NOTICE",
    "CHANGELOG.md",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "constraints.txt",
    "docs/1.0/GUIDE*.md",
    ".github/workflows/native.yml",
    "tools/*.py",
    "tools/*.sh",
    "tests/*.py",
    "examples/*.py",
    "examples/*.json",
    "skill/SKILL.md",
    "integrations/**/*.md",
    "integrations/*.json",
    "integrations/*.toml",
    "bridge/src/**/*",
    "bridge/gradle/wrapper/*",
    "bridge/gradlew",
    "bridge/gradlew.bat",
    "bridge/*.gradle",
    "bridge/gradle.properties",
    "protocol/src/**/*.java",
    "paper/src/**/*",
    "paper/*.gradle",
    "studio/src/**/*.java",
    "build/view",
    "bridge/build/libs/bigbangbuilder-1.0.0-rc1.dim1.jar",
    "paper/build/libs/bigbangbuilder-paper-1.0.0-rc1.jar",
    "studio/build/inspector.jar",
    "LOCAL.md",
    "README.md",
    "README.pt-BR.md",
    "docs/en/*.md",
    "docs/pt-BR/*.md",
    "docs/mcp-tools.json",
    "EXTERNAL.md",
    "Makefile",
    "requirements.txt",
    "pytest.ini",
    "bigbangbuilder",
]
paths = set()
for pattern in patterns:
    matches = [f for f in Path().glob(pattern) if f.is_file()]
    if not matches or any(f.is_symlink() for f in matches):
        raise RuntimeError(pattern)
    paths.update(matches)


def write(z, name, data, executable=False):
    info = ZipInfo(base + "/" + str(name), (2026, 12, 15, 0, 0, 0))
    info.compress_type = ZIP_DEFLATED
    info.external_attr = (stat.S_IFREG | (0o755 if executable else 0o644)) << 16
    z.writestr(info, data)


def link_public_assets(document, data):
    """Keep images and example files online so the installation stays small."""
    def resolve(match):
        path = normpath(str(document.parent / match[1]))
        repo = "BigBangcraft-server/BigBangBuilder"
        if path.startswith("docs/images/"):
            return f"](https://raw.githubusercontent.com/{repo}/main/{path})"
        if path.startswith("showcase/"):
            return f"](https://github.com/{repo}/blob/main/{path})"
        return match[0]

    return re.sub(r"\]\(([^)]+)\)", resolve, data.decode()).encode()


with ZipFile(target, "w") as z:
    hashes = {}
    for f in sorted(paths):
        data = f.read_bytes()
        if f.suffix == ".md":
            data = link_public_assets(f, data)
        hashes[str(f)] = hashlib.sha256(data).hexdigest()
        write(z, f, data, os.access(f, os.X_OK))
    write(
        z,
        "MANIFEST.json",
        json.dumps(
            dict(
                version="1.0.0-rc1.dim1",
                protocols=dict(
                    bridge=2,
                    database=2,
                    schematic="Sponge v2",
                    graph=1,
                    districts=1,
                    district_variant=2,
                    geometry=1,
                    pixel_map=2,
                ),
                python="3.12",
                sdk=hashes["bbb/sdk.py"],
                license="Apache-2.0",
                validated_host=None,
                native=[platform.system(), platform.machine()],
                platforms={"paper": "26.3-277", "fabric": "1.21.1"},
                sha256=hashes,
            ),
            indent=2,
        ).encode(),
    )
with ZipFile(target) as z:
    assert not z.testzip()
files = sorted(target.parent.glob(base + "*.zip"))
(target.parent / (base + ".sha256")).write_text(
    "".join(
        hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name + "\n" for f in files
    )
)
print(target, len(paths))
