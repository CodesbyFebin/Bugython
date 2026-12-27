"""HTTP tests for the four modules that were partial: ScopeGuard, AdminControl,
DuplicateIQ, RegressionGuard (extensions4.py)."""
import json
import test_security as base


class Ext4(base.Sec):
    def admin(self):
        self.s.create_user("a@x.io", base.PW, "admin")
        return self.s.login("a@x.io", base.PW)

    # ---- ScopeGuard
    def test_scopeguard_policy_flow(self):
        admin = self.admin()
        st, _ = self.q("/challenges", dict(cid="S1", title="Scope sprint", track="Web", scope="old.test", pool_inr=100), self.sp)
        self.assertEqual(st, 201)
        st, pol = self.q("/scopeguard/policy", dict(challenge_id="S1", scope="app.example.com", note="web app"), self.sp)
        self.assertEqual(st, 201)
        self.assertEqual(pol["state"], "proposed")
        self.assertEqual(self.q("/scopeguard/policy", dict(challenge_id="S1", scope="bad/scope", note=""), self.sp)[0], 400)
        self.assertEqual(self.q("/scopeguard/policy", dict(challenge_id="S1", scope="app.example.com"), self.h)[0], 403)
        self.assertEqual(self.q("/scopeguard/approve", {"challenge_id": "S1"}, self.j)[0], 403)   # admin only
        st, ap = self.q("/scopeguard/approve", {"challenge_id": "S1"}, admin)
        self.assertEqual(st, 200)
        self.assertTrue(ap["authorized"])
        s1 = [c for c in self.q("/scopeguard", t=self.sp)[1]["challenges"] if c["id"] == "S1"][0]
        self.assertTrue(s1["authorized"])
        self.assertEqual(s1["policy"]["state"], "approved")
        self.assertEqual(self.q("/join", {"challenge_id": "S1"}, self.h)[0], 200)
        st, rv = self.q("/scopeguard/revoke", {"challenge_id": "S1"}, admin)
        self.assertEqual(st, 200)
        self.assertEqual(rv["status"], "pending")
        s1 = [c for c in self.q("/scopeguard", t=self.sp)[1]["challenges"] if c["id"] == "S1"][0]
        self.assertFalse(s1["authorized"])
        self.assertEqual(s1["policy"]["state"], "revoked")

    def test_scopeguard_scope_change_requires_reapproval(self):
        admin = self.admin()
        st, _ = self.q("/scopeguard/policy", dict(challenge_id="A", scope="other.test", note="widened"), self.sp)
        self.assertEqual(st, 201)
        a = [c for c in self.q("/scopeguard", t=self.sp)[1]["challenges"] if c["id"] == "A"][0]
        self.assertFalse(a["authorized"])
        self.assertEqual(a["status"], "pending")
        self.assertEqual(self.q("/join", {"challenge_id": "A"}, self.h)[0], 400)
        self.q("/scopeguard/approve", {"challenge_id": "A"}, admin)
        self.assertEqual(self.q("/join", {"challenge_id": "A"}, self.h)[0], 200)
        # the new scope is what the server enforces
        st, _ = self.q("/submit", dict(cid="A", title="xss in the search parameter", vtype="XSS",
                                       endpoint="/q", target="other.test", metrics=base.M), self.h)
        self.assertEqual(st, 201)

    # ---- AdminControl
    def test_admincontrol_users_roles_and_disable(self):
        admin = self.admin()
        self.assertEqual(self.q("/admin/users", t=self.h)[0], 403)
        users = self.q("/admin/users", t=admin)[1]["users"]
        self.assertTrue(all("email" not in u for u in users))
        hid = self.s.user_for_token(self.h)["id"]
        h = [u for u in users if u["id"] == hid][0]
        self.assertEqual(self.q("/admin/role", dict(user_id=hid, role="judge"), admin)[0], 200)
        self.assertEqual(self.s.user_for_token(self.h)["role"], "judge")
        self.assertEqual(self.q("/admin/role", dict(user_id=hid, role="wizard"), admin)[0], 400)
        me = [u for u in users if u["self"]][0]
        self.assertEqual(self.q("/admin/role", dict(user_id=me["id"], role="hunter"), admin)[0], 400)
        self.assertEqual(self.q("/admin/disable", dict(user_id=hid, disabled=True), admin)[0], 200)
        self.assertIsNone(self.s.login("h@x.io", base.PW))
        self.assertEqual(self.q("/me", t=self.h)[0], 401)
        self.assertEqual(self.q("/admin/disable", dict(user_id=hid, disabled=False), admin)[0], 200)
        self.assertTrue(self.s.login("h@x.io", base.PW))

    # ---- DuplicateIQ
    def test_duplicateiq_assessment(self):
        self.report("Reflected XSS in the search parameter")
        self.q("/join", {"challenge_id": "A"}, self.h)
        self.q("/submit", dict(cid="A", title="Reflected XSS in the search parameter again", vtype="XSS",
                               endpoint="/q", target="lab.test", metrics=base.M), self.h)
        self.assertEqual(self.q("/duplicateiq/assess", {"submission_id": 1}, self.h)[0], 403)
        st, out = self.q("/duplicateiq/assess", {"submission_id": 2}, self.j)
        self.assertEqual(st, 201)
        self.assertTrue(out["candidates"])
        self.assertEqual(out["candidates"][0]["submission_id"], 1)
        self.assertNotIn("@x.io", json.dumps(out))            # aliases only, no emails
        self.assertTrue(self.q("/duplicateiq", t=self.j)[1]["assessments"])

    # ---- RegressionGuard
    def test_regressionguard_record(self):
        self.report("xss one")
        self.decide(1, 50)
        rec = dict(submission_id=1, commit="abc1234", test_id="tests/xss_test.py::test_search", result="passed")
        self.assertEqual(self.q("/regressionguard/record", rec, self.h)[0], 403)
        st, out = self.q("/regressionguard/record", rec, self.j)
        self.assertEqual(st, 201)
        self.assertEqual(out["kind"], "human_attested")
        self.assertFalse(out["verified"])
        self.assertEqual(len(out["evidence_sha256"]), 64)
        self.assertEqual(self.q("/regressionguard/record", dict(rec, commit="not-a-sha"), self.j)[0], 400)
        self.assertEqual(self.q("/regressionguard/record", dict(rec, result="maybe"), self.j)[0], 400)
        self.q("/fix", dict(submission_id=1, commit="deadbeef"), self.sp)
        self.assertEqual(self.q("/regressionguard/record", rec, self.j)[0], 400)   # commit != remediation commit
        self.assertEqual(self.q("/regressionguard/record", dict(rec, commit="deadbeef"), self.j)[0], 201)
        got = self.q("/regressionguard", t=self.j)[1]
        self.assertTrue(got["records"])
        self.assertIn("human-attested", got["note"])


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Ext4, _n, None)
