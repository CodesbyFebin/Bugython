"""Real HTTP/DB/Ed25519 preflight regression tests; no runtime execution."""
import json
import os
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

import app
import authx
import execution_authorization as ea
import test_security as base


class Authorization(base.Sec):
    def setUp(self):
        super().setUp()
        self.s.create_user("admin@x.io", base.PW, "admin")
        self.admin = self.s.login("admin@x.io", base.PW)
        self.pem = Path(tempfile.mkdtemp()) / "pin.pem"
        self.pem.write_bytes(Ed25519PrivateKey.generate().public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))
        self.env = patch.dict(os.environ, {"BUGYTHON_SANDBOX_TENANT": "sp@x.io",
                    "BUGYTHON_SANDBOX_PROJECT": "bugython-education", "BUGYTHON_SANDBOX_PUBLIC_KEY": str(self.pem)})
        self.env.start(); self.addCleanup(self.env.stop)
        self.s.create_challenge(self.s.user_for_token(self.sp), "EDU", "Immutable fixture", "Web", ea.SCOPE, 0)
        self.assertEqual(self.q("/scopeguard/policy", {"challenge_id": "EDU", "scope": ea.SCOPE}, self.sp)[0], 201)
        self.assertEqual(self.q("/scopeguard/approve", {"challenge_id": "EDU"}, self.admin)[0], 200)
        self.clock = int(time.time() // 30) * 30
        p = patch.object(authx, "_now", lambda: self.clock)
        p.start(); self.addCleanup(p.stop)
        self.secrets = {}
        for token in (self.sp, self.j):
            status, enrolled = self.q("/mfa/enroll", {}, token)
            self.assertEqual(status, 201)
            self.secrets[token] = enrolled["secret"]
            self.assertEqual(self.q("/mfa/activate", {"code": self.code(token)}, token)[0], 200)
        self.clock += 30
        self.catalog = self.q("/execution-authorization", t=self.sp)[1]

    def code(self, token):
        return authx.totp_at(self.secrets[token], int(self.clock // 30))

    def propose(self, **extra):
        args = {"challenge_id": "EDU", "catalog_sha256": self.catalog["catalog_sha256"], "mfa_code": self.code(self.sp)}
        args.update(extra)
        return self.q("/execution-authorization/request", args, self.sp)

    def approve(self, request, token=None, **extra):
        token = token or self.j
        args = {"id": request["id"], "request_sha256": request["request_sha256"], "mfa_code": self.code(token)}
        args.update(extra)
        return self.q("/execution-authorization/approve", args, token)

    def issued(self):
        status, r = self.propose(); self.assertEqual(status, 201, r)
        status, a = self.approve(r); self.assertEqual(status, 200, a)
        return r, a

    def validate(self, a, token=None):
        return self.q("/execution-authorization/validate", {"id": a["id"], "receipt_sha256": a["receipt"]["sha256"]}, token or self.sp)

    def test_signed_request_and_review_gate_no_execution(self):
        r, a = self.issued()
        self.assertTrue(app.verify_receipt(r["request_receipt"]))
        self.assertTrue(app.verify_receipt(a["receipt"]))
        self.assertEqual(a["receipt"]["payload"]["request_sha256"], r["request_sha256"])
        self.assertEqual(a["receipt"]["payload"]["binding"]["runtime"]["commit"], ea.UPSTREAM_COMMIT)
        self.assertEqual(a["receipt"]["payload"]["binding"]["scope"], ea.SCOPE)
        self.assertTrue(self.validate(a)[1]["authorizationVerified"])
        self.assertFalse(self.validate(a)[1]["executionEnabled"])
        self.assertEqual(self.approve(r)[0], 403)
        self.assertEqual(self.q("/exec/jobs", {"approval": a["receipt"]}, self.sp)[0], 403)
        self.assertEqual(self.propose()[0], 403)  # MFA replay

    def test_rejects_unapproved_scope_unknown_fields_wrong_digest_and_self_approval(self):
        self.assertEqual(self.propose(challenge_id="A")[0], 403)
        self.assertEqual(self.propose(command="echo unsafe")[0], 400)
        self.assertEqual(self.propose(catalog_sha256="0"*64)[0], 403)
        status, r = self.propose(); self.assertEqual(status, 201)
        self.assertEqual(self.approve(r, token=self.sp)[0], 403)
        self.assertEqual(self.approve(r, request_sha256="0"*64)[0], 403)
        self.assertEqual(self.approve(r)[0], 200)

    def test_cross_tenant_and_scope_revocation(self):
        r, a = self.issued()
        self.s.create_user("other@x.io", base.PW, "sponsor")
        other = self.s.login("other@x.io", base.PW)
        self.assertEqual(self.q("/execution-authorization", t=other)[1]["requests"], [])
        self.assertEqual(self.validate(a, other)[0], 403)
        self.assertEqual(self.q("/execution-authorization", t=self.h)[0], 403)
        self.assertEqual(self.q("/scopeguard/revoke", {"challenge_id": "EDU"}, self.admin)[0], 200)
        self.assertEqual(self.validate(a)[0], 403)

    def test_changed_pin_rejected_and_revocation_durable(self):
        r, a = self.issued()
        original = self.pem.read_bytes()
        self.pem.write_bytes(Ed25519PrivateKey.generate().public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))
        self.assertEqual(self.validate(a)[0], 403)
        self.pem.write_bytes(original)
        self.assertEqual(self.validate(a)[0], 200)
        self.assertEqual(self.q("/execution-authorization/revoke", {"id": r["id"]}, self.j)[0], 200)
        self.assertEqual(self.validate(a)[0], 403)
        self.assertEqual(self.s.db.execute("SELECT state FROM execution_approvals WHERE id=?", (r["id"],)).fetchone()[0], "revoked")

    def test_missing_pin_and_expired_pending_request_are_denied(self):
        with patch.dict(os.environ, {"BUGYTHON_SANDBOX_PUBLIC_KEY": "/nonexistent/rc23.pem"}):
            self.assertIsNone(self.q("/execution-authorization", t=self.sp)[1]["runtime_pin"])
            self.assertEqual(self.propose()[0], 403)
        status, r = self.propose(); self.assertEqual(status, 201)
        with patch.object(ea.time, "time", lambda: r["request"]["expires_at"] + 1):
            self.assertEqual(self.approve(r)[0], 403)

    def test_approval_invalidated_when_actor_mfa_disabled_or_receipt_changed(self):
        r, a = self.issued()
        judge = a["receipt"]["payload"]["approver_id"]
        with self.s.db:
            self.s.db.execute("UPDATE mfa SET active=0 WHERE user_id=?", (judge,))
        self.assertEqual(self.validate(a)[0], 403)
        with self.s.db:
            self.s.db.execute("UPDATE mfa SET active=1 WHERE user_id=?", (judge,))
        self.assertEqual(self.validate(a)[0], 200)
        bad = json.loads(json.dumps(a["receipt"]))
        bad["payload"]["executionEnabled"] = True
        with self.s.db:
            self.s.db.execute("UPDATE execution_approvals SET receipt=? WHERE id=?", (json.dumps(bad), r["id"]))
        self.assertEqual(self.validate(a)[0], 403)

    def test_expired_receipt_and_tampered_request(self):
        r, a = self.issued()
        with patch.object(ea.time, "time", lambda: a["receipt"]["payload"]["expires_at"] + 1):
            self.assertNotEqual(self.validate(a)[0], 200)
        corrupted = r["request_receipt"]
        corrupted["payload"]["requester_id"] = 999
        with self.s.db:
            self.s.db.execute("UPDATE execution_approvals SET request_json=? WHERE id=?",
                              (json.dumps(corrupted), r["id"]))
        self.assertEqual(self.validate(a)[0], 403)


for name in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Authorization, name, None)
