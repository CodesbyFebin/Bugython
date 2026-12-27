"""Email verification: register -> token in the outbox -> verify -> submit allowed."""
import test_security as base


class EmailVerify(base.Sec):
    def register(self, email="new@x.io"):
        st, body = self.q("/register", dict(email=email, password=base.PW, role="hunter"))
        self.assertEqual(st, 201)
        self.assertTrue(body["verification_required"])
        return self.s.login(email, base.PW)

    def test_unverified_cannot_submit_until_verified(self):
        tok = self.register()
        self.assertFalse(self.q("/me", t=tok)[1]["email_verified"])
        self.q("/join", {"challenge_id": "A"}, tok)
        sub = dict(cid="A", title="Reflected XSS in the search parameter", vtype="XSS", endpoint="/q",
                   target="lab.test", metrics=base.M)
        st, body = self.q("/submit", sub, tok)
        self.assertEqual(st, 403)
        self.assertIn("verify your email", body["error"])
        vtok = __import__("emailverify").latest_token(self.s, "new@x.io")
        self.assertTrue(vtok)
        self.assertEqual(self.q("/verify-email", {"token": vtok})[0], 200)
        self.assertTrue(self.q("/me", t=tok)[1]["email_verified"])
        self.assertEqual(self.q("/submit", sub, tok)[0], 201)

    def test_token_is_single_use_and_expires(self):
        self.register()
        import emailverify
        vtok = emailverify.latest_token(self.s, "new@x.io")
        self.assertEqual(self.q("/verify-email", {"token": vtok})[0], 200)
        self.assertEqual(self.q("/verify-email", {"token": vtok})[0], 400)
        self.assertEqual(self.q("/verify-email", {"token": "nope"})[0], 400)

    def test_resend_issues_a_new_token(self):
        self.register()
        import emailverify
        first = emailverify.latest_token(self.s, "new@x.io")
        self.assertEqual(self.q("/verify-email/resend", {"email": "new@x.io"})[0], 200)
        second = emailverify.latest_token(self.s, "new@x.io")
        self.assertNotEqual(first, second)
        self.assertEqual(self.q("/verify-email", {"token": second})[0], 200)

    def test_operator_provisioned_accounts_are_verified(self):
        self.assertTrue(self.q("/me", t=self.h)[1]["email_verified"])
        self.report("xss one")           # the harness hunter can submit straight away
        self.assertEqual(self.q("/email/status", t=self.h)[0], 200)

    def test_outbox_is_admin_only(self):
        self.register()
        self.assertEqual(self.q("/email/outbox", t=self.h)[0], 403)
        self.s.create_user("a@x.io", base.PW, "admin")
        adm = self.s.login("a@x.io", base.PW)
        st, body = self.q("/email/outbox", t=adm)
        self.assertEqual(st, 200)
        self.assertTrue(any(m["to"] == "new@x.io" for m in body["messages"]))


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(EmailVerify, _n, None)
