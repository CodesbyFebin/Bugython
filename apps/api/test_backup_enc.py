"""The 3.0.1 variant's encrypted-backup tests, adapted to the merged backup API.

The 3.0.1 archive (files.zip) shipped the same repo with a different backup
module (directory format, HMAC manifest, encrypted pg_dump). Its four tests are
kept here against the merged API: file format is now one encrypted file and the
passphrase is an argument, the rest of the intent is unchanged.
"""
import json, os, pathlib, tempfile, unittest
from unittest.mock import patch

os.environ.setdefault("BUGYTHON_KEY_PASS", "test-pass")
import app, backup

PW = "a long test passphrase"


class Encrypted(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        old = app.KEY_PATH
        app.KEY_PATH = self.d + "/k"
        self.addCleanup(setattr, app, "KEY_PATH", old)
        s = self.s = app.Store(self.d + "/db")
        if getattr(s, "is_pg", False):
            self.skipTest("sqlite backup file format — PostgreSQL backup is covered by tests/backup_restore.py")
        s.create_user("sp@x.io", "pw123456", "sponsor")
        sp = s.user_for_token(s.login("sp@x.io", "pw123456"))
        s.create_challenge(sp, "A", "t", "Web", "lab.test", 100)
        s.approve("A")
        app.public_hex()
        ev = s.export("sp@x.io")["events"]
        self.expect = ("sp@x.io", len(ev), ev[-1]["sha256"])
        self.out = self.d + "/bak.bbk"
        with patch.object(backup, "CHUNK", 4096):
            backup.backup_sqlite(self.d + "/db", app.KEY_PATH, self.out, PW)

    def restore(self, name, pw=PW, expect=None, **kw):
        with patch.object(backup, "CHUNK", 4096):
            return backup.restore_sqlite(self.out, self.d + "/" + name + ".db", self.d + "/" + name + ".key",
                                         pw, expect=self.expect if expect is None else expect, **kw)

    def test_no_plaintext_and_round_trip(self):
        self.assertNotIn(b"sp@x.io", pathlib.Path(self.out).read_bytes())
        rep = self.restore("r")
        self.assertTrue(pathlib.Path(self.d, "r.db").exists())
        self.assertEqual(rep["unverified_receipts"], 0)
        with self.assertRaises(ValueError):
            self.restore("r")                                     # refuses to overwrite

    def test_truncation_and_tamper(self):
        raw = pathlib.Path(self.out).read_bytes()
        pathlib.Path(self.out + ".trunc").write_bytes(raw[:4096 + 16])
        with patch.object(backup, "CHUNK", 4096):
            with self.assertRaises(ValueError):
                backup.restore_sqlite(self.out + ".trunc", self.d + "/t.db", self.d + "/t.key", PW, expect=self.expect)
        bad = bytearray(raw); bad[-1] ^= 1
        pathlib.Path(self.out + ".bad").write_bytes(bytes(bad))
        with self.assertRaises(ValueError):
            backup.restore_sqlite(self.out + ".bad", self.d + "/u.db", self.d + "/u.key", PW, expect=self.expect)

    def test_trailing_data_and_oversized_frame_rejected(self):
        raw = pathlib.Path(self.out).read_bytes()
        trailing = self.d + "/trailing.bbk"
        pathlib.Path(trailing).write_bytes(raw + b"not authenticated")
        oversized = self.d + "/oversized.bbk"
        # magic + salt + nonce, then unauthenticated 4-byte frame length
        pathlib.Path(oversized).write_bytes(raw[:33] + (backup.MAX_FRAME + 1).to_bytes(4, "big") + raw[37:])
        for name, path in (("trailing", trailing), ("oversized", oversized)):
            with self.assertRaises(ValueError):
                backup.restore_sqlite(path, self.d + "/" + name + ".db", self.d + "/" + name + ".key",
                                      PW, expect=self.expect)

    def test_stale_checkpoint_and_bad_passphrase(self):
        with self.assertRaisesRegex(ValueError, "checkpoint"):
            self.restore("r", expect=("sp@x.io", 2, "0" * 64))
        self.assertFalse(pathlib.Path(self.d, "r.db").exists())
        with self.assertRaises(ValueError):
            self.restore("s", pw="a different passphrase")


class PostgresKeyringFormat(unittest.TestCase):
    def test_database_name_is_validated(self):
        # This validation is backend-independent and must not be skipped by PgStore.
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "invalid database name"):
                backup.restore_postgres("postgresql://x/y", directory, "a; DROP DATABASE y", PW)

    def test_v3_encrypted_ring_and_v2_historical_compatibility(self):
        import io
        raw = b'{"synthetic_test_keyring":"historical evidence"}'
        with tempfile.TemporaryDirectory() as directory:
            folder = pathlib.Path(directory)
            (folder / "db.dump.enc").write_bytes(b"test-only encrypted-dump placeholder")
            for fmt, name in (("bb-backup-v2", "keyring.ring"), ("bb-backup-v3", "keyring.enc")):
                with open(folder / name, "wb") as out:
                    if fmt.endswith("v3"):
                        backup._encrypt_stream(io.BytesIO(raw), out, PW)
                    else:
                        out.write(raw)
                m = {"format": fmt, "kind": "postgres", "salt": os.urandom(16).hex(), "files": {}}
                for filename in ("db.dump.enc", name):
                    path = folder / filename
                    m["files"][filename] = {"sha256": backup._sha256(path), "bytes": path.stat().st_size}
                _, key = backup._keys(PW, bytes.fromhex(m["salt"]))
                m["mac"] = backup._mac(key, m)
                (folder / "manifest.json").write_text(json.dumps(m))
                verified = backup.verify_backup(directory, PW)
                self.assertEqual(backup._read_pg_keyring(directory, verified, PW), raw)
                if fmt.endswith("v3"):
                    self.assertNotIn(raw, (folder / name).read_bytes())
                    with self.assertRaises(ValueError):
                        backup._read_pg_keyring(directory, verified, "incorrect passphrase")
                with open(folder / name, "ab") as fh:
                    fh.write(b"tampered")
                with self.assertRaises(ValueError):
                    backup.verify_backup(directory, PW)
