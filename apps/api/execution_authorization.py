"""RC23 authorization preflight only. No dispatch, subprocess, or network access.

A signed local approval is necessary for future execution, but is not an
execution credential. RC24 must independently enforce the same policy,
establish runtime isolation and atomically consume a short-lived authorization.
"""
import hashlib
import json
import re
import time
import uuid
from pathlib import Path

from cryptography.hazmat.primitives.serialization import load_pem_public_key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

import app
import authx
import extensions4
import workloads

GET_PATHS = {"/execution-authorization"}
POST_PATHS = {"/execution-authorization/request", "/execution-authorization/approve",
              "/execution-authorization/validate", "/execution-authorization/revoke"}
SCHEMA = """
CREATE TABLE IF NOT EXISTS execution_approvals(
    id TEXT PRIMARY KEY, tenant TEXT NOT NULL, request_json TEXT NOT NULL,
    state TEXT NOT NULL, receipt TEXT, revoked_at INTEGER);
CREATE INDEX IF NOT EXISTS execution_approvals_tenant ON execution_approvals(tenant, id);
"""
SCOPE = "rc23-fixture.invalid"  # reserved educational scope; never a network target
UPSTREAM_COMMIT = "144c9b5bb22e0ed04205dcc1abf7fc2e72048f8e"
REQUEST_TTL = 600
APPROVAL_TTL = 300
REQUEST_SCHEMA = "bugython.workload-request.v2"
APPROVAL_SCHEMA = "bugython.workload-approval.v2"


def _sha(value):
    return hashlib.sha256(app.canonical(value).encode()).hexdigest()


def _policy(workload):
    # Catalog ceilings and the existing stricter RC23 resource limits; these
    # are requested limits only, never a claim of actual host enforcement.
    return {"network": "deny", "filesystem": "read-only", "cpu_seconds": 2,
            "memory_bytes": 67108864, "max_processes": 8,
            "wall_seconds": min(10, workload["budget_seconds"]), "output_bytes": 4096,
            "capabilities": workload["capabilities"]}


def _ready(store):
    if not getattr(store, "_execution_approval_ready", False):
        extensions4._ready(store)
        authx._ready(store)
        if not store.is_pg:
            store.db.executescript(SCHEMA)
            store.db.commit()
        store._execution_approval_ready = True


def _runtime(tenant):
    project = app.env("SANDBOX_PROJECT")
    pem_file = app.env("SANDBOX_PUBLIC_KEY")
    if app.env("SANDBOX_TENANT") != tenant or not project or not pem_file:
        raise PermissionError("tenant runtime pin not configured")
    if not re.fullmatch(r"bugython-[a-zA-Z0-9_.-]{1,60}", project):
        raise PermissionError("invalid runtime project")
    try:
        with Path(pem_file).open("rb") as f:
            pem = f.read(2049)
        if len(pem) > 2048 or not isinstance(load_pem_public_key(pem), Ed25519PublicKey):
            raise ValueError("invalid key")
    except (OSError, ValueError, TypeError):
        raise PermissionError("independent runtime key pin unavailable") from None
    return {"project": project, "repository": "CodesbyFebin/HackAsandboX",
            "commit_algorithm": "sha1", "commit": UPSTREAM_COMMIT,
            "public_key_sha256": hashlib.sha256(pem).hexdigest()}


def _fields(d, names):
    if not isinstance(d, dict) or set(d) != set(names) or any(
            not isinstance(v, str) or not v or len(v) > 128 for v in d.values()):
        raise ValueError("exact request fields required")
    return d


def _actor(store, uid, tenant, role, require_mfa=True):
    row = store.db.execute("SELECT id,role,tenant FROM users WHERE id=?" + store.fu(), (uid,)).fetchone()
    disabled = store.db.execute("SELECT disabled FROM user_flags WHERE user_id=?", (uid,)).fetchone()
    verified = store.db.execute("SELECT 1 FROM email_verified WHERE user_id=?", (uid,)).fetchone()
    mfa = store.db.execute("SELECT active FROM mfa WHERE user_id=?", (uid,)).fetchone()
    if (not row or row["tenant"] != tenant or row["role"] != role or (disabled and disabled[0])
            or not verified or (require_mfa and (not mfa or not mfa["active"]))):
        raise PermissionError("current verified tenant actor with active MFA required")


def _fresh_mfa(store, user, code):
    if not re.fullmatch(r"[0-9]{6}", code):
        raise PermissionError("fresh authenticator code required")
    row = store.db.execute("SELECT * FROM mfa WHERE user_id=?" + store.fu(), (user["id"],)).fetchone()
    step = authx.match_step(row["secret"], code, row["last_step"]) if row and row["active"] else None
    if step is None:
        raise PermissionError("fresh authenticator code required")
    if store.db.execute("UPDATE mfa SET last_step=? WHERE user_id=? AND active=1 AND last_step<?",
                        (step, user["id"], step)).rowcount != 1:
        raise PermissionError("authenticator code already used")


