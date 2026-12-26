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

    def test_archive_is_reproducible(self):
        import build_release
        root = self.tree()
        a, d1, n1 = build_release.build(root, "probe.zip", tempfile.mkdtemp())
        b, d2, n2 = build_release.build(root, "probe.zip", tempfile.mkdtemp())
        self.assertEqual(d1, d2)
        self.assertEqual(n1, n2)
        with open(a + ".sha256") as fh:
            self.assertIn(d1, fh.read())


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Provenance, _n, None)
