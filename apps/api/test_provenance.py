"""RC30: signed provenance and a reproducible archive."""
import hashlib, os, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import provenance
import test_security as base


class Provenance(base.Sec):
    def tree(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "docs"))
        open(os.path.join(d, "a.txt"), "w").write("alpha\n")
        open(os.path.join(d, "docs", "b.md"), "w").write("# beta\n")
        return d

    def test_sign_and_verify(self):
        root = self.tree()
        signed = provenance.sign(provenance.manifest(root, commit="c" * 40, created="2026-01-01T00:00:00Z"))
        ok, problems = provenance.verify(signed, root)
        self.assertTrue(ok, problems)
        self.assertEqual(signed["payload"]["file_count"], 2)
        self.assertEqual(signed["payload"]["commit"], "c" * 40)
        self.assertTrue(provenance.verify(signed, root, signed["public_key"])[0])

    def test_changed_added_and_missing_files_are_detected(self):
        root = self.tree()
        signed = provenance.sign(provenance.manifest(root, commit="c" * 40, created="x"))
        open(os.path.join(root, "a.txt"), "w").write("changed\n")
        ok, problems = provenance.verify(signed, root)
        self.assertFalse(ok)
        self.assertIn("changed file: a.txt", problems)
        open(os.path.join(root, "extra.txt"), "w").write("new\n")
        ok, problems = provenance.verify(signed, root)
        self.assertIn("unlisted file: extra.txt", problems)
        os.remove(os.path.join(root, "docs", "b.md"))
        ok, problems = provenance.verify(signed, root)
        self.assertIn("missing file: docs/b.md", problems)

    def test_wrong_key_is_rejected(self):
        root = self.tree()
        signed = provenance.sign(provenance.manifest(root, commit="c" * 40, created="x"))
        other = "00" * 32
        ok, problems = provenance.verify(signed, root, pubkey=other)
        self.assertFalse(ok)
        self.assertIn("signature is invalid", problems)

    def test_edited_manifest_breaks_the_digest(self):
        root = self.tree()
        signed = provenance.sign(provenance.manifest(root, commit="c" * 40, created="x"))
        signed["payload"]["files"][0]["sha256"] = "0" * 64
        ok, problems = provenance.verify(signed, root)
        self.assertFalse(ok)
        self.assertTrue(any("files_digest" in p or "changed file" in p for p in problems), problems)

    def test_extracted_source_excludes_local_runtime_secrets(self):
        import build_release, pathlib, zipfile
        root = pathlib.Path(self.tree())
        for name in (".env", "live.key.ring", "data.sqlite3", "server.pem"):
            (root / name).write_text("test-only, never ship")
        (root / ".env.example").write_text("NAME=")
        path, _, _ = build_release.build(str(root), "preview.zip", tempfile.mkdtemp())
        with zipfile.ZipFile(path) as archive:
            self.assertIn("preview/.env.example", archive.namelist())
            self.assertNotIn("preview/.env", archive.namelist())
            for entry in archive.namelist():
                self.assertNotIn("live.key.ring", entry)
                self.assertNotIn("data.sqlite3", entry)
                self.assertNotIn("server.pem", entry)

    def test_archive_is_reproducible(self):
        import build_release
        root = self.tree()
        a, d1, n1 = build_release.build(root, "probe.zip", tempfile.mkdtemp())
        b, d2, n2 = build_release.build(root, "probe.zip", tempfile.mkdtemp())
        self.assertEqual(d1, d2)
        self.assertEqual(n1, n2)
        with open(a + ".sha256") as fh:
            self.assertIn(d1, fh.read())

    def test_checkout_excludes_untracked_secrets_and_archive_outputs(self):
        import build_release, pathlib, subprocess, zipfile
        root = pathlib.Path(self.tree())
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "add", "a.txt", "docs/b.md"], check=True)
        (root / ".env").write_text("TEST_ONLY_SECRET=do-not-package")
        (root / "live.key.ring").write_text("TEST_ONLY_KEY=do-not-package")
        out = root / "release"
        path, d1, _ = build_release.build(str(root), "preview.zip", str(out))
        _, d2, _ = build_release.build(str(root), "preview.zip", str(out))
        self.assertEqual(d1, d2)
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(set(archive.namelist()), {"preview/a.txt", "preview/docs/b.md", "preview/SHA256SUMS"})
        self.assertEqual([f["path"] for f in provenance.tree_files(str(root))], ["a.txt", "docs/b.md"])

    def test_extracted_tree_archive_does_not_include_itself_or_checksum(self):
        import build_release, pathlib, zipfile
        root = pathlib.Path(self.tree())
        (root / "SHA256SUMS").write_text("previous package metadata")
        path, d1, _ = build_release.build(str(root), "preview.zip", str(root / "release"))
        _, d2, _ = build_release.build(str(root), "preview.zip", str(root / "release"))
        self.assertEqual(d1, d2)
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(set(archive.namelist()), {"preview/a.txt", "preview/docs/b.md", "preview/SHA256SUMS"})


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Provenance, _n, None)
