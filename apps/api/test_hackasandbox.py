"""Provenance and fail-closed source integration tests (no network or execution)."""
import shutil
import tempfile
import unittest
from pathlib import Path

import hackasandbox


class SourceIntegrity(unittest.TestCase):
    def test_actual_snapshot(self):
        result = hackasandbox.status()
        self.assertEqual(result["source_status"], "verified")
        self.assertEqual(result["verified_files"], 277)
        self.assertEqual(result["commit"], hackasandbox.COMMIT)
        self.assertFalse(result["runtime_connected"])
        self.assertEqual(result["execution"], "disabled")

    def test_missing_source_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            result = hackasandbox.status(Path(directory))
            self.assertEqual(result["source_status"], "unavailable")
            self.assertFalse(result["runtime_connected"])
            self.assertEqual(result["execution"], "disabled")

    def test_tampered_source_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "integration"
            shutil.copytree(hackasandbox.SOURCE_ROOT, root)
            (root / "source" / "README.md").write_text("changed")
            self.assertEqual(hackasandbox.status(root)["source_status"], "unavailable")

    def test_tampered_manifest_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "integration"
            root.mkdir()
            (root / "source-manifest.json").write_text('{"files":{}}')
            self.assertEqual(hackasandbox.status(root)["source_status"], "unavailable")

    def test_symlink_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "integration"
            shutil.copytree(hackasandbox.SOURCE_ROOT, root)
            target = root / "source" / "README.md"
            other = root / "copy.md"
            target.rename(other)
            target.symlink_to(other)
            self.assertEqual(hackasandbox.status(root)["source_status"], "unavailable")