def _binding(store, tenant, cid, workload_id, catalog_sha256, source_digest, execution_policy_sha256):
    reviewed = workloads.reviewed_catalog()
    w = workloads.workload(workload_id, reviewed)
    if catalog_sha256 != _sha(reviewed) or not w or source_digest != w["source_digest"]:
        raise PermissionError("exact pinned catalog and workload source required")
    policy_limits = _policy(w)
    if _sha(policy_limits) != execution_policy_sha256:
        raise PermissionError("exact reviewed execution policy required")
    ch = store.db.execute("SELECT * FROM challenges WHERE id=? AND tenant=?" + store.fu(), (cid, tenant)).fetchone()
    if not ch or ch["scope"] != SCOPE or ch["status"] != "live" or ch["deadline"] <= time.time():
        raise PermissionError("live challenge in the fixed educational scope required")
    policy = store.db.execute("SELECT * FROM scope_policies WHERE challenge_id=? AND tenant=?" + store.fu(),
                              (cid, tenant)).fetchone()
    if not policy or policy["scope"] != SCOPE or policy["state"] != "approved":
        raise PermissionError("explicit approved ScopeGuard policy required")
    authorization = store.authorized(ch)
    if not authorization:
        raise PermissionError("current signed challenge authorization required")
    return {"challenge_id": cid, "scope": SCOPE, "challenge_deadline": int(ch["deadline"]),
            "challenge_authorization_sha256": authorization["sha256"],
            "scope_policy_sha256": _sha(dict(policy)),
            "catalog_sha256": catalog_sha256, "workload_id": workload_id, "source_digest": source_digest,
            "workload": w, "execution_policy": policy_limits,
            "execution_policy_sha256": execution_policy_sha256, "runtime": _runtime(tenant)}


def _current_binding(store, tenant, proposed):
    return _binding(store, tenant, proposed["challenge_id"], proposed["workload_id"],
                    proposed["catalog_sha256"], proposed["source_digest"], proposed["execution_policy_sha256"])


def _record(store, tenant, rid):
    if not re.fullmatch(r"[0-9a-f]{32}", rid):
        raise ValueError("invalid approval identifier")
    row = store.db.execute("SELECT * FROM execution_approvals WHERE tenant=? AND id=?" + store.fu(),
                           (tenant, rid)).fetchone()
    if not row:
        raise PermissionError("unknown approval for tenant")
    return row


def _view(row):
    proposed = json.loads(row["request_json"])
    return {"id": row["id"], "state": row["state"], "request": proposed["payload"],
            "request_sha256": proposed["sha256"], "request_receipt": proposed,
            "receipt": json.loads(row["receipt"]) if row["receipt"] else None,
            "revoked_at": row["revoked_at"],
            "legacy": proposed["payload"].get("schema") != REQUEST_SCHEMA, "executionEnabled": False}


def get(store, user, path):
    if user["role"] not in ("sponsor", "judge", "admin"):
        raise PermissionError("tenant staff required")
    _ready(store)
    try:
        runtime = _runtime(user["tenant"])
    except PermissionError:
        runtime = None
    rows = store.db.execute("SELECT * FROM execution_approvals WHERE tenant=? ORDER BY id DESC LIMIT 100",
                            (user["tenant"],)).fetchall()
    reviewed = workloads.reviewed_catalog()
    return 200, {"catalog": reviewed, "catalog_sha256": _sha(reviewed), "scope": SCOPE,
                 "policies": {w["id"]: _policy(w) for w in reviewed["workloads"]},
                 "policy_sha256": {w["id"]: _sha(_policy(w)) for w in reviewed["workloads"]}, "runtime_pin": runtime,
                 "requests": [_view(r) for r in rows], "executionEnabled": False}


def request(store, user, d):
    _fields(d, ("challenge_id", "workload_id", "catalog_sha256", "source_digest", "execution_policy_sha256", "mfa_code"))
    if user["role"] != "sponsor":
        raise PermissionError("tenant sponsor required")
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        _actor(store, user["id"], user["tenant"], "sponsor")
        binding = _binding(store, user["tenant"], d["challenge_id"], d["workload_id"],
                           d["catalog_sha256"], d["source_digest"], d["execution_policy_sha256"])
        _fresh_mfa(store, user, d["mfa_code"])
        now = int(time.time())
        rid = uuid.uuid4().hex
        body = {"schema": REQUEST_SCHEMA, "id": rid, "tenant": user["tenant"],
                "requester_id": user["id"], "binding": binding,
                "requested_at": now, "expires_at": min(now + REQUEST_TTL, binding["challenge_deadline"])}
        digest, signature = app.sign(body)
        signed_request = {"payload": body, "sha256": digest, "signature": signature, "signing": "Ed25519"}
        store.db.execute("INSERT INTO execution_approvals(id,tenant,request_json,state) VALUES(?,?,?,?)",
                         (rid, user["tenant"], app.canonical(signed_request), "pending"))
    return 201, {"id": rid, "request_sha256": digest, "request": body, "request_receipt": signed_request, "state": "pending",
                 "executionEnabled": False}


