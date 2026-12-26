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

    def test_stale_checkpoint_and_bad_passphrase(self):
        with self.assertRaisesRegex(ValueError, "checkpoint"):
            self.restore("r", expect=("sp@x.io", 2, "0" * 64))
        self.assertFalse(pathlib.Path(self.d, "r.db").exists())
        with self.assertRaises(ValueError):
            self.restore("s", pw="a different passphrase")

    def test_database_name_is_validated(self):
        with self.assertRaises(ValueError):
            backup.restore_postgres("postgresql://x/y", self.d, "a; DROP DATABASE y", PW)
