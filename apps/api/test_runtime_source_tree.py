"""Real Git object fixtures for the offline archive source-tree verifier."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from runtime_bundle import write_zip
from verify_runtime_source_tree import verify_source_tree


class RuntimeSourceTree(unittest.TestCase):
    def test_real_git_trees_modes_and_generated_payload(self):
        for kind, algorithm, generated in (("bugython", "sha256", "apps/web/dist/index.html"),
                                           ("hackasandbox", "sha1", "_site/index.html")):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                source = root / "source"
                source.mkdir()
                def git(*args):
                    return subprocess.check_output(["git", "-C", str(source), *args], text=True).strip()
                git("init", "--quiet", "--object-format=" + algorithm)
                (source / "a").mkdir()
                (source / "a" / "item").write_text("nested")
                (source / "a.txt").write_text("sort adjacent")
                (source / "setup.sh").write_text("#!/bin/sh\nexit 0\n")
                (source / "setup.sh").chmod(0o755)
                git("add", ".")
                tree = git("write-tree")
                commit = "a" * (64 if algorithm == "sha256" else 40)
                entries = {str(p.relative_to(source)): p for p in source.rglob("*")
                           if p.is_file() and ".git" not in p.parts}
                artifact = root / "generated"
                artifact.write_text("generated harmless payload")
                entries[generated] = artifact
                entries["runtime/cache"] = artifact
                archive = root / "runtime.zip"
                meta = {"schema": "offline-runtime-candidate.v1", "kind": kind, "commit": commit}
                digest = write_zip(archive, entries, meta)
                verified = verify_source_tree(archive, kind, commit, digest, tree)
                self.assertEqual(verified["verified_source_files"], 3)
                self.assertFalse(verified["production_release_authorized"])
                with self.assertRaisesRegex(ValueError, "source Git tree mismatch"):
                    verify_source_tree(archive, kind, commit, digest, "0" * len(tree))
                (source / "setup.sh").chmod(0o644)
                changed = write_zip(archive, entries, meta)
                # A perfectly self-consistent archive is still not the pinned source tree.
                with self.assertRaisesRegex(ValueError, "source Git tree mismatch"):
                    verify_source_tree(archive, kind, commit, changed, tree)
                with self.assertRaises(ValueError):
                    verify_source_tree(archive, kind, commit, digest, tree)
