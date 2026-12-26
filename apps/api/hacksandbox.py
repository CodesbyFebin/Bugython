"""HackaSandbox Sovereign OS — the execution and isolation infrastructure for Bugython.

Contract (schema hackasandbox.sovereign.v1, sovereign/server.mjs + core.mjs):
    GET  /health                       {"status":"ready","schema":"hackasandbox.sovereign.v1"}
    GET  /v1/status                    runtime identity, tasks, Ed25519 publicKey (PEM)
    GET  /v1/integrations              capability map
    POST /v1/tasks                     create a task (spec validated by HackaSandbox)
    GET  /v1/tasks/<id>                state, spec, receipt, approval
    POST /v1/tasks/<id>/cancel|approve|export
    GET  /v1/tasks/<id>/artifacts
    Auth: Authorization: Bearer <operator token>.  Loopback only on the HackaSandbox side.

Bugython endpoints (authenticated, tenant-scoped):
    GET  /exec/runtime              capability discovery + the pinned runtime identity
    POST /exec/jobs                 create an execution job (needs an authorized challenge)
    GET  /exec/jobs                 my tenant's jobs
    GET  /exec/jobs/<id>            one job, state synced from HackaSandbox
    POST /exec/jobs/<id>/cancel
    POST /exec/jobs/<id>/approve    {"decision": "approve"|"reject"}
    POST /exec/jobs/<id>/export     export evidence -> verify -> OSRP execution receipt
    POST /exec/jobs/<id>/verify     re-verify the stored evidence
    GET  /exec/evidence             execution receipts of my tenant

Fail closed: not configured -> 503, unreachable -> 503, no valid authorization -> 403,
a receipt that does not verify is never recorded as verified.
"""
import base64, hashlib, json, os, re, time, urllib.error, urllib.request

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.serialization import load_pem_public_key

import app

SCHEMA_NAME = "hackasandbox.sovereign.v1"
CAPS = ("read", "edit", "test", "local-security-check")
MODULES = ("coding", "business", "security")
REPO_RE = re.compile(r"^[a-zA-Z0-9_-][a-zA-Z0-9_.-]*/[a-zA-Z0-9_-][a-zA-Z0-9_.-]*$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")

TABLES = """
CREATE TABLE IF NOT EXISTS hsx_runtime(id INTEGER PRIMARY KEY, url TEXT, name TEXT, schema TEXT, execution TEXT,
    inference TEXT, public_key_pem TEXT, public_key_sha256 TEXT, seen REAL, tasks_total INTEGER);
CREATE TABLE IF NOT EXISTS hsx_jobs(id INTEGER PRIMARY KEY, task_id TEXT, tenant TEXT, challenge_id TEXT,
    submission_id INTEGER, module TEXT, project TEXT, repository TEXT, commit_ref TEXT, capabilities TEXT,
    budget_seconds INTEGER, execution TEXT, state TEXT, created REAL, created_by INTEGER, policy_digest TEXT,
    authorization_sha256 TEXT, manifest_digest TEXT, outcome TEXT, artifacts TEXT, osrp_receipt TEXT,
    verified INTEGER, updated REAL);
"""


class Down(Exception):
    """HackaSandbox is not configured or not reachable — answer 503."""


