"""RC25/RC27: signed tenant checkpoints with rollback and rewrite detection."""
import json

import app
import test_security as base


class Checkpoints(base.Sec):
    def make(self, token=None):
        st, c = self.q("/checkpoints", {}, token or self.sp)
        self.assertEqual(st, 201)
        return c

    def test_checkpoint_matches_the_chain_and_verifies(self):
        self.report("xss one")                     # produces events for the tenant
        c = self.make()
        self.assertGreater(c["count"], 0)
        self.assertTrue(app.verify_receipt(c["receipt"]))
        st, v = self.q("/checkpoints/%d/verify" % c["id"], {}, self.sp)
        self.assertEqual(st, 200)
        self.assertTrue(v["valid"], v["problems"])
        self.assertEqual(v["behind"], 0)

    def test_rollback_is_detected(self):
        self.report("xss one")
        c = self.make()
        ev = self.s.export("sp@x.io")["events"]
        self.s.db.execute("DELETE FROM events WHERE tenant=? AND seq>?", ("sp@x.io", c["count"] - 1))
        self.s.db.commit()
        st, v = self.q("/checkpoints/%d/verify" % c["id"], {}, self.sp)
        self.assertFalse(v["valid"])
        self.assertIn("rollback", " ".join(v["problems"]))
        self.assertLess(v["live_count"], len(ev))

    def test_rewritten_history_is_detected(self):
        self.report("xss one")
        c = self.make()
        raw = self.s.db.execute("SELECT receipt FROM events WHERE tenant=? AND seq=?",
                                ("sp@x.io", c["count"])).fetchone()[0]
        rec = json.loads(raw)
        rec["sha256"] = "0" * 64
        self.s.db.execute("UPDATE events SET receipt=? WHERE tenant=? AND seq=?",
                          (json.dumps(rec), "sp@x.io", c["count"]))
        self.s.db.commit()
        v = self.q("/checkpoints/%d/verify" % c["id"], {}, self.sp)[1]
        self.assertFalse(v["valid"])
        self.assertIn("rewritten", " ".join(v["problems"]))

    def test_new_events_after_a_checkpoint_keep_it_valid(self):
        self.report("xss one")
        c = self.make()
        self.report("xss two")
        v = self.q("/checkpoints/%d/verify" % c["id"], {}, self.sp)[1]
        self.assertTrue(v["valid"], v["problems"])
        self.assertGreater(v["behind"], 0)

    def test_a_tampered_checkpoint_is_rejected(self):
        self.report("xss one")
        c = self.make()
        rec = json.loads(self.s.db.execute("SELECT receipt FROM checkpoints WHERE id=?", (c["id"],)).fetchone()[0])
        rec["payload"]["count"] = rec["payload"]["count"] + 5
        self.s.db.execute("UPDATE checkpoints SET receipt=? WHERE id=?", (json.dumps(rec), c["id"]))
        self.s.db.commit()
        v = self.q("/checkpoints/%d/verify" % c["id"], {}, self.sp)[1]
        self.assertFalse(v["valid"])
        self.assertIn("signature", " ".join(v["problems"]))

    def test_tenant_isolation(self):
        self.report("xss one")
        c = self.make()
        self.s.create_user("o@x.io", base.PW, "sponsor")
        other = self.s.login("o@x.io", base.PW)
        self.assertEqual(self.q("/checkpoints/%d/verify" % c["id"], {}, other)[0], 403)
        self.assertEqual(self.q("/checkpoints", t=other)[1]["checkpoints"], [])
        self.assertEqual(self.q("/checkpoints", {}, self.h)[0], 403)


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Checkpoints, _n, None)
