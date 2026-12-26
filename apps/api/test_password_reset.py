"""Password reset by email token: request, confirm, session invalidation."""
import emailverify
import test_security as base


class PasswordReset(base.Sec):
    def token(self, email="h@x.io"):
        return emailverify.latest_token(self.s, email, emailverify.RESET_SUBJECT)

    def test_request_does_not_leak_whether_the_account_exists(self):
        st, a = self.q("/password-reset/request", {"email": "nobody@x.io"})
        st2, b = self.q("/password-reset/request", {"email": "h@x.io"})
        self.assertEqual((st, st2), (200, 200))
        self.assertEqual(set(a), set(b))
        self.assertIsNone(self.token("nobody@x.io"))
        self.assertTrue(self.token())

    def test_confirm_changes_the_password_and_kills_sessions(self):
        self.q("/password-reset/request", {"email": "h@x.io"})
        tok = self.token()
        self.assertEqual(self.q("/password-reset/confirm", {"token": tok, "password": "short"})[0], 400)
        self.assertEqual(self.q("/password-reset/confirm", {"token": "nope", "password": "newpassword123"})[0], 400)
        st, out = self.q("/password-reset/confirm", {"token": tok, "password": "newpassword123"})
        self.assertEqual(st, 200)
        self.assertTrue(out["reset"])
        self.assertIsNone(self.s.login("h@x.io", base.PW))            # old password is dead
        self.assertTrue(self.s.login("h@x.io", "newpassword123"))     # new one works
        self.assertEqual(self.q("/me", t=self.h)[0], 401)             # old session revoked
        self.assertEqual(self.q("/password-reset/confirm", {"token": tok, "password": "anotherpass123"})[0], 400)

    def test_token_expires(self):
        self.q("/password-reset/request", {"email": "h@x.io"})
        tok = self.token()
        self.s.db.execute("UPDATE password_reset SET expires=0"); self.s.db.commit()
        self.assertEqual(self.q("/password-reset/confirm", {"token": tok, "password": "newpassword123"})[0], 400)


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(PasswordReset, _n, None)
