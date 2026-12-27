"""HTTP-level tests for module pack 2 (extensions2.py)."""
import json
import test_security as base


class Ext2(base.Sec):
    # ---- AgentGovernance
    def test_agent_action_approval_with_signed_receipt(self):
        st, a = self.q("/agents/request", {"agent": "triage-bot", "action": "close duplicate", "subject": "report 1"}, self.sp)
        self.assertEqual(st, 201)
        self.assertEqual(a["state"], "pending")
        self.assertEqual(self.q("/agents/decide", {"id": a["id"], "decision": "approved"}, self.h)[0], 403)  # hunter cannot decide
        st, out = self.q("/agents/decide", {"id": a["id"], "decision": "approved"}, self.j)
        self.assertEqual(st, 200)
        self.assertEqual(out["state"], "approved")
        self.assertTrue(self.s and out["receipt"]["signature"])
        self.assertEqual(self.q("/agents/decide", {"id": a["id"], "decision": "rejected"}, self.j)[0], 400)

    # ---- CyberAcademy
    def test_academy_progress(self):
        st, ac = self.q("/academy", t=self.h)
        self.assertEqual(st, 200)
        self.assertEqual(len(ac["courses"]), 3)
        lesson = ac["courses"][0]["lessons"][0]["id"]
        self.assertFalse(ac["courses"][0]["lessons"][0]["done"])
        self.assertEqual(self.q("/academy/complete", {"lesson_id": lesson}, self.h)[0], 200)
        ac2 = self.q("/academy", t=self.h)[1]
        self.assertTrue(ac2["courses"][0]["lessons"][0]["done"])
        self.assertEqual(ac2["completed"], 1)

    # ---- CyberLab
    def test_hackasandbox_provenance_requires_auth(self):
        self.assertEqual(self.q("/labs")[0], 401)
        st, body = self.q("/labs", t=self.h)
        self.assertEqual(st, 200)
        self.assertEqual(body["execution"], "disabled")
        self.assertEqual(body["runtime"]["source_status"], "verified")
        self.assertFalse(body["runtime"]["runtime_connected"])
        self.assertEqual(body["runtime"]["verified_files"], 277)

    def test_lab_requires_authorized_joined_challenge(self):
        lab = self.q("/labs", t=self.h)[1]["labs"][0]["id"]
        self.assertEqual(self.q("/labs/start", {"lab_id": lab, "challenge_id": "A"}, self.h)[0], 403)  # not joined
        self.q("/join", {"challenge_id": "A"}, self.h)
        st, s = self.q("/labs/start", {"lab_id": lab, "challenge_id": "A"}, self.h)
        self.assertEqual(st, 201)
        self.assertEqual(s["execution"], "disabled")
        self.assertEqual(self.q("/labs/end", {"session_id": s["id"]}, self.h)[0], 200)
        self.assertEqual(self.q("/labs/end", {"session_id": s["id"]}, self.h)[0], 400)

    # ---- CampusLeague
    def test_campus_standings_from_ledger(self):
        self.q("/join", {"challenge_id": "A"}, self.h)
        self.report("xss one"); self.decide(1, 50)
        st, inst = self.q("/campus/institution", {"name": "Kochi College", "code": "KCH1"}, self.h)
        self.assertEqual(st, 201)
        self.s.create_user("h2@x.io", base.PW, "hunter")
        h2 = self.s.login("h2@x.io", base.PW)
        self.assertEqual(self.q("/campus/join", {"code": "KCH1"}, h2)[0], 200)
        rows = self.q("/campus", t=h2)[1]["institutions"]
        self.assertEqual(rows[0]["name"], "Kochi College")
        self.assertGreater(rows[0]["points"], 0)
        self.assertEqual(rows[0]["members"], 2)

    # ---- TalentHub
    def test_talent_profile_requires_consent(self):
        self.q("/talent/profile", {"headline": "API hunter", "skills": "API, crypto", "consent": False}, self.h)
        self.s.create_user("h2@x.io", base.PW, "hunter")
        h2 = self.s.login("h2@x.io", base.PW)
        self.assertEqual(self.q("/talent", t=h2)[1]["profiles"], [])
        self.q("/talent/profile", {"headline": "API hunter", "skills": "API, crypto", "consent": True}, self.h)
        profiles = self.q("/talent", t=h2)[1]["profiles"]
        self.assertEqual(len(profiles), 1)
        self.assertNotIn("h@x.io", json.dumps(profiles))
        self.assertTrue(profiles[0]["alias"].startswith("hunter-"))

    # ---- SponsorHub
    def test_sponsor_profile_and_admin_verification(self):
        self.assertEqual(self.q("/sponsorhub", t=self.h)[0], 403)
        self.assertEqual(self.q("/sponsorhub/profile", {"org_name": "Acme", "contact": "sec@acme.test"}, self.sp)[0], 200)
        self.assertEqual(self.q("/sponsorhub/verify", {"tenant": "sp@x.io"}, self.sp)[0], 403)
        self.s.create_user("a@x.io", base.PW, "admin")
        admin = self.s.login("a@x.io", base.PW)
        self.assertEqual(self.q("/sponsorhub/verify", {"tenant": "sp@x.io"}, admin)[0], 200)
        self.assertTrue(self.q("/sponsorhub", t=self.sp)[1]["verified"])

    # ---- ProgramMarketplace
    def test_marketplace_lists_authorized_live_programs(self):
        self.s.create_user("h2@x.io", base.PW, "hunter")
        h2 = self.s.login("h2@x.io", base.PW)
        m = self.q("/marketplace", t=h2)[1]
        self.assertEqual(len(m), 1)
        self.assertEqual(m[0]["id"], "A")
        self.s.create_challenge(self.s.user_for_token(self.sp), "B", "Pending", "Web", "lab2.test", 10)
        self.assertEqual([x["id"] for x in self.q("/marketplace", t=h2)[1]], ["A"])  # B not approved

    # ---- ResearcherContracts
    def test_contract_versions_and_acceptance(self):
        st, c1 = self.q("/contracts", {"title": "Terms", "body": "v1 text"}, self.sp)
        self.assertEqual((st, c1["version"]), (201, 1))
        st, c2 = self.q("/contracts", {"title": "Terms", "body": "v2 text"}, self.sp)
        self.assertEqual(c2["version"], 2)
        self.q("/join", {"challenge_id": "A"}, self.h)
        rows = self.q("/contracts", t=self.h)[1]
        self.assertEqual(len(rows), 2)
        self.assertFalse(rows[0]["accepted"])
        st, acc = self.q("/contracts/accept", {"contract_id": c2["id"]}, self.h)
        self.assertEqual((st, acc["accepted"]), (200, True))
        self.assertTrue(self.q("/contracts", t=self.h)[1][0]["accepted"])

    # ---- FundingCenter
    def test_funding_allocations(self):
        self.assertEqual(self.q("/funding", t=self.h)[0], 403)
        st, a = self.q("/funding/allocate", {"challenge_id": "A", "amount_inr": 500, "note": "seed"}, self.sp)
        self.assertEqual(st, 201)
        body = self.q("/funding", t=self.sp)[1]
        self.assertEqual(body["challenges"][0]["pool_inr"], 100)
        self.assertEqual(len(body["allocations"]), 1)
        self.assertEqual(self.q("/funding/allocate", {"challenge_id": "A", "amount_inr": -5}, self.sp)[0], 400)

    # ---- DevSecOps Connect
    def test_devsecops_repo_link(self):
        self.assertEqual(self.q("/devsecops", t=self.h)[0], 403)
        self.assertEqual(self.q("/devsecops/link", {"challenge_id": "A", "repo": "not a repo"}, self.sp)[0], 400)
        st, out = self.q("/devsecops/link", {"challenge_id": "A", "repo": "acme/shop", "branch": "main"}, self.sp)
        self.assertEqual(st, 201)
        self.assertFalse(out["contacted"])
        self.assertEqual(len(self.q("/devsecops", t=self.sp)[1]), 1)


for _name in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Ext2, _name, None)  # do not rerun inherited tests
