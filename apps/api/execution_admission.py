"""Durable execution admission: single-use, leased, fenced (RC25).

A signed preflight approval (execution_authorization.py) is a permission, not a job.
This module turns one approval into at most ONE admission — durably, atomically — and
gives it a lease that a worker must hold to act:

    POST /execution-admission/admit        {approval_id, receipt_sha256, idempotency_key}
    POST /execution-admission/<id>/renew    {lease_token}
    POST /execution-admission/<id>/complete {lease_token, outcome}
    POST /execution-admission/<id>/cancel
    POST /execution-admission/<id>/reclaim
    POST /execution-admission/sweep
    GET  /execution-admission[/<id>]

Guarantees:
  * single use  — UNIQUE(approval_id): one admission per approval, enforced by the DB;
  * idempotent  — the same idempotency_key returns the same admission and lease;
  * fenced      — every lease has an epoch; a reclaim bumps it and the old token dies;
  * expiry      — a lease past `lease_expires` cannot complete; the sweep marks it expired;
  * atomic      — the state changes run inside one transaction with BEGIN IMMEDIATE.

**No execution happens here.** The admission records who may act and until when; the
runtime that would consume it is still disabled (RC24 containment is not qualified).
"""
import hashlib, json, secrets, time

import app
import execution_authorization as ea
import workloads

GET_PATHS = set()          # routed by prefix from server.py
POST_PATHS = set()

LEASE_SECONDS = 60
TABLES = """
CREATE TABLE IF NOT EXISTS execution_admissions(
    id INTEGER PRIMARY KEY, tenant TEXT, approval_id TEXT UNIQUE, receipt_sha256 TEXT,
    workload_id TEXT, state TEXT, lease_token TEXT, lease_epoch INTEGER, lease_expires REAL,
    idempotency_key TEXT UNIQUE, created REAL, updated REAL, completed_at REAL, outcome TEXT,
    cancelled_at REAL);
CREATE INDEX IF NOT EXISTS execution_admissions_tenant ON execution_admissions(tenant, id);
"""


