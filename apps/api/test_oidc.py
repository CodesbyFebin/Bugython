"""OIDC login flow, tested against a local mock provider (discovery + JWKS + RS256 id_token)."""
import base64, json, os, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

import oidc
import test_security as base


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


class MockProvider:
    """A tiny OpenID provider: discovery, JWKS, token endpoint (code=good-code)."""

    def __init__(self):
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        nums = self.key.public_key().public_numbers()
        self.kid = "k1"
        self.jwk = {"kty": "RSA", "kid": self.kid, "use": "sig", "alg": "RS256",
                    "n": b64u(nums.n.to_bytes((nums.n.bit_length() + 7) // 8, "big")),
                    "e": b64u(nums.e.to_bytes((nums.e.bit_length() + 7) // 8, "big"))}
        self.nonce = None
        self.email = "oidc-user@x.io"
        self.email_verified = True
        self.aud = None
        self.exp_skew = 3600
        self.tamper = False
        prov = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _json(self, code, obj):
                b = json.dumps(obj).encode()
                self.send_response(code); self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

            def do_GET(self):
                if self.path == "/.well-known/openid-configuration":
                    return self._json(200, {"issuer": prov.issuer, "authorization_endpoint": prov.issuer + "/authorize",
                                            "token_endpoint": prov.issuer + "/token", "jwks_uri": prov.issuer + "/jwks"})
                if self.path == "/jwks":
                    return self._json(200, {"keys": [prov.jwk]})
                self._json(404, {})

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                form = parse_qs(self.rfile.read(n).decode())
                if self.path != "/token":
                    return self._json(404, {})
                if form.get("code", [""])[0] != "good-code" or form.get("client_secret", [""])[0] != "s3cret":
                    return self._json(400, {"error": "invalid_grant"})
                self._json(200, {"access_token": "at", "token_type": "Bearer", "id_token": prov.id_token()})

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.issuer = "http://127.0.0.1:%d" % self.srv.server_port

    def id_token(self):
        now = int(time.time())
        header = {"alg": "RS256", "kid": self.kid, "typ": "JWT"}
        claims = {"iss": self.issuer, "sub": "user-123", "aud": self.aud or "bugython-client", "email": self.email, "email_verified": self.email_verified,
                  "exp": now + self.exp_skew, "iat": now, "nonce": self.nonce}
        signing = b64u(json.dumps(header).encode()) + "." + b64u(json.dumps(claims).encode())
        sig = self.key.sign(signing.encode(), padding.PKCS1v15(), hashes.SHA256())
        if self.tamper:
            sig = bytes([sig[0] ^ 1]) + sig[1:]
        return signing + "." + b64u(sig)

    def stop(self):
        self.srv.shutdown(); self.srv.server_close()


class Oidc(base.Sec):
    def setUp(self):
        super().setUp()
        self.provider = MockProvider()
        self.addCleanup(self.provider.stop)
        p = patch.dict(os.environ, {"BUGYTHON_OIDC_ISSUER": self.provider.issuer,
                                    "BUGYTHON_OIDC_CLIENT_ID": "bugython-client",
                                    "BUGYTHON_OIDC_CLIENT_SECRET": "s3cret",
                                    "BUGYTHON_OIDC_REDIRECT_URI": "http://127.0.0.1:8787/oidc/callback"})
        p.start(); self.addCleanup(p.stop)
        oidc._cache.clear()

    def start(self):
        st, body = self.q("/oidc/login")
        self.assertEqual(st, 200)
        q = parse_qs(urlparse(body["authorize_url"]).query)
        self.provider.nonce = q["nonce"][0]
        return body["state"], q

    def test_disabled_without_config(self):
        for k in ("BUGYTHON_OIDC_ISSUER", "BUGYTHON_OIDC_CLIENT_ID", "BUGYTHON_OIDC_CLIENT_SECRET"):
            os.environ.pop(k, None)
        self.assertEqual(self.q("/oidc/status")[1], {"configured": False})
        self.assertEqual(self.q("/oidc/login")[0], 503)

    def test_full_login_creates_the_user_and_a_session(self):
        state, q = self.start()
        self.assertEqual(q["client_id"][0], "bugython-client")
        self.assertEqual(q["response_type"][0], "code")
        self.assertEqual(q["redirect_uri"][0], "http://127.0.0.1:8787/oidc/callback")
        st, body = self.q("/oidc/callback", {"code": "good-code", "state": state})
        self.assertEqual(st, 200)
        self.assertEqual(body["email"], "oidc-user@x.io")
        me = self.q("/me", t=body["token"])[1]
        self.assertEqual(me["email"], "oidc-user@x.io")
        self.assertEqual(me["role"], "hunter")
        self.assertTrue(me["email_verified"])
        # the state is single-use
        self.assertEqual(self.q("/oidc/callback", {"code": "good-code", "state": state})[0], 400)

    def test_unverified_email_and_staff_without_mfa_are_denied(self):
        self.provider.email_verified = False
        state, _ = self.start()
        self.assertEqual(self.q("/oidc/callback", {"code": "good-code", "state": state})[0], 400)
        self.provider.email_verified = True
        self.provider.email = "sp@x.io"
        state, _ = self.start()
        self.assertEqual(self.q("/oidc/callback", {"code": "good-code", "state": state})[0], 400)

    def test_oidc_requires_enrolled_local_mfa(self):
        import authx
        self.provider.email = "sp@x.io"
        _, en = self.q("/mfa/enroll", {}, self.sp)
        now = int(authx._now() // 30)
        self.assertEqual(self.q("/mfa/activate", {"code": authx.totp_at(en["secret"], now)}, self.sp)[0], 200)
        state, _ = self.start()
        status, result = self.q("/oidc/callback", {"code": "good-code", "state": state})
        self.assertEqual(status, 200)
        self.assertTrue(result["mfa_required"])
        self.assertNotIn("token", result)
        with patch.object(authx, "_now", lambda: (now + 1) * 30):
            status, result = self.q("/login/mfa", {"mfa_token": result["mfa_token"],
                                                    "code": authx.totp_at(en["secret"], now + 1)})
        self.assertEqual(status, 200)
        self.assertEqual(self.q("/me", t=result["token"])[1]["email"], "sp@x.io")

    def test_rejects_bad_state_code_nonce_audience_expiry_signature(self):
        state, _ = self.start()
        self.assertEqual(self.q("/oidc/callback", {"code": "good-code", "state": "unknown"})[0], 400)

        state, _ = self.start()
        self.assertEqual(self.q("/oidc/callback", {"code": "bad-code", "state": state})[0], 400)

        state, _ = self.start(); self.provider.nonce = "other-nonce"
        self.assertEqual(self.q("/oidc/callback", {"code": "good-code", "state": state})[0], 400)

        state, _ = self.start(); self.provider.nonce = oidc._cache and None
        # nonce must match again for the following cases
        state, q = self.start()
        self.provider.aud = "someone-else"
        self.assertEqual(self.q("/oidc/callback", {"code": "good-code", "state": state})[0], 400)
        self.provider.aud = None

        state, _ = self.start(); self.provider.exp_skew = -3600
        self.assertEqual(self.q("/oidc/callback", {"code": "good-code", "state": state})[0], 400)
        self.provider.exp_skew = 3600

        state, _ = self.start(); self.provider.tamper = True
        self.assertEqual(self.q("/oidc/callback", {"code": "good-code", "state": state})[0], 400)
        self.provider.tamper = False


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Oidc, _n, None)
