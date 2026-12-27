"""Ultimate 3.1 module pack 4 — the four modules that were partial.

ScopeGuard  — scope policies: propose, approve (signs the authorization), revoke.
AdminControl — user list (aliases only), role change, disable/enable, audit.
DuplicateIQ — privacy-aware duplicate assessment for a report, stored.
RegressionGuard — structured regression evidence bound to a commit + test id,
                  explicitly marked human-attested (no code is executed).
"""
import hashlib, json, re, time

import app

GET_PATHS = {"/scopeguard", "/admin/users", "/duplicateiq", "/regressionguard"}
POST_PATHS = {"/scopeguard/policy", "/scopeguard/approve", "/scopeguard/revoke",
              "/admin/role", "/admin/disable",
              "/duplicateiq/assess", "/regressionguard/record"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS scope_policies(challenge_id TEXT PRIMARY KEY, tenant TEXT, scope TEXT, note TEXT,
    state TEXT, proposed_by INTEGER, proposed_at REAL, decided_by INTEGER, decided_at REAL);
CREATE TABLE IF NOT EXISTS user_flags(user_id INTEGER PRIMARY KEY, disabled INTEGER DEFAULT 0, updated REAL);
CREATE TABLE IF NOT EXISTS duplicate_assessments(id INTEGER PRIMARY KEY, tenant TEXT, submission_id INTEGER,
    candidates TEXT, created REAL, created_by INTEGER);
CREATE TABLE IF NOT EXISTS regression_records(id INTEGER PRIMARY KEY, tenant TEXT, submission_id INTEGER,
    commit_ref TEXT, test_id TEXT, result TEXT, evidence_sha256 TEXT, kind TEXT, recorded_by INTEGER, created REAL);
"""

HOST_RE = re.compile(r"^[a-z0-9]([a-z0-9\-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9\-]*[a-z0-9])?)+$")
COMMIT_RE = re.compile(r"^[0-9a-f]{7,40}$")


def _ready(store):
    if getattr(store, "_ext4_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(SCHEMA)
        store.db.commit()
    store._ext4_ready = True


def _staff(user):
    return user["role"] in ("sponsor", "judge", "admin")


# ------------------------------------------------------------------ ScopeGuard

def _scope_row(store, cid):
    return store.db.execute("SELECT * FROM scope_policies WHERE challenge_id=?", (cid,)).fetchone()


def _policy_dict(p):
    if not p:
        return None
    return {"scope": p["scope"], "note": p["note"], "state": p["state"],
            "proposed_at": p["proposed_at"], "decided_at": p["decided_at"]}


def get_scopeguard(store, user):
    if user["role"] == "hunter":
        rows = store.db.execute("SELECT * FROM challenges WHERE status='live' AND deadline>? ORDER BY deadline",
                                (time.time(),)).fetchall()
    else:
        rows = store.db.execute("SELECT * FROM challenges WHERE tenant=? ORDER BY id", (user["tenant"],)).fetchall()
    out = []
    for ch in rows:
        out.append({"id": ch["id"], "title": ch["title"], "scope": ch["scope"], "status": ch["status"],
                    "deadline": ch["deadline"], "authorized": bool(store.authorized(ch)),
                    "policy": _policy_dict(_scope_row(store, ch["id"]))})
    return {"challenges": out}


def post_scopeguard_policy(store, user, d):
    if user["role"] not in ("sponsor", "admin"):
        raise PermissionError("sponsor role required")
    cid = str(d.get("challenge_id", ""))
    scope = str(d.get("scope", "")).strip().lower()
    if not HOST_RE.match(scope) or len(scope) > 200:
        raise ValueError("scope must be a hostname suffix like app.example.com")
    ch = store.db.execute("SELECT * FROM challenges WHERE id=? AND tenant=?", (cid, user["tenant"])).fetchone()
    if not ch:
        raise ValueError("unknown challenge in your tenant")
    with store.db:
        store.db.execute("INSERT OR REPLACE INTO scope_policies VALUES(?,?,?,?,?,?,?,?,?)",
                         (cid, ch["tenant"], scope, str(d.get("note", ""))[:300], "proposed",
                          user["id"], time.time(), None, None))
        store.db.execute("UPDATE challenges SET scope=?, status='pending' WHERE id=?", (scope, cid))
        store.db.execute("DELETE FROM authorizations WHERE challenge_id=?", (cid,))
    store.audit(user["id"], "scope_policy_proposed", cid)
    return 201, {"challenge_id": cid, "scope": scope, "state": "proposed", "status": "pending"}


def post_scopeguard_approve(store, user, d):
    if user["role"] != "admin":
        raise PermissionError("admin role required")
    cid = str(d.get("challenge_id", ""))
    ch = store.db.execute("SELECT * FROM challenges WHERE id=?", (cid,)).fetchone()
    if not ch:
        raise ValueError("unknown challenge")
    store.approve(cid)                                  # signs the authorization receipt, sets live
    with store.db:
        store.db.execute("UPDATE scope_policies SET state='approved', decided_by=?, decided_at=? WHERE challenge_id=?",
                         (user["id"], time.time(), cid))
    store.audit(user["id"], "scope_policy_approved", cid)
    return 200, {"challenge_id": cid, "state": "approved", "authorized": True}


def post_scopeguard_revoke(store, user, d):
    if user["role"] != "admin":
        raise PermissionError("admin role required")
    cid = str(d.get("challenge_id", ""))
    ch = store.db.execute("SELECT * FROM challenges WHERE id=?", (cid,)).fetchone()
    if not ch:
        raise ValueError("unknown challenge")
    with store.db:
        store.db.execute("DELETE FROM authorizations WHERE challenge_id=?", (cid,))
        store.db.execute("UPDATE challenges SET status='pending' WHERE id=?", (cid,))
        store.db.execute("UPDATE scope_policies SET state='revoked', decided_by=?, decided_at=? WHERE challenge_id=?",
                         (user["id"], time.time(), cid))
    store.audit(user["id"], "scope_policy_revoked", cid)
    return 200, {"challenge_id": cid, "state": "revoked", "status": "pending"}


# ------------------------------------------------------------------ AdminControl

def get_admin_users(store, user):
    if user["role"] != "admin":
        raise PermissionError("admin role required")
    flags = {r["user_id"]: r["disabled"] for r in store.db.execute("SELECT user_id, disabled FROM user_flags").fetchall()}
    rows = store.db.execute("SELECT id, role, tenant FROM users ORDER BY id").fetchall()
    return {"users": [{"id": r["id"], "alias": store.alias(r["id"]), "role": r["role"], "tenant": r["tenant"],
                       "disabled": bool(flags.get(r["id"], 0)), "self": r["id"] == user["id"]} for r in rows]}


def post_admin_role(store, user, d):
    if user["role"] != "admin":
        raise PermissionError("admin role required")
    uid = int(d.get("user_id", 0))
    role = str(d.get("role", ""))
    if role not in ("hunter", "judge", "sponsor", "admin"):
        raise ValueError("bad role")
    if uid == user["id"]:
        raise ValueError("you cannot change your own role")
    if not store.db.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
        raise ValueError("unknown user")
    with store.db:
        store.db.execute("UPDATE users SET role=? WHERE id=?", (role, uid))
    store.audit(user["id"], "role_changed", "%s -> %s" % (uid, role))
    return 200, {"user_id": uid, "role": role}


def post_admin_disable(store, user, d):
    if user["role"] != "admin":
        raise PermissionError("admin role required")
    uid = int(d.get("user_id", 0))
    disabled = bool(d.get("disabled", True))
    if uid == user["id"]:
        raise ValueError("you cannot disable your own account")
    if not store.db.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
        raise ValueError("unknown user")
    with store.db:
        store.db.execute("INSERT OR REPLACE INTO user_flags(user_id, disabled, updated) VALUES(?,?,?)",
                         (uid, 1 if disabled else 0, time.time()))
        if disabled:
            store.db.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
    store.audit(user["id"], "user_disabled" if disabled else "user_enabled", str(uid))
    return 200, {"user_id": uid, "disabled": disabled}


# ------------------------------------------------------------------ DuplicateIQ

def _tokens(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def _candidates(store, sub):
    mine = _tokens(sub["title"] + " " + sub["endpoint"])
    out = []
    rows = store.db.execute(
        "SELECT * FROM submissions WHERE challenge_id=? AND id!=? AND status!='rejected' ORDER BY id",
        (sub["challenge_id"], sub["id"])).fetchall()
    for r in rows:
        theirs = _tokens(r["title"] + " " + r["endpoint"])
        sim = len(mine & theirs) / max(1, len(mine | theirs))
        same_type = r["vtype"] == sub["vtype"]
        same_ep = r["endpoint"] == sub["endpoint"]
        score = round(sim + (0.25 if same_type else 0) + (0.25 if same_ep else 0), 3)
        if same_type and (sim >= 0.3 or same_ep) or sim >= 0.5:
            out.append({"submission_id": r["id"], "similarity": round(sim, 3), "score": score,
                        "same_vtype": same_type, "same_endpoint": same_ep,
                        "title": r["title"], "state": r["status"],
                        "reporter": store.alias(r["hunter_id"])})
    out.sort(key=lambda x: (-x["score"], x["submission_id"]))
    return out[:10]


def post_duplicateiq_assess(store, user, d):
    if not _staff(user):
        raise PermissionError("sponsor, judge or admin role required")
    sid = int(d.get("submission_id", 0))
    sub = store.db.execute("SELECT * FROM submissions WHERE id=?", (sid,)).fetchone()
    if not sub or (user["role"] != "admin" and sub["tenant"] != user["tenant"]):
        raise ValueError("unknown submission in your tenant")
    cands = _candidates(store, sub)
    with store.db:
        cur = store.db.execute("INSERT INTO duplicate_assessments(tenant,submission_id,candidates,created,created_by)"
                               " VALUES(?,?,?,?,?)", (sub["tenant"], sid, json.dumps(cands), time.time(), user["id"]))
    store.audit(user["id"], "duplicate_assessed", str(sid))
    return 201, {"id": cur.lastrowid, "submission_id": sid, "candidates": cands,
                 "note": "similarity is token overlap + type/endpoint match; a judge decides"}


def get_duplicateiq(store, user):
    if not _staff(user):
        raise PermissionError("sponsor, judge or admin role required")
    rows = store.db.execute("SELECT * FROM duplicate_assessments WHERE tenant=? ORDER BY id DESC LIMIT 30",
                            (user["tenant"],)).fetchall()
    return {"assessments": [{"id": r["id"], "submission_id": r["submission_id"],
                             "candidates": json.loads(r["candidates"]), "created": r["created"]} for r in rows]}


# ------------------------------------------------------------------ RegressionGuard

def get_regressionguard(store, user):
    if not _staff(user):
        raise PermissionError("sponsor, judge or admin role required")
    rows = store.db.execute(
        "SELECT r.*, s.title FROM regression_records r LEFT JOIN submissions s ON s.id=r.submission_id"
        " WHERE r.tenant=? ORDER BY r.id DESC LIMIT 100", (user["tenant"],)).fetchall()
    return {"records": [{"id": r["id"], "submission_id": r["submission_id"], "title": r["title"],
                         "commit": r["commit_ref"], "test_id": r["test_id"], "result": r["result"],
                         "evidence_sha256": r["evidence_sha256"], "kind": r["kind"],
                         "verified": False, "created": r["created"]} for r in rows],
            "note": "human-attested evidence — no code is executed by this platform"}


def post_regressionguard_record(store, user, d):
    if user["role"] not in ("judge", "admin"):
        raise PermissionError("judge role required")
    sid = int(d.get("submission_id", 0))
    commit = str(d.get("commit", "")).strip().lower()
    test_id = str(d.get("test_id", "")).strip()
    result = str(d.get("result", "")).strip()
    if not COMMIT_RE.match(commit):
        raise ValueError("commit must be 7-40 hex characters")
    if not 1 <= len(test_id) <= 120:
        raise ValueError("test_id must be 1-120 characters")
    if result not in ("passed", "failed"):
        raise ValueError("result must be passed or failed")
    sub = store.db.execute("SELECT * FROM submissions WHERE id=?", (sid,)).fetchone()
    if not sub or (user["role"] != "admin" and sub["tenant"] != user["tenant"]):
        raise ValueError("unknown submission in your tenant")
    if sub["status"] == "pending":
        raise ValueError("submission has no decision yet")
    fix = store.find("remediation", sid)
    if fix and fix["payload"]["commit"] != commit:
        raise ValueError("commit does not match the recorded remediation commit")
    digest = hashlib.sha256(("|".join([str(sid), commit, test_id, result])).encode()).hexdigest()
    with store.db:
        cur = store.db.execute(
            "INSERT INTO regression_records(tenant,submission_id,commit_ref,test_id,result,evidence_sha256,"
            "kind,recorded_by,created) VALUES(?,?,?,?,?,?,?,?,?)",
            (sub["tenant"], sid, commit, test_id, result, digest, "human_attested", user["id"], time.time()))
    store.audit(user["id"], "regression_recorded", "%s %s" % (sid, test_id))
    return 201, {"id": cur.lastrowid, "submission_id": sid, "commit": commit, "test_id": test_id,
                 "result": result, "evidence_sha256": digest, "kind": "human_attested", "verified": False}


# ------------------------------------------------------------------ dispatch

GET = {"/scopeguard": get_scopeguard, "/admin/users": get_admin_users,
       "/duplicateiq": get_duplicateiq, "/regressionguard": get_regressionguard}
POST = {"/scopeguard/policy": post_scopeguard_policy, "/scopeguard/approve": post_scopeguard_approve,
        "/scopeguard/revoke": post_scopeguard_revoke, "/admin/role": post_admin_role,
        "/admin/disable": post_admin_disable, "/duplicateiq/assess": post_duplicateiq_assess,
        "/regressionguard/record": post_regressionguard_record}


def get(store, user, path):
    _ready(store)
    return 200, GET[path](store, user)


def post(store, user, path, data):
    _ready(store)
    return POST[path](store, user, data)
