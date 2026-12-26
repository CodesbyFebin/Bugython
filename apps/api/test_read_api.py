"""Tests for the read API added for the SPA (stats, ledger, audit, events, challenge flags)."""
import json
import app
import test_security as base


class ReadApi(base.Sec):
    def test_challenges_carry_authorization_and_join_flags(self):
        st, ch = self.q("/challenges", t=self.h)
        self.assertEqual(st, 200)
        self.assertEqual(len(ch), 1)
        self.assertTrue(ch[0]["authorized"])
        self.assertFalse(ch[0]["joined"])
        self.q("/join", {"challenge_id": "A"}, self.h)
        self.assertTrue(self.q("/challenges", t=self.h)[1][0]["joined"])

    def test_stats_are_real_counts(self):
        self.report("xss one"); self.decide(1, 50)
        st, s = self.q("/stats", t=self.j)
        self.assertEqual(st, 200)
        self.assertEqual(s["total_submissions"], 1)
        self.assertEqual(s["submissions"].get("validated"), 1)
        self.assertEqual(s["ledger_total_inr"], 50)
        # hunter sees only their own scope
        _, hs = self.q("/stats", t=self.h)
        self.assertEqual(hs["total_submissions"], 1)

    def test_ledger_scoped_to_tenant_and_owner(self):
        self.report("xss one"); self.decide(1, 50)
        _, sp = self.q("/ledger", t=self.sp)
        _, hu = self.q("/ledger", t=self.h)
        self.assertEqual(len(sp), 1); self.assertEqual(sp[0]["amount_inr"], 50)
        self.assertEqual(len(hu), 1)
        # a second sponsor in another tenant sees nothing
        self.s.create_user("o@x.io", base.PW, "sponsor")
        _, other = self.q("/ledger", t=self.s.login("o@x.io", base.PW))
        self.assertEqual(other, [])

    def test_audit_admin_only(self):
        self.assertEqual(self.q("/audit", t=self.sp)[0], 403)
        self.assertEqual(self.q("/audit", t=self.h)[0], 403)
        self.s.create_user("a@x.io", base.PW, "admin")
        tok = self.s.login("a@x.io", base.PW)
        st, rows = self.q("/audit", t=tok)
        self.assertEqual(st, 200); self.assertTrue(len(rows) >= 1)

    def test_events_tenant_log_and_head(self):
        self.report("xss one"); self.decide(1, 50)
        st, ev = self.q("/events", t=self.sp)
        self.assertEqual(st, 200)
        self.assertEqual(ev["count"], len(ev["events"]))
        self.assertEqual(ev["head"], ev["events"][-1]["sha256"])
        self.assertTrue(app.verify_events(ev["events"], None, ev["count"], ev["head"]))
        self.assertEqual(self.q("/events", t=self.h)[0], 403)

    def test_admin_stats_and_ledger(self):
        self.report("xss one"); self.decide(1, 50)
        self.s.create_user("a@x.io", base.PW, "admin")
        tok = self.s.login("a@x.io", base.PW)
        st, s = self.q("/stats", t=tok)
        self.assertEqual(st, 200)
        self.assertEqual(s["total_submissions"], 1)
        self.assertEqual(s["ledger_total_inr"], 50)
        self.assertEqual(self.q("/ledger", t=tok)[0], 200)

    def test_unauthenticated_reads_rejected(self):
        for p in ("/me", "/challenges", "/submissions", "/stats", "/ledger", "/events", "/audit"):
            self.assertEqual(self.q(p)[0], 401, p)


for _name in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(ReadApi, _name, None)  # do not rerun inherited tests