def _ready(store):
    if getattr(store, "_hsx_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(TABLES)
        store.db.commit()
    store._hsx_ready = True


def _cfg():
    token = os.environ.get("BUGYTHON_HSX_TOKEN", "")
    if not token:
        return None
    return {"url": os.environ.get("BUGYTHON_HSX_URL", "http://127.0.0.1:8788").rstrip("/"), "token": token,
            "timeout": float(os.environ.get("BUGYTHON_HSX_TIMEOUT", "10"))}


def _call(cfg, method, path, body=None):
    req = urllib.request.Request(cfg["url"] + path, None if body is None else json.dumps(body).encode(),
                                 {"Authorization": "Bearer " + cfg["token"], "Content-Type": "application/json",
                                  "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=cfg["timeout"]) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        detail = e.read()[:200].decode("utf-8", "replace")
        raise ValueError("HackaSandbox %s %s -> HTTP %s %s" % (method, path, e.code, detail))
    except Exception:
        raise Down("HackaSandbox is unreachable")


def _sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def canonical(obj):
    return app.canonical(obj)


def _staff(user):
    return user["role"] in ("sponsor", "judge", "admin")


# ------------------------------------------------------------------ runtime discovery

def discover(store):
    """Health + status + integrations, with the runtime identity pinned on first use."""
    _ready(store)
    cfg = _cfg()
    if not cfg:
        raise Down("HackaSandbox is not configured (set BUGYTHON_HSX_TOKEN and BUGYTHON_HSX_URL)")
    health = _call(cfg, "GET", "/health")
    if health.get("status") != "ready" or health.get("schema") != SCHEMA_NAME:
        raise ValueError("unexpected HackaSandbox health response")
    st = _call(cfg, "GET", "/v1/status")
    pem = st.get("publicKey", "")
    fp = _sha(pem)
    row = store.db.execute("SELECT * FROM hsx_runtime WHERE id=1").fetchone()
    if row and row["public_key_sha256"] and row["public_key_sha256"] != fp:
        raise ValueError("HackaSandbox runtime identity changed: public key fingerprint mismatch")
    tasks = st.get("tasks", [])
    with store.db:
        store.db.execute("INSERT OR REPLACE INTO hsx_runtime VALUES(1,?,?,?,?,?,?,?,?,?)",
                         (cfg["url"], st.get("name", ""), health["schema"], st.get("execution", ""),
                          json.dumps(st.get("inference", "")), pem, fp, time.time(), len(tasks)))
    return {"reachable": True, "name": st.get("name"), "schema": health["schema"], "execution": st.get("execution"),
            "inference": st.get("inference"), "public_key_sha256": fp, "tasks": len(tasks),
            "integrations": st.get("integrations", {})}


def _pin(store):
    row = store.db.execute("SELECT * FROM hsx_runtime WHERE id=1").fetchone()
    return None if not row else {"url": row["url"], "name": row["name"], "schema": row["schema"],
                                 "execution": row["execution"], "public_key_sha256": row["public_key_sha256"],
                                 "seen": row["seen"], "tasks_total": row["tasks_total"]}


def get_runtime(store, user):
    _ready(store)
    try:
        live = discover(store)
    except Down as e:
        return 200, {"configured": False, "reachable": False, "error": str(e), "pinned": _pin(store)}
    except ValueError as e:
        return 200, {"configured": True, "reachable": True, "identity_error": str(e), "pinned": _pin(store)}
    return 200, {"configured": True, "reachable": True, "runtime": live, "pinned": _pin(store)}


# ------------------------------------------------------------------ jobs

def _job(store, jid):
    r = store.db.execute("SELECT * FROM hsx_jobs WHERE id=?", (jid,)).fetchone()
    if not r:
        raise ValueError("unknown execution job")
    return dict(r)


def _job_view(r):
    out = dict(r)
    out["capabilities"] = json.loads(r["capabilities"] or "[]")
    out["artifacts"] = json.loads(r["artifacts"] or "null")
    out["osrp_receipt"] = json.loads(r["osrp_receipt"] or "null")
    out["verified"] = bool(r["verified"])
    return out


def _scope(user, job):
    return user["role"] == "admin" or job["tenant"] == user["tenant"]


def post_job(store, user, d):
    _ready(store)
    if not _staff(user):
        raise PermissionError("sponsor, judge or admin role required")
    cfg = _cfg()
    if not cfg:
        raise Down("HackaSandbox is not configured")
    cid = str(d.get("challenge_id", ""))
    ch = store.db.execute("SELECT * FROM challenges WHERE id=?", (cid,)).fetchone()
    if not ch or (user["role"] != "admin" and ch["tenant"] != user["tenant"]):
        raise ValueError("unknown challenge in your tenant")
    auth = store.authorized(ch)
    if not auth:                                   # fail closed: no valid authorization -> no execution
        raise PermissionError("the challenge has no valid authorization receipt")
    sid = d.get("submission_id")
    if sid is not None:
        sid = int(sid)
        sub = store.db.execute("SELECT * FROM submissions WHERE id=?", (sid,)).fetchone()
        if not sub or sub["challenge_id"] != cid:
            raise ValueError("submission is not part of that challenge")
    else:
        sub = None
    module = str(d.get("module", "security"))
    if module not in MODULES:
        raise ValueError("module must be one of %s" % (MODULES,))
    caps = d.get("capabilities") or ["read", "test"]
    if not isinstance(caps, list) or not 1 <= len(caps) <= 4 or len(set(caps)) != len(caps) or any(c not in CAPS for c in caps):
        raise ValueError("capabilities must be 1-4 distinct values from %s" % (CAPS,))
    if module == "security" and "local-security-check" in caps and not auth:
        raise PermissionError("local-security-check needs an authorized challenge")
    repository = str(d.get("repository", ""))
    commit = str(d.get("commit", ""))
    if not REPO_RE.match(repository):
        raise ValueError("repository must be owner/repository")
    if not COMMIT_RE.match(commit):
        raise ValueError("commit must be a full 40-character git commit")
    budget = int(d.get("budgetSeconds", 300))
    if not 1 <= budget <= 3600:
        raise ValueError("budgetSeconds must be 1-3600")
    execution = str(d.get("execution", "test"))
    if execution not in ("test", "agent"):
        raise ValueError("execution must be test or agent")
    prompt = str(d.get("prompt") or "").strip()
    if not prompt:
        prompt = ("Defensive validation for Bugython challenge %s (scope %s)." % (cid, ch["scope"]))
        if sub:
            prompt += " Report: %s — %s at %s. Reproduce the reported behaviour in the isolated workspace and " \
                      "record whether the fix prevents it." % (sub["title"], sub["vtype"], sub["endpoint"])
    auth_digest = _sha(canonical(auth)) if not isinstance(auth, str) else _sha(auth)
    authorization = ("Bugython challenge %s; scope %s; authorization receipt sha256 %s"
                     % (cid, ch["scope"], auth_digest))
    policy = {"module": module, "capabilities": caps, "network": "deny", "budgetSeconds": budget,
              "execution": execution}
    spec = {"project": str(d.get("project") or cid)[:80], "prompt": prompt[:8000], "module": module,
            "repository": repository, "commit": commit, "budgetSeconds": budget, "capabilities": caps,
            "network": "deny", "authorization": authorization[:2000], "execution": execution}
    task = _call(cfg, "POST", "/v1/tasks", spec)
    with store.db:
        cur = store.db.execute(
            "INSERT INTO hsx_jobs(task_id,tenant,challenge_id,submission_id,module,project,repository,commit_ref,"
            "capabilities,budget_seconds,execution,state,created,created_by,policy_digest,authorization_sha256,"
            "manifest_digest,outcome,artifacts,osrp_receipt,verified,updated) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (task["id"], ch["tenant"], cid, sid, module, spec["project"], repository, commit,
             json.dumps(caps), budget, execution, task.get("state", "queued"), time.time(), user["id"],
             _sha(canonical(policy)), auth_digest, None, None, None, None, 0, time.time()))
        jid = cur.lastrowid
    store.audit(user["id"], "exec_job_created", "%s %s" % (jid, task["id"]))
    return 201, _job_view(_job(store, jid))


def get_jobs(store, user):
    _ready(store)
    rows = store.db.execute("SELECT * FROM hsx_jobs ORDER BY id DESC LIMIT 100").fetchall()
    return 200, {"jobs": [_job_view(dict(r)) for r in rows if _scope(user, dict(r))]}


def get_job(store, user, jid):
    _ready(store)
    job = _job(store, jid)
    if not _scope(user, job):
        raise PermissionError("job is not in your tenant")
    cfg = _cfg()
    if cfg:
        try:
            t = _call(cfg, "GET", "/v1/tasks/" + job["task_id"])
            rec = t.get("receipt") or {}
            with store.db:
                store.db.execute("UPDATE hsx_jobs SET state=?, manifest_digest=?, outcome=?, updated=? WHERE id=?",
                                 (t.get("state", job["state"]), rec.get("manifestDigest"),
                                  (rec.get("manifest") or {}).get("outcome"), time.time(), jid))
            job = _job(store, jid)
            job["live"] = {"state": t.get("state"), "leaseUntil": t.get("leaseUntil"),
                           "approval": t.get("approval"), "deadline": t.get("deadline")}
        except Down:
            job["live"] = {"error": "HackaSandbox is unreachable"}
        except ValueError as e:
            job["live"] = {"error": str(e)}
    return 200, _job_view(job)


def post_cancel(store, user, jid, d):
    _ready(store)
    job = _job(store, jid)
    if not _scope(user, job):
        raise PermissionError("job is not in your tenant")
    cfg = _cfg()
    if not cfg:
        raise Down("HackaSandbox is not configured")
    t = _call(cfg, "POST", "/v1/tasks/%s/cancel" % job["task_id"], {})
    with store.db:
        store.db.execute("UPDATE hsx_jobs SET state=?, updated=? WHERE id=?", (t.get("state"), time.time(), jid))
    store.audit(user["id"], "exec_job_cancelled", str(jid))
    return 200, _job_view(_job(store, jid))


def post_approve(store, user, jid, d):
    _ready(store)
    job = _job(store, jid)
    if not _scope(user, job):
        raise PermissionError("job is not in your tenant")
    if user["role"] not in ("judge", "admin"):
        raise PermissionError("judge role required to approve execution evidence")
    decision = str(d.get("decision", ""))
    if decision not in ("approve", "reject"):
        raise ValueError("decision must be approve or reject")
    cfg = _cfg()
    if not cfg:
        raise Down("HackaSandbox is not configured")
    t = _call(cfg, "GET", "/v1/tasks/" + job["task_id"])
    rec = t.get("receipt") or {}
    if not rec.get("manifestDigest"):
        raise ValueError("the task has no evidence yet")
    t = _call(cfg, "POST", "/v1/tasks/%s/approve" % job["task_id"],
              {"manifestDigest": rec["manifestDigest"], "decision": decision})
    with store.db:
        store.db.execute("UPDATE hsx_jobs SET state=?, updated=? WHERE id=?", (t.get("state"), time.time(), jid))
    store.audit(user["id"], "exec_job_" + decision, str(jid))
    return 200, _job_view(_job(store, jid))


# ------------------------------------------------------------------ evidence

def verify_hsx_receipt(receipt, public_key_pem):
    """Ed25519 over canonical(manifest), manifestDigest recomputed. Raises ValueError."""
    if not isinstance(receipt, dict) or "manifest" not in receipt:
        raise ValueError("no HackaSandbox receipt")
    manifest = receipt["manifest"]
    if manifest.get("schema") != "hackasandbox.evidence.v1":
        raise ValueError("unexpected evidence schema")
    if receipt.get("manifestDigest") != _sha(canonical(manifest)):
        raise ValueError("manifestDigest does not match the manifest")
    try:
        key = load_pem_public_key(public_key_pem.encode())
        key.verify(base64.b64decode(receipt["signature"]), canonical(manifest).encode())
    except InvalidSignature:
        raise ValueError("HackaSandbox signature is invalid")
    except Exception:
        raise ValueError("HackaSandbox receipt could not be verified")
    return manifest


def _artifact_hashes(artifacts):
    out = []
    for a in artifacts:
        b = a["content"].encode()
        out.append({"name": a["name"], "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()})
    return out


def post_export(store, user, jid, d):
    _ready(store)
    job = _job(store, jid)
    if not _scope(user, job):
        raise PermissionError("job is not in your tenant")
    if user["role"] not in ("judge", "admin"):
        raise PermissionError("judge role required to export execution evidence")
    cfg = _cfg()
    if not cfg:
        raise Down("HackaSandbox is not configured")
    rt = store.db.execute("SELECT * FROM hsx_runtime WHERE id=1").fetchone()
    if not rt or not rt["public_key_pem"]:
        raise Down("the HackaSandbox runtime identity is not pinned yet — call GET /exec/runtime first")
    t = _call(cfg, "GET", "/v1/tasks/" + job["task_id"])
    approval = t.get("approval") or {}
    rec = t.get("receipt") or {}
    if not approval.get("nonce") or not rec.get("manifestDigest"):
        raise ValueError("the task has no live approval to export")
    ex = _call(cfg, "POST", "/v1/tasks/%s/export" % job["task_id"],
               {"nonce": approval["nonce"], "manifestDigest": rec["manifestDigest"]})
    manifest = verify_hsx_receipt(ex["receipt"], rt["public_key_pem"])
    # the exported artifact bytes must match the signed manifest
    got = _artifact_hashes(ex.get("artifacts", []))
    want = manifest.get("artifacts", [])
    if got != want:
        raise ValueError("exported artifacts do not match the signed manifest")
    payload = {
        "type": "execution",
        "tenant": job["tenant"], "challenge": job["challenge_id"], "scope": None,
        "authorization_sha256": job["authorization_sha256"], "policy_digest": job["policy_digest"],
        "runtime": {"name": rt["name"], "schema": rt["schema"], "url": rt["url"],
                    "public_key_sha256": rt["public_key_sha256"]},
        "task_id": job["task_id"], "commit": manifest.get("commit"), "outcome": manifest.get("outcome"),
        "artifacts": want, "hsx_manifest": manifest, "hsx_manifest_digest": ex["receipt"]["manifestDigest"],
        "hsx_signature": ex["receipt"]["signature"], "recorded_at": int(time.time()),
    }
    digest, sig = app.sign(payload)
    receipt = {"payload": payload, "sha256": digest, "signature": sig, "signing": "Ed25519"}
    with store.db:
        store.db.execute("UPDATE hsx_jobs SET state='completed', outcome=?, artifacts=?, manifest_digest=?, "
                         "osrp_receipt=?, verified=1, updated=? WHERE id=?",
                         (manifest.get("outcome"), json.dumps(want), ex["receipt"]["manifestDigest"],
                          json.dumps(receipt), time.time(), jid))
    store.audit(user["id"], "exec_evidence_exported", str(jid))
    out = _job_view(_job(store, jid))
    out["evidence_verified"] = True
    return 200, out


def post_verify(store, user, jid, d):
    _ready(store)
    job = _job(store, jid)
    if not _scope(user, job):
        raise PermissionError("job is not in your tenant")
    receipt = json.loads(job["osrp_receipt"]) if job["osrp_receipt"] else None
    if not receipt:
        raise ValueError("no exported evidence for this job")
    rt = store.db.execute("SELECT * FROM hsx_runtime WHERE id=1").fetchone()
    problems = []
    if not app.verify_receipt(receipt):
        problems.append("OSRP receipt signature invalid")
    payload = receipt.get("payload", {})
    manifest = payload.get("hsx_manifest")
    if not manifest:
        problems.append("no HackaSandbox manifest in the receipt")
    elif _sha(canonical(manifest)) != payload.get("hsx_manifest_digest"):
        problems.append("HackaSandbox manifest digest does not match the recorded payload")
    else:
        try:
            key = load_pem_public_key(rt["public_key_pem"].encode())
            key.verify(base64.b64decode(payload["hsx_signature"]), canonical(manifest).encode())
        except InvalidSignature:
            problems.append("HackaSandbox signature is invalid")
        except Exception:
            problems.append("HackaSandbox signature could not be verified")
        if manifest.get("artifacts") != payload.get("artifacts"):
            problems.append("artifacts in the manifest do not match the receipt")
    return 200, {"verified": not problems, "problems": problems, "job_id": jid}


def get_evidence(store, user):
    _ready(store)
    rows = store.db.execute("SELECT * FROM hsx_jobs WHERE osrp_receipt IS NOT NULL ORDER BY id DESC LIMIT 100").fetchall()
    return 200, {"receipts": [_job_view(dict(r)) for r in rows if _scope(user, dict(r))]}


# ------------------------------------------------------------------ dispatch

def dispatch(method, path, user, data=None):
    """Route /exec/* — returns (status, body)."""
    store = app.STORE
    _ready(store)
    parts = [p for p in path.strip("/").split("/") if p]
    try:
        if method == "GET":
            if path == "/exec/runtime":
                return get_runtime(store, user)
            if path == "/exec/jobs":
                return get_jobs(store, user)
            if path == "/exec/evidence":
                return get_evidence(store, user)
            if len(parts) == 3 and parts[1] == "jobs":
                return get_job(store, user, int(parts[2]))
        if method == "POST":
            if path == "/exec/jobs":
                return post_job(store, user, data or {})
            if len(parts) == 4 and parts[1] == "jobs" and parts[3] == "cancel":
                return post_cancel(store, user, int(parts[2]), data or {})
            if len(parts) == 4 and parts[1] == "jobs" and parts[3] == "approve":
                return post_approve(store, user, int(parts[2]), data or {})
            if len(parts) == 4 and parts[1] == "jobs" and parts[3] == "export":
                return post_export(store, user, int(parts[2]), data or {})
            if len(parts) == 4 and parts[1] == "jobs" and parts[3] == "verify":
                return post_verify(store, user, int(parts[2]), data or {})
        return 404, {"error": "not found"}
    except Down as e:
        return 503, {"error": str(e)}
    except PermissionError as e:
        return 403, {"error": str(e)}
    except ValueError as e:
        return 400, {"error": str(e)}
