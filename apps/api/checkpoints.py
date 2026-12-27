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
import hashlib, json, time
from datetime import datetime, timezone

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
    """Read one ordered snapshot and check storage metadata as well as signatures."""
    rows = store.db.execute("SELECT seq,sha,receipt FROM events WHERE tenant=? ORDER BY seq", (tenant,)).fetchall()
    events = []
    for i, row in enumerate(rows, 1):
        try:
            r = json.loads(row["receipt"])
            if row["seq"] != i or r["sha256"] != row["sha"] or r["payload"]["tenant"] != tenant:
                return events, len(rows), False
            events.append(r)
        except (ValueError, TypeError, KeyError):
            return events, len(rows), False
    valid = not events or app.verify_events(events, None, len(events), events[-1]["sha256"])
    return events, len(rows), valid



def merkle_root(hashes):
    """Same binary hash-tree convention as the standalone OSRP verifier."""
    if not hashes:
        return hashlib.sha256(b"").hexdigest()
    level = [bytes.fromhex(h) for h in hashes]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [hashlib.sha256(level[i] + level[i+1]).digest()
                 for i in range(0, len(level), 2)]
    return level[0].hex()


def anchor_metadata_valid(payload):
    """Root-only historical checkpoints remain valid; new anchors bind UTC day and algorithm."""
    if not any(k in payload for k in ("anchor_day","merkle_alg")):
        return True
    try:
        return (type(payload.get("created")) is int and payload["created"] >= 0
                and payload["anchor_day"] == datetime.fromtimestamp(payload["created"], timezone.utc).date().isoformat()
                and payload["merkle_alg"] == "sha256-pair-duplicate-last-v1"
                and isinstance(payload.get("merkle_root"),str) and len(payload["merkle_root"]) == 64)
    except (KeyError, ValueError, TypeError, OverflowError, OSError):
        return False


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
    ev, count, valid = _events(store, tenant)
    if not valid:
        raise ValueError("cannot checkpoint an invalid event chain")
    head = ev[-1]["sha256"] if ev else "GENESIS"
    created = int(time.time())
    payload = {"type": "checkpoint", "tenant": tenant, "count": count, "head": head,
               "created": created, "anchor_day": datetime.fromtimestamp(created, timezone.utc).date().isoformat(),
               "merkle_alg": "sha256-pair-duplicate-last-v1", "merkle_root": merkle_root([r["sha256"] for r in ev])}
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
    try:
        receipt = json.loads(r["receipt"]) if r["receipt"] else None
    except (ValueError, TypeError):
        receipt = None
    if not receipt:
        problems.append("checkpoint has no valid signature envelope")
    elif not app.verify_receipt(receipt):
        problems.append("checkpoint signature is invalid")
    elif (receipt["payload"].get("type") != "checkpoint"
          or type(receipt["payload"].get("count")) is not int
          or receipt["payload"]["count"] < 0
          or receipt["payload"].get("count") != r["count"]
          or receipt["payload"].get("head") != r["head"]
          or receipt["payload"].get("tenant") != r["tenant"]
          or not anchor_metadata_valid(receipt["payload"])
          or (r["count"] == 0 and r["head"] != "GENESIS")):
        problems.append("the signed payload does not match the stored checkpoint")
    ev, live_count, valid_chain = _events(store, r["tenant"])
    behind = None
    if not valid_chain:
        problems.append("rewritten or invalid live chain: receipt, link or storage metadata failed verification")
    if type(r["count"]) is not int or r["count"] < 0:
        problems.append("invalid stored checkpoint count")
    elif live_count < r["count"]:
        problems.append("rollback: the live chain has %d events, the checkpoint recorded %d" % (live_count, r["count"]))
    elif valid_chain:
        if r["count"] and ev[r["count"] - 1]["sha256"] != r["head"]:
            problems.append("rewritten: the event at position %d no longer matches the checkpointed head" % r["count"])
        elif not problems:
            if "merkle_root" in receipt["payload"] and merkle_root([e["sha256"] for e in ev[:r["count"]]]) != receipt["payload"]["merkle_root"]:
                problems.append("checkpoint Merkle root mismatch")
            else:
                behind = live_count - r["count"]
    return 200, {"valid": not problems, "problems": problems, "count": r["count"],
                 "live_count": live_count, "behind": behind}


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