def _ready(store):
    if getattr(store, "_admission_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(TABLES)
        store.db.commit()
    store._admission_ready = True


def _row(store, tenant, aid, lock=False):
    r = store.db.execute("SELECT * FROM execution_admissions WHERE id=? AND tenant=?" +
                         (store.fu() if lock else ""), (aid, tenant)).fetchone()
    if not r:
        raise ValueError("unknown admission")
    return dict(r)


def _view(r):
    return {"id": r["id"], "tenant": r["tenant"], "approval_id": r["approval_id"], "workload_id": r["workload_id"],
            "state": r["state"], "lease_epoch": r["lease_epoch"], "lease_expires": r["lease_expires"],
            "idempotency_key": r["idempotency_key"], "outcome": r["outcome"], "created": r["created"],
            "updated": r["updated"], "completed_at": r["completed_at"], "cancelled_at": r["cancelled_at"],
            "execution_enabled": False}


def _sweep(store, tenant=None):
    """Mark every lease past its expiry as expired (orphan recovery)."""
    now = time.time()
    if tenant:
        cur = store.db.execute("UPDATE execution_admissions SET state='expired', updated=? "
                               "WHERE state='leased' AND lease_expires<=? AND tenant=?", (now, now, tenant))
    else:
        cur = store.db.execute("UPDATE execution_admissions SET state='expired', updated=? "
                               "WHERE state='leased' AND lease_expires<=?", (now, now))
    return cur.rowcount


def _approval_state(store, r):
    """The approval must still be approved and unexpired for a lease to keep acting."""
    appr = ea._record(store, r["tenant"], r["approval_id"])
    if appr["state"] != "approved":
        return "the approval is %s" % appr["state"]
    payload = json.loads(appr["receipt"])["payload"]
    if int(time.time()) >= payload["expires_at"]:
        return "the approval expired"
    return None


def _check_lease(r, token):
    if r["state"] != "leased":
        raise ValueError("admission is %s" % r["state"])
    if not token or not secrets.compare_digest(str(token), str(r["lease_token"])):
        raise ValueError("lease token is stale or unknown")
    if r["lease_expires"] <= time.time():
        raise ValueError("lease expired")


def _staff(user):
    if user["role"] not in ("sponsor", "judge", "admin"):
        raise PermissionError("tenant staff required")


def _lease_row(store, user, aid):
    # Always acquire approval before admission to match admission's lock order.
    r = _row(store, user["tenant"], aid)
    ea._record(store, user["tenant"], r["approval_id"])
    return _row(store, user["tenant"], aid, lock=True)


def _current_approval(store, user, r):
    return ea.validate_locked(store, user, {"id": r["approval_id"],
                                           "receipt_sha256": r["receipt_sha256"]})["payload"]


def admit(store, user, d):
    _ready(store)
    if user["role"] not in ("sponsor", "judge", "admin"):
        raise PermissionError("tenant staff required")
    ea._fields(d, ("approval_id", "receipt_sha256", "idempotency_key"))
    approval_id = d["approval_id"]
    receipt_sha = d["receipt_sha256"]
    idem = d["idempotency_key"]
    if len(idem) > 120:
        raise ValueError("idempotency key too long")
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        # Validation, consumption and state transitions share one transaction.
        approval = ea.validate_locked(store, user, {"id": approval_id, "receipt_sha256": receipt_sha})["payload"]
        prev = store.db.execute("SELECT * FROM execution_admissions WHERE idempotency_key=?" + store.fu(), (idem,)).fetchone()
        if prev:                                      # idempotent replay: same admission, same lease
            if prev["tenant"] != user["tenant"]:
                raise PermissionError("idempotency key belongs to another tenant")
            if prev["approval_id"] != approval_id or prev["receipt_sha256"] != receipt_sha:
                raise ValueError("idempotency key is bound to another approval")
            if prev["state"] != "leased" or prev["lease_expires"] <= time.time():
                raise ValueError("idempotent admission has no live lease")
            return 200, dict(_view(dict(prev)), replayed=True, lease_token=prev["lease_token"])
        taken = store.db.execute("SELECT 1 FROM execution_admissions WHERE approval_id=?", (approval_id,)).fetchone()
        if taken:                                     # single use: the approval was already consumed
            raise ValueError("this approval has already been admitted")
        token = secrets.token_urlsafe(24)
        now = time.time()
        lease_until = min(now + LEASE_SECONDS, approval["expires_at"])
        if lease_until <= now:
            raise PermissionError("the approval expires too soon to admit")
        cur = store.db.execute(
            "INSERT OR IGNORE INTO execution_admissions(tenant,approval_id,receipt_sha256,workload_id,state,lease_token,"
            "lease_epoch,lease_expires,idempotency_key,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (user["tenant"], approval_id, receipt_sha, approval["binding"]["workload_id"], "leased", token, 1,
             lease_until, idem, now, now))
        if cur.rowcount != 1:
            raise ValueError("approval or idempotency key was already consumed")
        aid = cur.lastrowid
    store.audit(user["id"], "execution_admitted", "%s %s" % (aid, approval_id))
    return 201, dict(_view(_row(store, user["tenant"], aid)), lease_token=token)


def renew(store, user, aid, d):
    _ready(store)
    _staff(user)
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        r = _lease_row(store, user, aid)
        _check_lease(r, d.get("lease_token"))
        why = _approval_state(store, r)
        if why:
            raise ValueError(why)
        approval = _current_approval(store, user, r)
        until = min(time.time() + LEASE_SECONDS, approval["expires_at"])
        if until <= time.time():
            raise ValueError("approval expired")
        store.db.execute("UPDATE execution_admissions SET lease_expires=?, updated=? WHERE id=?",
                         (until, time.time(), aid))
    return 200, _view(_row(store, user["tenant"], aid))


def complete(store, user, aid, d):
    _ready(store)
    _staff(user)
    outcome = str(d.get("outcome", ""))
    if outcome not in ("succeeded", "failed"):
        raise ValueError("outcome must be succeeded or failed")
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        r = _lease_row(store, user, aid)
        _check_lease(r, d.get("lease_token"))
        why = _approval_state(store, r)               # a revoked or expired approval stops the lease
        if why:
            store.db.execute("UPDATE execution_admissions SET state='revoked', updated=? WHERE id=?",
                             (time.time(), aid))
        else:
            _current_approval(store, user, r)
            now = time.time()
            store.db.execute("UPDATE execution_admissions SET state='completed', outcome=?, completed_at=?, "
                             "updated=? WHERE id=?", (outcome, now, now, aid))
    if why:                                           # raised after the commit so 'revoked' persists
        store.audit(user["id"], "execution_admission_blocked", str(aid))
        raise ValueError(why)
    store.audit(user["id"], "execution_admission_completed", str(aid))
    return 200, _view(_row(store, user["tenant"], aid))


