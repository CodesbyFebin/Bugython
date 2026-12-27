"""Legacy /exec API compatibility. No operator credentials or remote mutations.

The tenant-bound read-only runtime contract is implemented by sandbox_bridge.
Historical records are preserved, but historic verification flags do not attest
to execution authorization, isolation, or artifact bytes.
"""
import base64
import hashlib
import json
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
import app
import sandbox_bridge

TABLES = """
CREATE TABLE IF NOT EXISTS hsx_runtime(id INTEGER PRIMARY KEY, url TEXT, name TEXT, schema TEXT, execution TEXT,
    inference TEXT, public_key_pem TEXT, public_key_sha256 TEXT, seen REAL, tasks_total INTEGER);
CREATE TABLE IF NOT EXISTS hsx_jobs(id INTEGER PRIMARY KEY, task_id TEXT, tenant TEXT, challenge_id TEXT,
    submission_id INTEGER, module TEXT, project TEXT, repository TEXT, commit_ref TEXT, capabilities TEXT,
    budget_seconds INTEGER, execution TEXT, state TEXT, created REAL, created_by INTEGER, policy_digest TEXT,
    authorization_sha256 TEXT, manifest_digest TEXT, outcome TEXT, artifacts TEXT, osrp_receipt TEXT,
    verified INTEGER, updated REAL);
"""



def _ready(store):
    if not getattr(store, "_hsx_ready", False):
        if not getattr(store, "is_pg", False):
            store.db.executescript(TABLES)
            store.db.commit()
        store._hsx_ready = True


def _job(store, user, jid):
    row = store.db.execute("SELECT * FROM hsx_jobs WHERE id=? AND tenant=?",
                           (jid, user["tenant"])).fetchone()
    if not row:
        raise ValueError("unknown execution job")
    return dict(row)


def _view(row):
    out = dict(row)
    for field, default in (("capabilities", "[]"), ("artifacts", "null"), ("osrp_receipt", "null")):
        out[field] = json.loads(out[field] or default)
    out["historical_verified"] = bool(out["verified"])
    out["verified"] = False
    out["assurance"] = "historical record; runtime isolation and artifact bytes not established"
    return out


def _list(store, user, evidence=False):
    clause = " AND osrp_receipt IS NOT NULL" if evidence else ""
    rows = store.db.execute("SELECT * FROM hsx_jobs WHERE tenant=?" + clause +
                            " ORDER BY id DESC LIMIT 100", (user["tenant"],)).fetchall()
    return [_view(r) for r in rows]


def _verify(store, user, jid):
    job = _job(store, user, jid)
    receipt = json.loads(job["osrp_receipt"] or "null")
    valid = False
    if receipt and app.verify_receipt(receipt):
        p = receipt["payload"]
        valid = (p.get("tenant") == job["tenant"] and p.get("task_id") == job["task_id"]
                 and p.get("challenge") == job["challenge_id"]
                 and p.get("policy_digest") == job["policy_digest"]
                 and p.get("authorization_sha256") == job["authorization_sha256"])
    return 200, {"verified": False, "historical_osrp_signature_and_binding": valid,
                 "problems": ["Historical record: independently pinned runtime identity, artifact bytes and isolation not established"],
                 "job_id": jid}


def historical_get(path, user):
    """Read local historical records only, with strict tenant staff checks."""
    if user["role"] not in ("sponsor", "judge", "admin") or not user["tenant"]:
        return 403, {"error": "tenant staff role required"}
    store = app.STORE
    try:
        _ready(store)
        if path == "/exec/jobs":
            return 200, {"jobs": _list(store, user), "executionEnabled": False}
        if path == "/exec/evidence":
            return 200, {"receipts": _list(store, user, True)}
        parts = path.strip("/").split("/")
        if len(parts) == 3 and parts[:2] == ["exec", "jobs"]:
            return 200, _view(_job(store, user, int(parts[2])))
        return 404, {"error": "not found"}
    except ValueError as e:
        return 400, {"error": str(e)}


def verify_historical(user, jid):
    """Check a local historical signature and its binding; no remote calls."""
    if user["role"] not in ("sponsor", "judge", "admin") or not user["tenant"]:
        return 403, {"error": "tenant staff role required"}
    try:
        _ready(app.STORE)
        return _verify(app.STORE, user, jid)
    except ValueError as e:
        return 400, {"error": str(e)}


def dispatch(method, path, user, data=None):
    """Compatibility function; all remote mutations are denied."""
    if method == "GET":
        if path == "/exec/runtime":
            return sandbox_bridge.get(app.STORE, user, "/execution-center")
        return historical_get(path, user)
    if method == "POST":
        parts = path.strip("/").split("/")
        if len(parts) == 4 and parts[:2] == ["exec", "jobs"] and parts[3] == "verify":
            try:
                return verify_historical(user, int(parts[2]))
            except ValueError:
                return 400, {"error": "invalid job ID"}
        return 403, {"error": "Execution disabled pending signed workload approval and independent isolation qualification",
                     "executionEnabled": False}
    return 404, {"error": "not found"}