def approve(store, user, d):
    _fields(d, ("id", "request_sha256", "mfa_code"))
    if user["role"] != "judge":
        raise PermissionError("independent judge required")
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        _actor(store, user["id"], user["tenant"], "judge")
        row = _record(store, user["tenant"], d["id"])
        signed_request = json.loads(row["request_json"])
        proposed = signed_request["payload"]
        if (not app.verify_receipt(signed_request) or proposed["schema"] != REQUEST_SCHEMA
                or row["state"] != "pending" or proposed["requester_id"] == user["id"]
                or proposed["tenant"] != user["tenant"] or proposed["id"] != row["id"]
                or signed_request["sha256"] != d["request_sha256"] or int(time.time()) >= proposed["expires_at"]):
            raise PermissionError("pending, unexpired, exact current-catalog request required")
        _actor(store, proposed["requester_id"], user["tenant"], "sponsor")
        if _current_binding(store, user["tenant"], proposed["binding"]) != proposed["binding"]:
            raise PermissionError("scope, catalog or runtime pin changed")
        _fresh_mfa(store, user, d["mfa_code"])
        now = int(time.time())
        valid_until = min(now + APPROVAL_TTL, proposed["binding"]["challenge_deadline"])
        if valid_until <= now:
            raise PermissionError("challenge expired")
        payload = {"type": "workload_authorization", "schema": APPROVAL_SCHEMA,
                   "purpose": "authorization_preflight_only", "executionEnabled": False,
                   "id": row["id"], "tenant": user["tenant"], "request_sha256": signed_request["sha256"],
                   "requester_id": proposed["requester_id"], "approver_id": user["id"],
                   "binding": proposed["binding"], "approved_at": now, "expires_at": valid_until}
        digest, signature = app.sign(payload)
        receipt = {"payload": payload, "sha256": digest, "signature": signature, "signing": "Ed25519"}
        if store.db.execute("UPDATE execution_approvals SET state='approved',receipt=? WHERE id=? AND state='pending'",
                            (app.canonical(receipt), row["id"])).rowcount != 1:
            raise PermissionError("request already decided")
    return 200, {"id": row["id"], "state": "approved", "receipt": receipt, "executionEnabled": False}


def validate_locked(store, user, d):
    """Validate inside the caller's write transaction; retain the approval row lock."""
    _fields(d, ("id", "receipt_sha256"))
    if user["role"] not in ("sponsor", "judge", "admin"):
        raise PermissionError("tenant staff required")
    row = _record(store, user["tenant"], d["id"])
    if row["state"] != "approved" or not row["receipt"]:
        raise PermissionError("no active approval")
    r = json.loads(row["receipt"])
    signed_request = json.loads(row["request_json"])
    proposed = signed_request["payload"]
    p = r["payload"]
    if (not app.verify_receipt(signed_request) or proposed["schema"] != REQUEST_SCHEMA
            or proposed["tenant"] != user["tenant"] or proposed["id"] != row["id"]
            or r["sha256"] != d["receipt_sha256"] or not app.verify_receipt(r)
            or p["type"] != "workload_authorization" or p["schema"] != APPROVAL_SCHEMA or p["purpose"] != "authorization_preflight_only"
            or p["executionEnabled"] is not False or p["tenant"] != user["tenant"] or p["id"] != row["id"]
            or p["request_sha256"] != signed_request["sha256"] or p["binding"] != proposed["binding"]
            or p["requester_id"] != proposed["requester_id"] or p["approver_id"] == p["requester_id"]
            or not p["approved_at"] <= int(time.time()) < p["expires_at"]):
        raise PermissionError("invalid, expired, legacy or altered approval")
    _actor(store, p["requester_id"], user["tenant"], "sponsor")
    _actor(store, p["approver_id"], user["tenant"], "judge")
    if _current_binding(store, user["tenant"], p["binding"]) != p["binding"]:
        raise PermissionError("scope, catalog or runtime pin changed")
    return r


def validate(store, user, d):
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        r = validate_locked(store, user, d)
    return 200, {"authorizationVerified": True, "receipt_sha256": r["sha256"],
                 "executionEnabled": False, "reason": "Independent runtime isolation and single-use admission not qualified"}


def revoke(store, user, d):
    _fields(d, ("id",))
    if user["role"] not in ("sponsor", "judge"):
        raise PermissionError("tenant sponsor or judge required")
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        _actor(store, user["id"], user["tenant"], user["role"], require_mfa=False)
        row = _record(store, user["tenant"], d["id"])
        if row["state"] not in ("pending", "approved"):
            raise PermissionError("approval already revoked")
        store.db.execute("UPDATE execution_approvals SET state='revoked',revoked_at=? WHERE id=?",
                         (int(time.time()), row["id"]))
    return 200, {"state": "revoked", "executionEnabled": False}


def post(store, user, path, d):
    _ready(store)
    return {"/execution-authorization/request": request, "/execution-authorization/approve": approve,
            "/execution-authorization/validate": validate, "/execution-authorization/revoke": revoke}[path](store, user, d)
