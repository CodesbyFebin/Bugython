"""Ultimate 3.1 module pack — the next 10 modules.

TeamSpace, ComplianceCenter, DisclosureCenter, DisputeCourt, ProofVault,
ReplayLab, TrustGraph, Hackbot AI, AI Security Arena, ModelBench.

State lives in the same SQLite store as the core. Nothing here simulates a result:
where a capability is not real (LLM inference, lab execution) the response says so.
"""
import hashlib, json, os, re, secrets, time

import app
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

GET_PATHS = {"/teams", "/compliance", "/disclosures", "/disputes", "/vault", "/replay",
             "/trust", "/hackbot", "/arena", "/bench"}
POST_PATHS = {"/teams", "/teams/invite", "/teams/accept", "/disclosures", "/disclosures/advance",
              "/disputes", "/disputes/decide", "/vault", "/vault/reveal", "/replay/package",
              "/replay/verify", "/trust/revoke", "/hackbot/assess", "/arena/run", "/bench/run"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS teams(id INTEGER PRIMARY KEY, name TEXT NOT NULL, owner_id INTEGER NOT NULL, tenant TEXT, created REAL);
CREATE TABLE IF NOT EXISTS team_members(team_id INTEGER NOT NULL, user_id INTEGER NOT NULL, role TEXT NOT NULL, UNIQUE(team_id,user_id));
CREATE TABLE IF NOT EXISTS team_invites(code TEXT PRIMARY KEY, team_id INTEGER NOT NULL, email TEXT NOT NULL, created REAL, accepted INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS disclosures(id INTEGER PRIMARY KEY, submission_id INTEGER NOT NULL, tenant TEXT, state TEXT NOT NULL, advisory TEXT, created REAL, updated REAL);
CREATE TABLE IF NOT EXISTS disputes(id INTEGER PRIMARY KEY, submission_id INTEGER NOT NULL, tenant TEXT, hunter_id INTEGER NOT NULL, reason TEXT, state TEXT NOT NULL, outcome TEXT, judge_id INTEGER, created REAL, decided REAL);
CREATE TABLE IF NOT EXISTS vault(id INTEGER PRIMARY KEY, tenant TEXT, submission_id INTEGER, owner_id INTEGER, name TEXT, sha256 TEXT, ciphertext BLOB, created REAL);
CREATE TABLE IF NOT EXISTS replay_packages(id INTEGER PRIMARY KEY, tenant TEXT, submission_id INTEGER, package TEXT, created REAL);
CREATE TABLE IF NOT EXISTS hackbot_assessments(id INTEGER PRIMARY KEY, submission_id INTEGER, tenant TEXT, assessment TEXT, created REAL);
CREATE TABLE IF NOT EXISTS bench_runs(id INTEGER PRIMARY KEY, tenant TEXT, model TEXT, dataset TEXT, metrics TEXT, digest TEXT, created REAL);
"""


def _ready(store):
    if getattr(store, "_ext_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(SCHEMA)
    store.db.commit()
    store._ext_ready = True


def _staff(user):
    return user["role"] in ("sponsor", "judge", "admin")


# ------------------------------------------------------------------ Hackbot AI baseline

def assess_report(title, vtype, endpoint, target, vector, score):
    """Deterministic, non-LLM report-quality baseline. No model inference."""
    checks = [
        ("Title is specific", len((title or "").strip()) >= 10),
        ("Endpoint looks like a path", (endpoint or "").startswith("/") and len(endpoint or "") > 1),
        ("Target is named", bool((target or "").strip())),
        ("CVSS 3.1 vector present", (vector or "").startswith("CVSS:3.1/")),
        ("Severity is material (>= 4.0)", float(score or 0) >= 4.0),
        ("Vulnerability type stated", bool((vtype or "").strip())),
    ]
    passed = sum(1 for _, ok in checks if ok)
    quality = round(100 * passed / len(checks))
    return {
        "quality": quality,
        "checks": [{"name": n, "ok": bool(ok)} for n, ok in checks],
        "recommendation": "accept_for_triage" if quality >= 60 else "needs_more_detail",
        "engine": "deterministic-rule-baseline-v1",
        "llm": False,
    }


# ------------------------------------------------------------------ ModelBench frozen set

def _build_dataset():
    """The frozen 200-case dataset (deterministic, fixed seed).

    100 well-formed reports, 70 incomplete ones, and 30 that are complete in form
    but say nothing specific ("possible issue on the site"). The last group is
    the honest ceiling of a rule baseline: it cannot tell a vague report from a
    real one, so those are its expected false positives.
    """
    import random
    rnd = random.Random(20261226)
    issues = [("Reflected XSS", "XSS"), ("Stored XSS", "XSS"), ("SQL injection", "SQLi"),
              ("IDOR", "IDOR"), ("Broken access control", "BAC"), ("Server-side request forgery", "SSRF"),
              ("Open redirect", "Open redirect"), ("JWT algorithm confusion", "Auth bypass"),
              ("Mass assignment", "Mass assignment"), ("Command injection", "Command injection"),
              ("Path traversal", "Path traversal"), ("Cross-site request forgery", "CSRF"),
              ("Insecure deserialization", "Deserialization"), ("Prototype pollution", "Prototype pollution"),
              ("Unrestricted file upload", "File upload"), ("Race condition", "Race condition")]
    surfaces = ["the search parameter", "the invoice download endpoint", "the profile bio field",
                "the order filter parameter", "the admin export endpoint", "the image fetcher",
                "the login return path", "the session cookie handler", "the user update endpoint",
                "the coupon code field", "the webhook callback", "the document preview renderer"]
    endpoints = ["/search?q=", "/api/invoices/{id}/pdf", "/profile/bio", "/orders?filter=", "/admin/export",
                 "/api/fetch?url=", "/login?next=", "/api/session", "/api/users/me", "/cart/coupon",
                 "/api/webhooks", "/preview?doc="]
    vectors = [("CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:L/I:L/A:N", 6.1),
               ("CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N", 6.5),
               ("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", 9.8),
               ("CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:N", 8.1),
               ("CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:N/A:N", 7.7),
               ("CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:L/I:N/A:N", 4.3),
               ("CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:N", 7.4)]
    targets = ["shop.example", "api.shop.example", "app.shop.example"]
    vague_titles = ["Possible issue on the site", "Security problem found", "There is a problem with the page",
                    "Found a bug in the app", "Potential vulnerability", "Something looks wrong here",
                    "Suspicious behaviour observed", "Maybe a security issue", "Unusual response from the server",
                    "I think this is exploitable"]
    cases = []
    n = 0
    for i in range(100):                                   # 100 well-formed reports
        n += 1
        issue, vtype = issues[i % len(issues)]
        vec, score = vectors[i % len(vectors)]
        cases.append({"id": "B%03d" % n, "label": "accept", "report": {
            "title": "%s in %s" % (issue, surfaces[(i * 5) % len(surfaces)]),
            "vtype": vtype, "endpoint": endpoints[(i * 3) % len(endpoints)],
            "target": targets[i % len(targets)], "vector": vec, "score": score}})
    incomplete = [
        {"title": "xss", "vtype": "XSS", "endpoint": "search", "target": "",
         "vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:N/I:N/A:N", "score": 0.0},
        {"title": "Bug", "vtype": "XSS", "endpoint": "/", "target": "shop.example", "vector": "", "score": 0.0},
        {"title": "Found something", "vtype": "", "endpoint": "none", "target": "", "vector": "", "score": 0.0},
        {"title": "test", "vtype": "XSS", "endpoint": "test", "target": "test",
         "vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:N", "score": 0.0},
        {"title": "Check this", "vtype": "?", "endpoint": "http://shop.example/x", "target": "", "vector": "", "score": 0.0},
    ]
    for i in range(70):                                    # 70 incomplete reports
        n += 1
        cases.append({"id": "B%03d" % n, "label": "reject", "report": dict(incomplete[i % len(incomplete)])})
    for i in range(30):                                    # 30 complete but vague reports
        n += 1
        cases.append({"id": "B%03d" % n, "label": "reject", "report": {
            "title": vague_titles[i % len(vague_titles)], "vtype": "Other",
            "endpoint": ["/home", "/account", "/index", "/profile", "/help"][i % 5],
            "target": "shop.example", "vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N", "score": 5.3}})
    rnd.shuffle(cases)
    return cases


BENCH_DATASET = _build_dataset()


def _bench_digest():
    return hashlib.sha256(json.dumps(BENCH_DATASET, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def run_benchmark():
    tp = fp = fn = tn = 0
    for case in BENCH_DATASET:
        r = case["report"]
        a = assess_report(r["title"], r["vtype"], r["endpoint"], r["target"], r["vector"], r["score"])
        predicted = "accept" if a["quality"] >= 60 else "reject"
        if predicted == "accept" and case["label"] == "accept": tp += 1
        elif predicted == "accept" and case["label"] == "reject": fp += 1
        elif predicted == "reject" and case["label"] == "accept": fn += 1
        else: tn += 1
    n = tp + fp + fn + tn
    return {
        "n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "accuracy": round((tp + tn) / n, 3) if n else 0,
        "precision": round(tp / (tp + fp), 3) if tp + fp else 0,
        "recall": round(tp / (tp + fn), 3) if tp + fn else 0,
    }


# ------------------------------------------------------------------ ProofVault crypto

def _vault_key(store):
    row = store.db.execute("SELECT v FROM meta WHERE k='vault_salt'").fetchone()
    if not row:
        salt = secrets.token_bytes(16).hex()
        store.db.execute("INSERT OR IGNORE INTO meta VALUES('vault_salt', ?)", (salt,))
        store.db.commit()
        row = store.db.execute("SELECT v FROM meta WHERE k='vault_salt'").fetchone()
    return Scrypt(salt=bytes.fromhex(row[0]), length=32, n=2 ** 14, r=8, p=1).derive(
        (os.environ.get("BUGYTHON_KEY_PASS") or os.environ.get("BUGBOUNTYTHON_KEY_PASS", "")).encode())


def _vault_encrypt(store, text):
    nonce = secrets.token_bytes(12)
    return nonce + AESGCM(_vault_key(store)).encrypt(nonce, text.encode(), None)


def _vault_decrypt(store, blob):
    return AESGCM(_vault_key(store)).decrypt(bytes(blob[:12]), bytes(blob[12:]), None).decode()


# ------------------------------------------------------------------ helpers

def _sub(store, sid):
    return store.db.execute("SELECT * FROM submissions WHERE id=?", (sid,)).fetchone()


def _int(v, name):
    if type(v) is not int:
        raise ValueError(name + " must be an integer")
    return v


# ------------------------------------------------------------------ GET

def get(store, user, path):
    _ready(store)
    if path not in GET_PATHS:
        return None

    if path == "/teams":
        rows = store.db.execute(
            "SELECT t.id,t.name,t.owner_id,t.created,m.role FROM teams t JOIN team_members m "
            "ON m.team_id=t.id WHERE m.user_id=? ORDER BY t.id", (user["id"],)).fetchall()
        teams = []
        for r in rows:
            mem = store.db.execute("SELECT user_id, role FROM team_members WHERE team_id=? ORDER BY user_id",
                                   (r["id"],)).fetchall()
            teams.append({"id": r["id"], "name": r["name"], "owner_id": r["owner_id"], "role": r["role"],
                          "members": [{"user_id": m["user_id"], "role": m["role"]} for m in mem]})
        inv = store.db.execute(
            "SELECT i.code, i.team_id, t.name FROM team_invites i JOIN teams t ON t.id=i.team_id "
            "WHERE i.email=? AND i.accepted=0", (user["email"].lower(),)).fetchall()
        return 200, {"teams": teams, "invites": [dict(i) for i in inv]}

    if path == "/compliance":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        controls = []
        live = store.db.execute("SELECT * FROM challenges WHERE status='live'").fetchall()
        bad = [c["id"] for c in live if not store.authorized(c)]
        controls.append({"id": "C-01", "name": "Every live challenge has a valid authorization receipt",
                         "ok": not bad, "detail": f"{len(live)} live, {len(bad)} without authorization"})
        missing = 0
        for d in store.db.execute("SELECT receipt FROM decisions").fetchall():
            try:
                p = json.loads(d["receipt"])["payload"]
                if not store.logged(p.get("submission_sha256")):
                    missing += 1
            except Exception:
                missing += 1
        controls.append({"id": "C-02", "name": "Every decision references a logged submission receipt",
                         "ok": missing == 0, "detail": f"{missing} decisions without a logged submission"})
        over = store.db.execute(
            "SELECT c.id FROM challenges c WHERE COALESCE((SELECT SUM(l.amount_inr) FROM ledger l "
            "JOIN submissions s ON s.id=l.submission_id WHERE s.challenge_id=c.id),0) > c.pool_inr").fetchall()
        controls.append({"id": "C-03", "name": "Ledger totals stay inside every challenge pool",
                         "ok": not over, "detail": f"{len(over)} challenges over their pool"})
        ring_path = app.KEY_PATH + ".ring"
        enc = False
        try:
            with open(ring_path) as fh:
                ring = json.load(fh)
            enc = all("ENCRYPTED PRIVATE KEY" in k.get("priv", "") for k in ring["keys"].values())
        except Exception:
            pass
        controls.append({"id": "C-04", "name": "Signing keys are encrypted at rest",
                         "ok": enc, "detail": "keyring private keys are PKCS8-encrypted" if enc else "not encrypted"})
        n_audit = store.db.execute("SELECT COUNT(*) FROM audit").fetchone()[0]
        controls.append({"id": "C-05", "name": "Audit log is being written",
                         "ok": n_audit > 0, "detail": f"{n_audit} audit rows"})
        active_ok = False
        try:
            ring = app.keys.load(app.KEY_PATH)
            active_ok = not ring["keys"][ring["active"]]["revoked"]
        except Exception:
            pass
        controls.append({"id": "C-06", "name": "The active signing key is not revoked",
                         "ok": active_ok, "detail": "active key is valid" if active_ok else "active key missing or revoked"})
        return 200, {"controls": controls, "passed": sum(1 for c in controls if c["ok"]), "total": len(controls)}

    if path == "/disclosures":
        if _staff(user):
            rows = store.db.execute(
                "SELECT d.id,d.submission_id,d.state,d.advisory,d.created,d.updated,s.title "
                "FROM disclosures d JOIN submissions s ON s.id=d.submission_id WHERE d.tenant=? ORDER BY d.id DESC",
                (user["tenant"],)).fetchall()
        else:
            rows = store.db.execute(
                "SELECT d.id,d.submission_id,d.state,d.advisory,d.created,d.updated,s.title "
                "FROM disclosures d JOIN submissions s ON s.id=d.submission_id WHERE s.hunter_id=? ORDER BY d.id DESC",
                (user["id"],)).fetchall()
        return 200, [dict(r) for r in rows]

    if path == "/disputes":
        if _staff(user):
            rows = store.db.execute(
                "SELECT d.*, s.title FROM disputes d JOIN submissions s ON s.id=d.submission_id "
                "WHERE d.tenant=? ORDER BY d.id DESC", (user["tenant"],)).fetchall()
        else:
            rows = store.db.execute(
                "SELECT d.*, s.title FROM disputes d JOIN submissions s ON s.id=d.submission_id "
                "WHERE d.hunter_id=? ORDER BY d.id DESC", (user["id"],)).fetchall()
        return 200, [dict(r) for r in rows]

    if path == "/vault":
        if _staff(user):
            rows = store.db.execute(
                "SELECT id,submission_id,name,sha256,length(ciphertext) size,created FROM vault "
                "WHERE tenant=? ORDER BY id DESC", (user["tenant"],)).fetchall()
        else:
            rows = store.db.execute(
                "SELECT id,submission_id,name,sha256,length(ciphertext) size,created FROM vault "
                "WHERE owner_id=? ORDER BY id DESC", (user["id"],)).fetchall()
        return 200, [dict(r) for r in rows]

    if path == "/replay":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        rows = store.db.execute(
            "SELECT id,submission_id,created FROM replay_packages WHERE tenant=? ORDER BY id DESC",
            (user["tenant"],)).fetchall()
        out = []
        for r in rows:
            pkg = json.loads(store.db.execute("SELECT package FROM replay_packages WHERE id=?", (r["id"],)).fetchone()[0])
            out.append({"id": r["id"], "submission_id": r["submission_id"], "created": r["created"],
                        "sha256": pkg.get("sha256")})
        return 200, out

    if path == "/trust":
        ring = app.keys.load(app.KEY_PATH)
        counts = {}
        for e in store.db.execute("SELECT receipt FROM events").fetchall():
            try:
                kid = json.loads(e[0])["payload"].get("kid")
                counts[kid] = counts.get(kid, 0) + 1
            except Exception:
                pass
        keys = [{"kid": kid, "pub": k["pub"], "revoked": k["revoked"], "receipts": counts.get(kid, 0)}
                for kid, k in ring["keys"].items()]
        return 200, {"active": ring["active"], "keys": keys}

    if path == "/hackbot":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        rows = store.db.execute(
            "SELECT id,submission_id,assessment,created FROM hackbot_assessments WHERE tenant=? "
            "ORDER BY id DESC LIMIT 50", (user["tenant"],)).fetchall()
        return 200, [{"id": r["id"], "submission_id": r["submission_id"], "created": r["created"],
                      **json.loads(r["assessment"])} for r in rows]

    if path == "/arena":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        rows = store.db.execute(
            "SELECT id,metrics,created FROM bench_runs WHERE tenant=? AND dataset='tenant-decisions' "
            "ORDER BY id DESC LIMIT 50", (user["tenant"],)).fetchall()
        return 200, [{"id": r["id"], "created": r["created"], **json.loads(r["metrics"])} for r in rows]

    if path == "/bench":
        rows = store.db.execute(
            "SELECT id,metrics,digest,created FROM bench_runs WHERE dataset='frozen-200' ORDER BY id DESC LIMIT 50"
        ).fetchall()
        return 200, {"dataset_size": len(BENCH_DATASET), "dataset_digest": _bench_digest(),
                     "runs": [{"id": r["id"], "created": r["created"], "digest": r["digest"],
                               **json.loads(r["metrics"])} for r in rows]}

    return None


# ------------------------------------------------------------------ POST

def post(store, user, path, data):
    _ready(store)
    if path not in POST_PATHS:
        return None

    if path == "/teams":
        name = data.get("name")
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
            raise ValueError("team name must be 1-60 characters")
        with store.db:
            cur = store.db.execute("INSERT INTO teams(name,owner_id,tenant,created) VALUES(?,?,?,?)",
                                   (name.strip(), user["id"], user["tenant"], time.time()))
            tid = cur.lastrowid
            store.db.execute("INSERT OR IGNORE INTO team_members VALUES(?,?,?)", (tid, user["id"], "owner"))
        return 201, {"id": tid, "name": name.strip()}

    if path == "/teams/invite":
        tid = _int(data.get("team_id"), "team_id")
        email = str(data.get("email", "")).lower().strip()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("a valid email is required")
        team = store.db.execute("SELECT * FROM teams WHERE id=?", (tid,)).fetchone()
        if not team:
            raise ValueError("unknown team")
        if team["owner_id"] != user["id"] and user["role"] != "admin":
            raise PermissionError("only the team owner can invite")
        code = secrets.token_urlsafe(9)
        with store.db:
            store.db.execute("INSERT INTO team_invites(code,team_id,email,created) VALUES(?,?,?,?)",
                             (code, tid, email, time.time()))
        return 201, {"code": code, "team_id": tid, "email": email}

    if path == "/teams/accept":
        code = str(data.get("code", "")).strip()
        inv = store.db.execute("SELECT * FROM team_invites WHERE code=?", (code,)).fetchone()
        if not inv or inv["accepted"]:
            raise ValueError("unknown or already used invite code")
        if inv["email"] != user["email"].lower():
            raise PermissionError("this invite is for another email")
        with store.db:
            store.db.execute("INSERT OR IGNORE INTO team_members VALUES(?,?,?)", (inv["team_id"], user["id"], "member"))
            store.db.execute("UPDATE team_invites SET accepted=1 WHERE code=?", (code,))
        team = store.db.execute("SELECT name FROM teams WHERE id=?", (inv["team_id"],)).fetchone()
        return 200, {"team_id": inv["team_id"], "name": team["name"] if team else ""}

    if path == "/disclosures":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        sid = _int(data.get("submission_id"), "submission_id")
        sub = _sub(store, sid)
        if not sub or sub["tenant"] != user["tenant"]:
            raise PermissionError("report is not in your tenant")
        if sub["status"] != "validated":
            raise ValueError("only a validated report can be disclosed")
        advisory = str(data.get("advisory", ""))[:2000]
        with store.db:
            cur = store.db.execute(
                "INSERT INTO disclosures(submission_id,tenant,state,advisory,created,updated) VALUES(?,?,?,?,?,?)",
                (sid, sub["tenant"], "draft", advisory, time.time(), time.time()))
            did = cur.lastrowid
        return 201, {"id": did, "state": "draft"}

    if path == "/disclosures/advance":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        did = _int(data.get("id"), "id")
        row = store.db.execute("SELECT * FROM disclosures WHERE id=? AND tenant=?", (did, user["tenant"])).fetchone()
        if not row:
            raise ValueError("unknown disclosure")
        order = ["draft", "sponsor_notified", "embargoed", "published"]
        if row["state"] not in order or order.index(row["state"]) + 1 >= len(order):
            raise ValueError("already published")
        nxt = order[order.index(row["state"]) + 1]
        with store.db:
            store.db.execute("UPDATE disclosures SET state=?, updated=? WHERE id=?", (nxt, time.time(), did))
        return 200, {"id": did, "state": nxt}

    if path == "/disputes":
        sid = _int(data.get("submission_id"), "submission_id")
        sub = _sub(store, sid)
        if not sub or sub["hunter_id"] != user["id"]:
            raise PermissionError("you can only appeal your own report")
        if sub["status"] == "pending":
            raise ValueError("report has not been decided yet")
        reason = str(data.get("reason", "")).strip()
        if not 5 <= len(reason) <= 2000:
            raise ValueError("reason must be 5-2000 characters")
        if store.db.execute("SELECT 1 FROM disputes WHERE submission_id=? AND state='open'", (sid,)).fetchone():
            raise ValueError("an appeal is already open for this report")
        with store.db:
            cur = store.db.execute(
                "INSERT INTO disputes(submission_id,tenant,hunter_id,reason,state,created) VALUES(?,?,?,?,?,?)",
                (sid, sub["tenant"], user["id"], reason, "open", time.time()))
            did = cur.lastrowid
        return 201, {"id": did, "state": "open"}

    if path == "/disputes/decide":
        if user["role"] not in ("judge", "admin"):
            raise PermissionError("judge or admin role required")
        did = _int(data.get("id"), "id")
        outcome = data.get("outcome")
        if outcome not in ("upheld", "overturned"):
            raise ValueError("outcome must be upheld or overturned")
        d = store.db.execute("SELECT * FROM disputes WHERE id=? AND tenant=?", (did, user["tenant"])).fetchone()
        if not d:
            raise ValueError("unknown dispute")
        if d["state"] != "open":
            raise ValueError("dispute is already decided")
        dec = store.db.execute("SELECT receipt FROM decisions WHERE submission_id=?", (d["submission_id"],)).fetchone()
        if dec:
            try:
                if json.loads(dec["receipt"])["payload"].get("judge_id") == user["id"]:
                    raise PermissionError("cannot decide an appeal of your own decision")
            except PermissionError:
                raise
            except Exception:
                pass
        with store.db:
            store.db.execute("UPDATE disputes SET state='decided', outcome=?, judge_id=?, decided=? WHERE id=?",
                             (outcome, user["id"], time.time(), did))
        return 200, {"id": did, "state": "decided", "outcome": outcome}

    if path == "/vault":
        sid = _int(data.get("submission_id"), "submission_id")
        sub = _sub(store, sid)
        if not sub:
            raise ValueError("unknown report")
        owner_ok = sub["hunter_id"] == user["id"]
        staff_ok = _staff(user) and sub["tenant"] == user["tenant"]
        if not (owner_ok or staff_ok):
            raise PermissionError("not permitted for this report")
        name = str(data.get("name", "")).strip()[:120] or "evidence"
        content = data.get("content")
        if not isinstance(content, str) or not content:
            raise ValueError("content is required")
        if len(content) > 20000:
            raise ValueError("evidence content is limited to 20000 characters")
        sha = hashlib.sha256(content.encode()).hexdigest()
        blob = _vault_encrypt(store, content)
        with store.db:
            cur = store.db.execute(
                "INSERT INTO vault(tenant,submission_id,owner_id,name,sha256,ciphertext,created) VALUES(?,?,?,?,?,?,?)",
                (sub["tenant"], sid, user["id"], name, sha, blob, time.time()))
            vid = cur.lastrowid
        return 201, {"id": vid, "sha256": sha, "size": len(blob)}

    if path == "/vault/reveal":
        vid = _int(data.get("id"), "id")
        row = store.db.execute("SELECT * FROM vault WHERE id=?", (vid,)).fetchone()
        if not row:
            raise ValueError("unknown evidence")
        sub = _sub(store, row["submission_id"])
        if not (row["owner_id"] == user["id"] or (_staff(user) and row["tenant"] == user["tenant"])):
            raise PermissionError("not permitted for this evidence")
        text = _vault_decrypt(store, row["ciphertext"])
        if hashlib.sha256(text.encode()).hexdigest() != row["sha256"]:
            raise ValueError("integrity check failed")
        return 200, {"id": vid, "name": row["name"], "sha256": row["sha256"], "content": text}

    if path == "/replay/package":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        sid = _int(data.get("submission_id"), "submission_id")
        sub = _sub(store, sid)
        if not sub or sub["tenant"] != user["tenant"]:
            raise PermissionError("report is not in your tenant")
        dec = store.db.execute("SELECT receipt FROM decisions WHERE submission_id=?", (sid,)).fetchone()
        rem = store.find("remediation", sid)
        reg = store.find("regression", sid)
        ev = store.db.execute("SELECT sha256 FROM vault WHERE submission_id=?", (sid,)).fetchall()
        payload = {
            "type": "replay_package",
            "tenant": sub["tenant"],
            "submission_id": sid,
            "submission_sha256": json.loads(sub["receipt"])["sha256"],
            "decision_sha256": json.loads(dec["receipt"])["sha256"] if dec else None,
            "remediation_sha256": rem["sha256"] if rem else None,
            "regression_sha256": reg["sha256"] if reg else None,
            "evidence_sha256": [e[0] for e in ev],
            "executes_code": False,
            "created": int(time.time()),
        }
        digest, sig = app.sign(payload)
        pkg = {"payload": payload, "sha256": digest, "signature": sig, "signing": "Ed25519"}
        with store.db:
            cur = store.db.execute("INSERT INTO replay_packages(tenant,submission_id,package,created) VALUES(?,?,?,?)",
                                   (sub["tenant"], sid, json.dumps(pkg), time.time()))
            pid = cur.lastrowid
        return 201, {"id": pid, "package": pkg}

    if path == "/replay/verify":
        pkg = data.get("package")
        return 200, {"verified": bool(app.verify_receipt(pkg)) if isinstance(pkg, dict) else False}

    if path == "/trust/revoke":
        if user["role"] != "admin":
            raise PermissionError("admin role required")
        kid = str(data.get("kid", "")).strip()
        if not kid:
            raise ValueError("kid is required")
        app.revoke_key(kid)
        return 200, {"kid": kid, "revoked": True}

    if path == "/hackbot/assess":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        sid = _int(data.get("submission_id"), "submission_id")
        sub = _sub(store, sid)
        if not sub or sub["tenant"] != user["tenant"]:
            raise PermissionError("report is not in your tenant")
        import hackbot_llm
        a = None; llm_error = None
        if hackbot_llm.config():                       # a model is configured -> real inference
            try:
                a = hackbot_llm.assess(sub)
            except ValueError as e:
                llm_error = str(e)
        if a is None:                                  # not configured, or the call failed -> rule baseline
            a = assess_report(sub["title"], sub["vtype"], sub["endpoint"], sub["target"], sub["vector"], sub["score"])
            if llm_error:
                a["llm_error"] = llm_error
        # signed AI decision record (the AI recommends; a human still decides)
        payload = {"type": "ai_decision", "submission_id": sid, "tenant": sub["tenant"], "engine": a["engine"],
                   "verdict": a.get("verdict") or a.get("recommendation"), "quality": a["quality"],
                   "created": int(time.time())}
        try:
            digest, sig = app.sign(payload)
            a["receipt"] = {"payload": payload, "sha256": digest, "signature": sig, "signing": "Ed25519"}
        except Exception:
            pass
        with store.db:
            cur = store.db.execute("INSERT INTO hackbot_assessments(submission_id,tenant,assessment,created) VALUES(?,?,?,?)",
                                   (sid, sub["tenant"], json.dumps(a), time.time()))
            aid = cur.lastrowid
        return 201, {"id": aid, "submission_id": sid, **a}

    if path == "/arena/run":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        rows = store.db.execute(
            "SELECT * FROM submissions WHERE tenant=? AND status!='pending'", (user["tenant"],)).fetchall()
        if not rows:
            return 200, {"n": 0, "agreement": None,
                         "note": "no decided reports in this tenant yet; nothing to evaluate"}
        agree = 0
        for s in rows:
            a = assess_report(s["title"], s["vtype"], s["endpoint"], s["target"], s["vector"], s["score"])
            predicted = "validated" if a["quality"] >= 60 else "rejected"
            if predicted == s["status"]:
                agree += 1
        metrics = {"n": len(rows), "agreement": round(agree / len(rows), 3),
                   "engine": "deterministic-rule-baseline-v1", "llm": False}
        with store.db:
            store.db.execute("INSERT INTO bench_runs(tenant,model,dataset,metrics,digest,created) VALUES(?,?,?,?,?,?)",
                             (user["tenant"], "rule-baseline-v1", "tenant-decisions",
                              json.dumps(metrics), _bench_digest(), time.time()))
        return 201, metrics

    if path == "/bench/run":
        m = run_benchmark()
        with store.db:
            cur = store.db.execute(
                "INSERT INTO bench_runs(tenant,model,dataset,metrics,digest,created) VALUES(?,?,?,?,?,?)",
                (user["tenant"], "rule-baseline-v1", "frozen-200", json.dumps(m), _bench_digest(), time.time()))
            rid = cur.lastrowid
        return 201, {"id": rid, **m, "dataset_digest": _bench_digest(), "engine": "deterministic-rule-baseline-v1", "llm": False}

    return None
