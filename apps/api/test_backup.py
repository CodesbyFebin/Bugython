"""The backup review's four recovery tests, adapted to the merged API.

The archive's test_backup.py called backup.backup()/backup.restore(); the merged
module names them backup_sqlite()/restore_sqlite() and, per G01, requires the
independent checkpoint on every restore (the checkpoint is read in make()).
"""
import os, pathlib, app, backup
import test_workflow as w

PW = "a long backup passphrase"


class Recovery(w.base.Sec):
    def setUp(self):
        super().setUp()
        if getattr(self.s, "is_pg", False):
            self.skipTest("sqlite backup file format — the PostgreSQL suite covers pg_dump backup separately")

    def make(self):
        self.report(); self.decide(); self.bak = self.path + ".bbk"
        backup.backup_sqlite(self.path, app.KEY_PATH, self.bak, PW)
        ev = self.s.export("sp@x.io")["events"]
        self.expect = ["sp@x.io", len(ev), ev[-1]["sha256"]]

    def to(self, name, pw=PW, expect=None):
        d = os.path.dirname(self.path)
        return d + "/" + name, backup.restore_sqlite(self.bak, d + "/" + name, d + "/" + name + ".key", pw,
                                                     self.expect if expect is None else expect)

    def test_restore_into_fresh_database(self):
        self.make(); ev = self.s.export("sp@x.io")["events"]
        db, rep = self.to("new.db", expect=["sp@x.io", len(ev), ev[-1]["sha256"]])
        self.assertEqual((rep["rewards_inr"], rep["unverified_receipts"]), (50, 0))
        app.KEY_PATH = db + ".key"; s = app.Store(db)
        self.assertEqual(s.export("sp@x.io")["events"], ev)
        self.assertIsNone(s.user_for_token(self.h)); self.assertTrue(s.login("h@x.io", w.base.PW))

    def test_rejects_bad_input_and_overwrite(self):
        self.make(); self.to("a.db")
        with self.assertRaises(ValueError): self.to("a.db")
        with self.assertRaises(ValueError): self.to("b.db", pw="wrong passphrase!!")
        p = pathlib.Path(self.bak); raw = bytearray(p.read_bytes()); raw[-1] ^= 1; p.write_bytes(raw)
        with self.assertRaises(ValueError): self.to("c.db")
        self.assertFalse(os.path.exists(os.path.dirname(self.path) + "/c.db"))
        self.assertNotIn(b"sp@x.io", bytes(raw))

    def test_stale_backup_fails_checkpoint(self):
        self.make()
        self.q("/fix", dict(submission_id=1, commit="abc1234"), self.sp)
        ev = self.s.export("sp@x.io")["events"]
        with self.assertRaises(ValueError): self.to("d.db", expect=["sp@x.io", len(ev), ev[-1]["sha256"]])

    def test_missing_event_blocks_restore(self):
        self.report(); self.decide()
        self.s.db.execute("DELETE FROM events WHERE seq=2"); self.s.db.commit()
        self.bak = self.path + ".bbk"; backup.backup_sqlite(self.path, app.KEY_PATH, self.bak, PW)
        ev = self.s.export("sp@x.io")["events"]
        with self.assertRaises(ValueError): self.to("e.db", expect=["sp@x.io", len(ev), ev[-1]["sha256"]])

    def test_checkpoint_required_by_default(self):
        self.make()
        d = os.path.dirname(self.path)
        with self.assertRaises(ValueError):
            backup.restore_sqlite(self.bak, d + "/f.db", d + "/f.key", PW)      # no checkpoint -> refused
        self.assertFalse(os.path.exists(d + "/f.db"))


for _n in [n for n in dir(w.base.Sec) if n.startswith("test_")]:
    setattr(Recovery, _n, None)
