import os, subprocess, sys, tempfile, unittest
os.environ.setdefault("BUGYTHON_KEY_PASS", "test-pass")
import app, backup
PW = "a long test passphrase"

class Interrupted(unittest.TestCase):
    def setUp(self):
        if app.Store.__name__ == "PgStore":
            self.skipTest("sqlite file recovery; tests/backup_restore.py covers PostgreSQL")
        self.d = tempfile.mkdtemp(); old = app.KEY_PATH; app.KEY_PATH = self.d + "/k"; self.addCleanup(setattr, app, "KEY_PATH", old)
        s = app.Store(self.d + "/db"); self.cp = []
        for who in ("a", "b"):
            s.create_user(who + "@x.io", "pw123456", "sponsor")
            sp = s.user_for_token(s.login(who + "@x.io", "pw123456"))
            s.create_challenge(sp, who, "t", "Web", "lab.test", 1); s.approve(who)
            ev = s.export(who + "@x.io")["events"]; self.cp.append((who + "@x.io", len(ev), ev[-1]["sha256"]))
        self.bak = self.d + "/bak"; backup.backup_sqlite(self.d + "/db", app.KEY_PATH, self.bak, PW)

    def test_every_tenant_needs_a_checkpoint(self):
        with self.assertRaisesRegex(ValueError, "no checkpoint for: b@x.io"):
            backup.restore_sqlite(self.bak, self.d + "/n", self.d + "/nk", PW, self.cp[:1])

    def test_killed_between_renames(self):
        db, key = self.d + "/r", self.d + "/rk"
        code = ("import os,backup\nreal=os.replace\ndef die(a,b): real(a,b); os._exit(9)\nos.replace=die\n"
                f"backup.restore_sqlite({self.bak!r},{db!r},{key!r},{PW!r},{self.cp!r})")
        r = subprocess.run([sys.executable, "-c", code], cwd=os.path.dirname(os.path.abspath(backup.__file__)))
        self.assertEqual(r.returncode, 9)
        self.assertTrue(os.path.exists(key + ".ring")); self.assertFalse(os.path.exists(db))
        with self.assertRaisesRegex(ValueError, "interrupted restore"): app.Store(db)
        backup.restore_sqlite(self.bak, db, key, PW, self.cp)
        app.Store(db)
        self.assertFalse(os.path.exists(db + ".restoring"))
        self.assertFalse([n for n in os.listdir(self.d) if n.startswith(".bbrestore-")])
