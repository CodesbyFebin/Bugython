"""Harmless synthetic archive regression fixture, not runtime qualification."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from runtime_bundle import write_zip
from verify_runtime_pair import verify_pair


class RuntimePair(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.file = self.root / "fixture"
        self.file.write_bytes(b"harmless fixture")
        self.bug = self.archive("bugython", "a" * 64)
        self.hs = self.archive("hackasandbox", "b" * 40)

    def archive(self, kind, commit):
        path = self.root / (kind + commit + ".zip")
        sha = write_zip(path, {"fixture": self.file},
                        {"schema":"offline-runtime-candidate.v1","kind":kind,"commit":commit})
        return path, commit, sha

    def test_pair_distinct_formats_and_repeatability(self):
        first = verify_pair(self.bug, self.hs)
        self.assertEqual(first, verify_pair(self.bug, self.hs, first["pair_sha256"]))
        self.assertEqual([p["git_object_format"] for p in first["record"]["products"]],
                         ["sha256", "sha1"])
        self.assertFalse(first["record"]["integrated_execution_authorized"])

    def test_reject_wrong_hash_or_commit(self):
        for bug in [(self.bug[0], self.bug[1], "f"*64),
                    (self.bug[0], "c"*64, self.bug[2]),
                    (self.bug[0], "a"*40, self.bug[2])]:
            with self.subTest(bug=bug):
                with self.assertRaises(ValueError):
                    verify_pair(bug, self.hs)

    def test_reject_cross_product_archive_even_if_pinned(self):
        with self.assertRaises(ValueError):
            verify_pair(self.archive("hackasandbox", "a"*64), self.hs)

    def test_reject_swapped_products(self):
        with self.assertRaises(ValueError):
            verify_pair(self.hs, self.bug)

    def test_reject_replayed_pair_pin(self):
        original = verify_pair(self.bug, self.hs)
        newer = self.archive("hackasandbox", "d"*40)
        with self.assertRaises(ValueError):
            verify_pair(self.bug, newer, original["pair_sha256"])

    def test_reject_tampered_archive(self):
        with self.hs[0].open("ab") as f:
            f.write(b"trailing tamper")
        with self.assertRaises(ValueError):
            verify_pair(self.bug, self.hs)
