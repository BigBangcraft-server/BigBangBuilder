import hashlib
import json
import platform
from pathlib import Path
from zipfile import ZipFile

import pytest

from tools.install_contract import audit_package


def make(tmp_path, change=""):
    root = Path(__file__).resolve().parents[1]
    files = {
        name: (root / name).read_bytes()
        for name in (
            "bbbctl.py",
            "tools/install_contract.py",
            "tools/native_contract.py",
            "tools/mcp_contract.py",
        )
    }
    if change == "mixed":
        files["bbbctl.py"] += b"\n"
    info = {
        "version": "test",
        "native": [platform.system(), platform.machine()],
        "sha256": {
            key: hashlib.sha256(value).hexdigest() for key, value in files.items()
        },
    }
    if change == "arch":
        info["native"][1] = "Different"
    if change == "tampered":
        files["tools/native_contract.py"] += b"extra"
    if change == "extra":
        files["local/unknown"] = b"unlisted"
    if change == "missing":
        del files["tools/mcp_contract.py"]
    path = tmp_path / "test.zip"
    with ZipFile(path, "w") as z:
        for item, data in files.items():
            z.writestr("demo/" + item, data)
        z.writestr("demo/MANIFEST.json", json.dumps(info))
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ("arch", "match host"),
        ("extra", "inventory mismatch"),
        ("missing", "inventory mismatch"),
        ("mixed", "same release"),
        ("tampered", "Content mismatch"),
    ],
)
def test_reject_unverified_package(tmp_path, change, expected):
    with pytest.raises(ValueError, match=expected):
        audit_package(*make(tmp_path, change))


def test_receipt_bound_to_exact_digest(tmp_path):
    path, digest = make(tmp_path)
    with pytest.raises(ValueError, match="Unexpected archive digest"):
        audit_package(path, "0" * 64)
    receipt = audit_package(path, digest)
    assert receipt["members"] == 4 and len(receipt["manifest_sha256"]) == 64
