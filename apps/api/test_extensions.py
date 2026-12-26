"""HTTP-level tests for the next 10 modules (extensions.py)."""
import json
import app as app_mod
import test_security as base


class Ext(base.Sec):
    # ---- TeamSpace
    def test_team_create_invite_accept(self):
        st, t = self.q("/teams", {"name": "Kochi Crew"}, self.h)
        self.assertEqual(st, 201)
        self.s.create_user("h2@x.io", base.PW, "hunter")
        h2 = self.s.login("h2@x.io", base.PW)
        st, inv = self.q("/teams/invite", {"team_id": t["id"], "email": "h2@x.io"}, self.h)
        self.assertEqual(st, 201)
        self.assertEqual(self.q("/teams/invite", {"team_id": t["id"], "email": "z@x.io"}, h2)[0], 403)
        self.assertEqual(self.q("/teams/accept", {"code": inv["code"]}, h2)[0], 200)
        teams = self.q("/teams", t=h2)[1]["teams"]
        self.assertEqual(len(teams), 1)
        self.assertEqual(len(teams[0]["members"]), 2)

    # ---- ComplianceCenter
    def test_compliance_controls_staff_only(self):
        self.assertEqual(self.q("/compliance", t=self.h)[0], 403)
        st, body = self.q("/compliance", t=self.sp)
        self.assertEqual(st, 200)
        self.assertEqual(body["total"], 6)
        self.assertTrue(all(c["ok"] for c in body["controls"]), body["controls"])

    # ---- DisclosureCenter
    def test_disclosure_workflow(self):
        self.report("xss one")
        self.assertEqual(self.q("/disclosures", {"submission_id": 1, "advisory": "draft text"}, self.sp)[0], 400)  # pending
        self.decide(1, 50)
        st, d = self.q("/disclosures", {"submission_id": 1, "advisory": "advisory"}, self.sp)
        self.assertEqual(st, 201)
        self.assertEqual(d["state"], "draft")
        for want in ("sponsor_notified", "embargoed", "published"):
            st, out = self.q("/disclosures/advance", {"id": d["id"]}, self.sp)
            self.assertEqual((st, out["state"]), (200, want))
        self.assertEqual(self.q("/disclosures/advance", {"id": d["id"]}, self.sp)[0], 400)

    # ---- DisputeCourt
    def test_dispute_and_separation_of_duties(self):
        self.report("xss one"); self.decide(1, 50)
        st, d = self.q("/disputes", {"submission_id": 1, "reason": "the duplicate claim is wrong"}, self.h)
        self.assertEqual(st, 201)
        # the judge who decided the report cannot decide its appeal
        self.assertEqual(self.q("/disputes/decide", {"id": d["id"], "outcome": "overturned"}, self.j)[0], 403)
        self.s.create_user("j2@x.io", base.PW, "judge", "sp@x.io")
        j2 = self.s.login("j2@x.io", base.PW)
        st, out = self.q("/disputes/decide", {"id": d["id"], "outcome": "overturned"}, j2)
        self.assertEqual((st, out["outcome"]), (200, "overturned"))

    # ---- ProofVault
    def test_vault_roundtrip_and_tenant_isolation(self):
        self.report("xss one")
        st, v = self.q("/vault", {"submission_id": 1, "name": "poc.txt", "content": "secret poc body"}, self.h)
        self.assertEqual(st, 201)
        st, out = self.q("/vault/reveal", {"id": v["id"]}, self.h)
        self.assertEqual((st, out["content"]), (200, "secret poc body"))
        # ciphertext is not the plaintext
        blob = self.s.db.execute("SELECT ciphertext FROM vault WHERE id=?", (v["id"],)).fetchone()[0]
        self.assertNotIn(b"secret poc body", bytes(blob))
        # another tenant's sponsor cannot reveal
        self.s.create_user("o@x.io", base.PW, "sponsor")
        other = self.s.login("o@x.io", base.PW)
        self.assertEqual(self.q("/vault/reveal", {"id": v["id"]}, other)[0], 403)

    # ---- ReplayLab
    def test_replay_package_signs_and_verifies(self):
        self.report("xss one"); self.decide(1, 50)
        st, out = self.q("/replay/package", {"submission_id": 1}, self.j)
        self.assertEqual(st, 201)
        self.assertFalse(out["package"]["payload"]["executes_code"])
        self.assertTrue(self.q("/replay/verify", {"package": out["package"]}, self.j)[1]["verified"])
        bad = json.loads(json.dumps(out["package"])); bad["payload"]["submission_id"] = 99
        self.assertFalse(self.q("/replay/verify", {"package": bad}, self.j)[1]["verified"])

    # ---- TrustGraph
    def test_trust_graph_and_admin_revoke(self):
        st, t = self.q("/trust", t=self.h)
        self.assertEqual(st, 200)
        self.assertEqual(len(t["keys"]), 1)
        self.assertFalse(t["keys"][0]["revoked"])
        self.assertEqual(self.q("/trust/revoke", {"kid": t["active"]}, self.sp)[0], 403)
        self.s.create_user("a@x.io", base.PW, "admin")
        admin = self.s.login("a@x.io", base.PW)
        old = t["active"]
        self.assertEqual(self.q("/trust/revoke", {"kid": old}, admin)[0], 400)   # cannot revoke the active key
        app_mod.rotate_key()
        st, out = self.q("/trust/revoke", {"kid": old}, admin)
        self.assertEqual((st, out["revoked"]), (200, True))
        keys = {k["kid"]: k for k in self.q("/trust", t=self.h)[1]["keys"]}
        self.assertTrue(keys[old]["revoked"])

    # ---- Hackbot AI (non-LLM baseline)
    def test_hackbot_baseline_assessment(self):
        self.report("Reflected XSS in the search parameter")
        st, a = self.q("/hackbot/assess", {"submission_id": 1}, self.j)
        self.assertEqual(st, 201)
        self.assertFalse(a["llm"])
        self.assertEqual(a["engine"], "deterministic-rule-baseline-v1")
        self.assertIn("quality", a)
        self.assertEqual(self.q("/hackbot/assess", {"submission_id": 1}, self.h)[0], 403)

    # ---- AI Security Arena
    def test_arena_run_over_human_decisions(self):
        self.report("Reflected XSS in the search parameter"); self.decide(1, 50)
        st, out = self.q("/arena/run", {}, self.j)
        self.assertEqual(st, 201)
        self.assertEqual(out["n"], 1)
        self.assertIn("agreement", out)

    # ---- ModelBench
    def test_modelbench_frozen_dataset(self):
        st, out = self.q("/bench/run", {}, self.h)
        self.assertEqual(st, 201)
        self.assertEqual(out["n"], 200)
        self.assertGreaterEqual(out["accuracy"], 0.8)
        self.assertFalse(out["llm"])
        self.assertEqual(self.q("/bench", t=self.h)[1]["dataset_size"], 200)


for _name in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Ext, _name, None)  # do not rerun inherited tests