def cancel(store, user, aid, d):
    _ready(store)
    if user["role"] not in ("sponsor", "judge", "admin"):
        raise PermissionError("tenant staff required")
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        r = _row(store, user["tenant"], aid, lock=True)
        if r["state"] in ("completed", "cancelled", "revoked"):
            raise ValueError("admission is %s" % r["state"])
        now = time.time()
        store.db.execute("UPDATE execution_admissions SET state='cancelled', cancelled_at=?, updated=? WHERE id=?",
                         (now, now, aid))
    store.audit(user["id"], "execution_admission_cancelled", str(aid))
    return 200, _view(_row(store, user["tenant"], aid))


def reclaim(store, user, aid, d):
    """Give an expired (or orphaned) admission to a new lease — epoch + 1, the old token dies."""
    _ready(store)
    if user["role"] not in ("sponsor", "judge", "admin"):
        raise PermissionError("tenant staff required")
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        r = _lease_row(store, user, aid)
        if r["state"] not in ("expired", "leased"):
            raise ValueError("admission is %s" % r["state"])
        if r["state"] == "leased" and r["lease_expires"] > time.time():
            raise ValueError("the lease is still live")
        why = _approval_state(store, r)
        if why:
            raise ValueError(why)
        approval = _current_approval(store, user, r)
        token = secrets.token_urlsafe(24)
        now = time.time()
        until = min(now + LEASE_SECONDS, approval["expires_at"])
        if until <= now:
            raise ValueError("approval expired")
        store.db.execute("UPDATE execution_admissions SET state='leased', lease_token=?, lease_epoch=lease_epoch+1, "
                         "lease_expires=?, updated=? WHERE id=?", (token, until, now, aid))
    store.audit(user["id"], "execution_admission_reclaimed", str(aid))
    return 200, dict(_view(_row(store, user["tenant"], aid)), lease_token=token)


def staging(store, user, aid):
    """The exact bytes a runtime must stage for this admission — from the pinned catalog."""
    _ready(store)
    _staff(user)
    with store.db:
        store.db.execute("BEGIN IMMEDIATE")
        r = _lease_row(store, user, aid)
        if r["state"] != "leased" or r["lease_expires"] <= time.time():
            raise ValueError("admission has no live lease")
        binding = _current_approval(store, user, r)["binding"]
        w = workloads.workload(r["workload_id"])
        if not w:
            raise ValueError("workload is no longer in the pinned catalog")
    if binding["source_digest"] != w["source_digest"]:
        raise ValueError("the catalog source digest changed since the approval was signed")
    return 200, {"admission_id": aid, "workload_id": w["id"], "source_digest": w["source_digest"],
                 "files": w["files"], "network": w["network"],
                 "execution_policy": binding.get("execution_policy"),
                 "note": "exact bytes a runtime must stage and hash before running; execution stays disabled"}


def sweep(store, user, d):
    _ready(store)
    with store.db:
        n = _sweep(store, user["tenant"] if user["role"] != "admin" else None)
    return 200, {"expired": n}


def list_admissions(store, user):
    _ready(store)
    with store.db:
        _sweep(store, user["tenant"])
    rows = store.db.execute("SELECT * FROM execution_admissions WHERE tenant=? ORDER BY id DESC LIMIT 100",
                            (user["tenant"],)).fetchall()
    return 200, {"admissions": [_view(dict(r)) for r in rows], "execution_enabled": False}


def get_admission(store, user, aid):
    _ready(store)
    with store.db:
        _sweep(store, user["tenant"])
    return 200, _view(_row(store, user["tenant"], aid))


# ------------------------------------------------------------------ dispatch

def dispatch(method, path, user, data=None):
    store = app.STORE
    _ready(store)
    parts = [p for p in path.strip("/").split("/") if p]
    try:
        _staff(user)
        if method == "GET":
            if path.rstrip("/") == "/execution-admission":
                return list_admissions(store, user)
            if len(parts) == 2 and parts[0] == "execution-admission":
                return get_admission(store, user, int(parts[1]))
            if len(parts) == 3 and parts[0] == "execution-admission" and parts[2] == "staging":
                return staging(store, user, int(parts[1]))
        if method == "POST":
            if path == "/execution-admission/admit":
                return admit(store, user, data or {})
            if path == "/execution-admission/sweep":
                return sweep(store, user, data or {})
            if len(parts) == 3 and parts[0] == "execution-admission":
                aid = int(parts[1])
                if parts[2] == "renew":
                    return renew(store, user, aid, data or {})
                if parts[2] == "complete":
                    return complete(store, user, aid, data or {})
                if parts[2] == "cancel":
                    return cancel(store, user, aid, data or {})
                if parts[2] == "reclaim":
                    return reclaim(store, user, aid, data or {})
        return 404, {"error": "not found"}
    except PermissionError as e:
        return 403, {"error": str(e)}
    except ValueError as e:
        return 400, {"error": str(e)}
