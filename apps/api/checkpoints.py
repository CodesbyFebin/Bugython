"""Signed, independently retained tenant checkpoints (RC25 / RC27).

A checkpoint is a signed claim: "tenant T had N events and the Nth had hash H at time
t". Keeping one outside the database (a file, another host) turns a silent rollback or
history rewrite into a detectable event:

    POST /checkpoints            create and sign a checkpoint for my tenant
    GET  /checkpoints            list the retained checkpoints of my tenant
    POST /checkpoints/<id>/verify  compare it with the live event chain

verify() answers three things:
  * the checkpoint signature is valid (it is an OSRP receipt like any other);
  * the live chain still contains that head at that position (else: rewritten);
  * the live chain is not shorter than the checkpoint (else: rollback).

Nothing here changes the chain; a checkpoint is evidence, not a lock.
"""
import json, time

import app

GET_PATHS = set()          # routed by prefix from server.py
POST_PATHS = set()

TABLES = """
CREATE TABLE IF NOT EXISTS checkpoints(id INTEGER PRIMARY KEY, tenant TEXT, count INTEGER, head TEXT,
    created REAL, created_by INTEGER, receipt TEXT);
CREATE INDEX IF NOT EXISTS checkpoints_tenant ON checkpoints(tenant, id);
"""


def _ready(store):
    if getattr(store, "_ckpt_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(TABLES)
        store.db.commit()
    store._ckpt_ready = True


def _events(store, tenant):
    return store.export(tenant)["events"]


def _row(store, user, cid):
    r = store.db.execute("SELECT * FROM checkpoints WHERE id=?", (cid,)).fetchone()
    if not r:
        raise ValueError("unknown checkpoint")
    if user["role"] != "admin" and r["tenant"] != user["tenant"]:
        raise PermissionError("checkpoint is not in your tenant")
    return dict(r)


def _view(r):
    return {"id": r["id"], "tenant": r["tenant"], "count": r["count"], "head": r["head"],
            "created": r["created"], "receipt": json.loads(r["receipt"]) if r["receipt"] else None}


def create(store, user, d):
    _ready(store)
    if user["role"] not in ("sponsor", "judge", "admin"):
        raise PermissionError("tenant staff required")
    tenant = user["tenant"]
    ev = _events(store, tenant)
    count = len(ev)
    head = ev[-1]["sha256"] if ev else "GENESIS"
    payload = {"type": "checkpoint", "tenant": tenant, "count": count, "head": head,
               "created": int(time.time())}
    digest, sig = app.sign(payload)
    receipt = {"payload": payload, "sha256": digest, "signature": sig, "signing": "Ed25519"}
    with store.db:
        cur = store.db.execute("INSERT INTO checkpoints(tenant,count,head,created,created_by,receipt) "
                               "VALUES(?,?,?,?,?,?)", (tenant, count, head, time.time(), user["id"],
                                                       json.dumps(receipt)))
        cid = cur.lastrowid
    store.audit(user["id"], "checkpoint_created", "%s %s" % (cid, head[:12]))
    return 201, _view(_row(store, user, cid))


def list_checkpoints(store, user):
    _ready(store)
    rows = store.db.execute("SELECT * FROM checkpoints WHERE tenant=? ORDER BY id DESC LIMIT 100",
                            (user["tenant"],)).fetchall()
    return 200, {"checkpoints": [_view(dict(r)) for r in rows]}


def verify(store, user, cid):
    _ready(store)
    r = _row(store, user, cid)
    problems = []
    receipt = json.loads(r["receipt"]) if r["receipt"] else None
    if not receipt:
        problems.append("checkpoint has no signature")
    elif not app.verify_receipt(receipt):
        problems.append("checkpoint signature is invalid")
    elif (receipt["payload"].get("count") != r["count"] or receipt["payload"].get("head") != r["head"]
          or receipt["payload"].get("tenant") != r["tenant"]):
        problems.append("the signed payload does not match the stored checkpoint")
    ev = _events(store, r["tenant"])
    behind = None
    if len(ev) < r["count"]:
        problems.append("rollback: the live chain has %d events, the checkpoint recorded %d" % (len(ev), r["count"]))
    elif r["count"] and ev[r["count"] - 1]["sha256"] != r["head"]:
        problems.append("rewritten: the event at position %d no longer matches the checkpointed head" % r["count"])
    else:
        behind = len(ev) - r["count"]
    return 200, {"valid": not problems, "problems": problems, "count": r["count"],
                 "live_count": len(ev), "behind": behind}


def dispatch(method, path, user, data=None):
    store = app.STORE
    _ready(store)
    parts = [p for p in path.strip("/").split("/") if p]
    try:
        if method == "GET" and path.rstrip("/") == "/checkpoints":
            return list_checkpoints(store, user)
        if method == "POST":
            if path == "/checkpoints":
                return create(store, user, data or {})
            if len(parts) == 3 and parts[0] == "checkpoints" and parts[2] == "verify":
                return verify(store, user, int(parts[1]))
        return 404, {"error": "not found"}
    except PermissionError as e:
        return 403, {"error": str(e)}
    except ValueError as e:
        return 400, {"error": str(e)}
