"""Synthetic receipts, never usable as platform acceptance."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import conferir


class CheckReceipts(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        path = self.folder / "test.zip"
        with ZipFile(path, "w") as z:
            z.writestr("MANIFEST.json", "{}")
        mocked = patch.object(
            conferir, "archive", return_value=(path, "test", "manifest")
        )
        mocked.start()
        self.addCleanup(mocked.stop)
        self.row = {
            "host": "Windows",
            "machine": "AMD64",
            "execution": "emulated",
            "environment_source": "operator declaration only",
            "fixture": False,
            "python": "3.12.3",
            "package_sha256": "test",
            "profiles": 3,
            "inventory": {
                "version": "1.0.0-rc1",
                "members": 0,
                "manifest_sha256": "manifest",
            },
            "update_kind": "same-release reinstall",
            "update": True,
            "invalid_hash_rejected": True,
            "rollback": True,
            "deactivated": True,
            "projects_preserved": True,
            "installed_core": {
                "binary": "build",
                "voxels": 100,
                "voxel_hash": "949eec76c9902ed5fc3ad8f7f0e37568b36b1294f0ba69dc0fa75f1c1e837abe",
                "renders": [
                    {"center": 15, "visible": 576},
                    {"center": 15, "visible": 400},
                ],
                "pixel_map": 2,
            },
            "mcp": {
                "tools": 78,
                "revision": 2,
                "blocks": 16,
                "assets": "minecraft",
                "queue_private": True,
                "stale_rejected": True,
                "text_client": True,
                "cross_client_pick": {k: ["up", [2, 0, 0]] for k in ("1", "2")},
                "render_sha256": {"1": "1" * 64, "2": "2" * 64},
                "sdk_refusal_checked": True,
                "bridge_available": False,
            },
        }

    def raw(self):
        return json.dumps(self.row).encode("utf-8-sig")

    def test_untrusted(self):
        for kind in ("unknown", "emulated", "native"):
            self.row["execution"] = kind
            r = conferir.collect([self.raw()], self.folder)
            self.assertEqual(r["platforms"]["Windows AMD64"]["declared"], kind)
            self.assertIsNone(r["platforms"]["Darwin arm64"])
            self.assertEqual(r["provenance"], "manual review required")

    def test_inconsistent(self):
        for obj, key, value in [
            (self.row, "fixture", True),
            (self.row, "package_sha256", "stale"),
            (self.row, "rollback", 1),
            (self.row["mcp"], "bridge_available", True),
            (self.row["mcp"], "assets", "fixture"),
            (self.row["mcp"], "stale_rejected", False),
            (self.row["installed_core"], "voxels", 42),
            (self.row["inventory"], "members", 1),
        ]:
            with (
                self.subTest(key=key),
                patch.dict(obj, {key: value}),
                self.assertRaises(ValueError),
            ):
                conferir.inspect(self.raw(), self.folder)

    def test_malformed(self):
        for reports in (
            [self.raw(), self.raw()],
            [self.raw()[:-1]],
            [b'{"a":1,"a":2}'],
        ):
            with self.assertRaises(ValueError):
                conferir.collect(reports, self.folder)
