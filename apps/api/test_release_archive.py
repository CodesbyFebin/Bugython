"""Offline release-integrity tests: ephemeral keys and harmless generated fixtures."""
import copy
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import verify_release_archive as verifier
import build_release


class ReleaseArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "release.zip"
        self.key = Ed25519PrivateKey.generate()
        self.pub = self.key.public_key().public_bytes_raw().hex()
        self.files = {"README.md": b"harmless fixture", "docs/sbom.cdx.json": b"{}",
                      "apps/api/workloads_catalog.json": b"{}"}
        rows = [{"path": k, "sha256": verifier.digest(v), "bytes": len(v)} for k, v in sorted(self.files.items())]
        self.payload = {"schema": "bugython.provenance.v1", "v": 2,
                        "product": "Bugython Ultimate 4.0 MAX PRO", "version": "4.0.0-maxpro",
                        "commit": "a" * 64, "created": "2026-01-01T00:00:00Z",
                        "kid": self.pub[:16], "files": rows, "file_count": len(rows),
                        "files_digest": verifier.digest(verifier.canonical(rows)),
                        "sbom_sha256": verifier.digest(b"{}"), "catalog_digest": verifier.digest(b"{}")}

    def envelope(self):
        raw = verifier.canonical(self.payload)
        return {"payload": copy.deepcopy(self.payload), "sha256": verifier.digest(raw),
                "signature": self.key.sign(raw).hex(), "signing": "Ed25519", "public_key": self.pub}

    def make(self, files=None, signed=None, checksum=None, extra=None):
        contents = dict(self.files if files is None else files)
        contents["release/provenance.signed.json"] = json.dumps(signed or self.envelope()).encode()
        contents["SHA256SUMS"] = (checksum if checksum is not None else
            "".join(verifier.digest(v) + "  " + k + "\\n" for k, v in sorted(contents.items()))).encode()
        with zipfile.ZipFile(self.path, "w") as z:
            for k, v in contents.items():
                z.writestr("release/" + k, v)
            if extra:
                z.writestr(*extra)

    def test_valid_integrity_and_pin(self):
        self.make()
        result = verifier.verify(self.path)
        self.assertEqual(result["signer"], "embedded key only")
        self.assertFalse(result["runtime_qualified"])
        self.assertFalse(result["release_approved"])
        self.assertEqual(result["signed_files"], 3)
        self.assertEqual(verifier.verify(self.path, self.pub)["signer"], "matches independent pin")

    def test_wrong_pin(self):
        self.make()
        with self.assertRaisesRegex(ValueError, "signing key mismatch"):
            verifier.verify(self.path, "0" * 64)

    def test_signed_source_modified_with_recomputed_checksums(self):
        self.make(files={**self.files, "README.md": b"altered"})
        with self.assertRaisesRegex(ValueError, "signed file mismatch"):
            verifier.verify(self.path)

    def test_unsigned_source(self):
        self.make(files={**self.files, "extra.txt": b"extra"})
        with self.assertRaisesRegex(ValueError, "unsigned or missing"):
            verifier.verify(self.path)

    def test_unsigned_verification_note_is_reported(self):
        self.make(files={**self.files, "release/VERIFICATION.txt": b"not an attestation"})
        self.assertEqual(verifier.verify(self.path)["unsigned_notes"], ["release/VERIFICATION.txt"])

    def test_missing_checksums(self):
        self.make(checksum="")
        with self.assertRaisesRegex(ValueError, "coverage mismatch"):
            verifier.verify(self.path)

    def test_wrong_signature(self):
        signed = self.envelope()
        signed["signature"] = "00" * 64
        self.make(signed=signed)
        with self.assertRaises(InvalidSignature):
            verifier.verify(self.path)

    def test_inconsistent_signed_file_count(self):
        self.payload["file_count"] += 1
        self.make()
        with self.assertRaisesRegex(ValueError, "count or digest"):
            verifier.verify(self.path)

    def test_inconsistent_signed_sbom_digest(self):
        self.payload["sbom_sha256"] = "0" * 64
        self.make()
        with self.assertRaisesRegex(ValueError, "sbom_sha256 mismatch"):
            verifier.verify(self.path)

    def test_path_traversal(self):
        self.make(extra=("release/../outside", b"x"))
        with self.assertRaisesRegex(ValueError, "unsafe"):
            verifier.verify(self.path)

    def test_multiple_roots(self):
        self.make(extra=("other/README.md", b"x"))
        with self.assertRaisesRegex(ValueError, "multiple archive roots"):
            verifier.verify(self.path)

    def test_duplicate_entries(self):
        self.make(extra=("release/README.md", b"x"))
        with self.assertRaisesRegex(ValueError, "duplicate archive"):
            verifier.verify(self.path)

    def test_sensitive_runtime_paths_are_denied(self):
        for path in ("release/.env", "release/data.sqlite3", "release/keys/signing.key.ring"):
            with self.subTest(path=path):
                self.make(extra=(path, b"test-only"))
                with self.assertRaisesRegex(ValueError, "unsafe"):
                    verifier.verify(self.path)

    def test_agentgit_runtime_storage_is_excluded_from_extracted_release_tree(self):
        root = Path(self.tmp.name) / "tree"
        (root / "apps/api/git-data/tenant/repo.git/objects").mkdir(parents=True)
        (root / "apps/api/git-data/tenant/repo.git/objects/object").write_bytes(b"runtime-only")
        (root / "README.md").write_text("source", encoding="utf-8")
        self.assertEqual(build_release.files(str(root)), ["README.md"])
        self.assertFalse(verifier.safe_path("apps/api/git-data/tenant/repo.git/objects/object"))

    def test_casefold_collision_is_denied(self):
        self.make(extra=("release/readme.md", b"duplicate on case-insensitive filesystems"))
        with self.assertRaisesRegex(ValueError, "colliding"):
            verifier.verify(self.path)

    def test_file_directory_collision_is_denied(self):
        self.make(extra=("release/README.md/child", b"collision"))
        with self.assertRaisesRegex(ValueError, "file/directory collision"):
            verifier.verify(self.path)

    def test_duplicate_json_fields(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON"):
            verifier.parse_json(b'{"x":1,"x":2}')


if __name__ == "__main__":
    unittest.main()
