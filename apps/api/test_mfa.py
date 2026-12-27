"""MFA (TOTP + recovery codes) and session hardening tests (authx.py)."""
import hashlib, time
from unittest.mock import patch

import authx
import test_security as base


class Mfa(base.Sec):
    def setUp(self):
        super().setUp()
        self.clock = 1_800_000_000.0
        p = patch.object(authx, "_now", lambda: self.clock)
        p.start()
        self.addCleanup(p.stop)

    def code(self):
        return authx.totp_at(self.secret, int(self.clock // 30))

    def enroll(self):
        st, en = self.q("/mfa/enroll", {}, self.h)
        self.assertEqual(st, 201)
        self.secret = en["secret"]
        self.assertIn("otpauth://totp/Bugython:", en["otpauth_url"])
        st, ac = self.q("/mfa/activate", {"code": self.code()}, self.h)
        self.assertEqual(st, 200)
        return ac["recovery_codes"]

    def test_enroll_activate_login_and_replay_protection(self):
        codes = self.enroll()
        self.assertEqual(len(codes), 8)
        st, out = self.q("/login", {"email": "h@x.io", "password": base.PW})
        self.assertEqual(st, 200)
        self.assertTrue(out["mfa_required"])
        self.assertNotIn("token", out)
        self.clock += 30
        self.assertEqual(self.q("/login/mfa", {"mfa_token": out["mfa_token"], "code": "000000"})[0], 400)
        st, ok = self.q("/login/mfa", {"mfa_token": out["mfa_token"], "code": self.code()})
        self.assertEqual(st, 200)
        self.assertTrue(ok["token"])
        # the same time step cannot be used twice (replay)
        st, out2 = self.q("/login", {"email": "h@x.io", "password": base.PW})
        self.assertEqual(self.q("/login/mfa", {"mfa_token": out2["mfa_token"], "code": self.code()})[0], 400)
        self.clock += 30
        st, ok2 = self.q("/login/mfa", {"mfa_token": out2["mfa_token"], "code": self.code()})
        self.assertEqual(st, 200)

    def test_recovery_code_is_single_use(self):
        codes = self.enroll()
        st, out = self.q("/login", {"email": "h@x.io", "password": base.PW})
        st, ok = self.q("/mfa/recovery", {"mfa_token": out["mfa_token"], "code": codes[0]})
        self.assertEqual(st, 200)
        self.assertTrue(ok["token"])
        st, out2 = self.q("/login", {"email": "h@x.io", "password": base.PW})
        self.assertEqual(self.q("/mfa/recovery", {"mfa_token": out2["mfa_token"], "code": codes[0]})[0], 400)
        self.assertEqual(self.q("/mfa/recovery", {"mfa_token": out2["mfa_token"], "code": codes[1]})[0], 200)

    def test_disable_returns_to_single_factor_login(self):
        self.enroll()
        st, _ = self.q("/mfa/disable", {"code": self.code()}, self.h)   # same step as activation -> replay
        self.assertEqual(st, 400)
        self.clock += 30
        st, out = self.q("/mfa/disable", {"code": self.code()}, self.h)
        self.assertEqual(st, 200)
        st, out = self.q("/login", {"email": "h@x.io", "password": base.PW})
        self.assertIn("token", out)

    def test_reenrollment_cannot_disable_mfa_and_activation_revokes_other_sessions(self):
        other = self.s.login("h@x.io", base.PW)
        self.enroll()
        self.assertEqual(self.q("/me", t=other)[0], 401)
        self.assertEqual(self.q("/me", t=self.h)[0], 200)
        self.assertEqual(self.q("/mfa/enroll", {}, self.h)[0], 403)
        self.clock += 30
        self.assertEqual(self.q("/mfa/activate", {"code": self.code()}, self.h)[0], 400)
        self.assertTrue(self.q("/mfa", t=self.h)[1]["active"])

    def test_sessions_list_rotate_revoke_all(self):
        toks = [self.s.login("h@x.io", base.PW) for _ in range(3)]
        st, ses = self.q("/sessions", t=toks[-1])
        self.assertEqual(st, 200)
        self.assertGreaterEqual(len(ses["sessions"]), 3)
        st, r = self.q("/sessions/rotate", {}, toks[-1])
        self.assertEqual(st, 200)
        self.assertEqual(self.q("/me", t=toks[-1])[0], 401)        # old token dead
        self.assertEqual(self.q("/me", t=r["token"])[0], 200)
        self.q("/sessions/revoke-all", {}, r["token"])
        self.assertEqual(self.q("/me", t=r["token"])[0], 401)

    def test_idle_timeout_kills_the_session(self):
        t = self.s.login("h@x.io", base.PW)
        self.assertEqual(self.q("/me", t=t)[0], 200)
        h = hashlib.sha256(t.encode()).hexdigest()
        self.s.db.execute("UPDATE session_meta SET last_used=last_used-2000 WHERE token_hash=?", (h,))
        self.s.db.commit()
        self.assertEqual(self.q("/me", t=t)[0], 401)

    def test_session_cap(self):
        for _ in range(14):
            self.s.login("h@x.io", base.PW)
        uid = self.s.db.execute("SELECT id FROM users WHERE email='h@x.io'").fetchone()[0]
        n = self.s.db.execute("SELECT COUNT(*) FROM sessions WHERE user_id=?", (uid,)).fetchone()[0]
        self.assertLessEqual(n, 10)


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Mfa, _n, None)
