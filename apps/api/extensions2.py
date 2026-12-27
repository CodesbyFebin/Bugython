"""Ultimate 3.1 module pack 2 — the next 10 modules.

AgentGovernance, CyberAcademy, CyberLab, CampusLeague, TalentHub,
SponsorHub, ProgramMarketplace, ResearcherContracts, FundingCenter,
DevSecOps Connect.

All state is in the same SQLite store. Nothing here executes code or calls an
external service; where a capability is not real the response says so.
"""
import hashlib, json, re, secrets, time

import app
import hackasandbox

GET_PATHS = {"/agents", "/academy", "/labs", "/campus", "/talent", "/sponsorhub",
             "/marketplace", "/contracts", "/funding", "/devsecops"}
POST_PATHS = {"/agents/request", "/agents/decide", "/academy/complete", "/labs/start",
              "/labs/end", "/campus/institution", "/campus/join", "/talent/profile",
              "/sponsorhub/profile", "/sponsorhub/verify", "/contracts", "/contracts/accept",
              "/funding/allocate", "/devsecops/link"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS agent_actions(id INTEGER PRIMARY KEY, tenant TEXT, agent TEXT, action TEXT, subject TEXT, state TEXT, requested_by INTEGER, decided_by INTEGER, note TEXT, receipt TEXT, created REAL, decided REAL);
CREATE TABLE IF NOT EXISTS academy_courses(id INTEGER PRIMARY KEY, slug TEXT UNIQUE, title TEXT, domain TEXT, level TEXT, summary TEXT);
CREATE TABLE IF NOT EXISTS academy_lessons(id INTEGER PRIMARY KEY, course_id INTEGER, ord INTEGER, title TEXT, body TEXT);
CREATE TABLE IF NOT EXISTS academy_progress(user_id INTEGER, lesson_id INTEGER, at REAL, UNIQUE(user_id,lesson_id));
CREATE TABLE IF NOT EXISTS labs(id INTEGER PRIMARY KEY, slug TEXT UNIQUE, title TEXT, domain TEXT, difficulty TEXT, objectives TEXT);
CREATE TABLE IF NOT EXISTS lab_sessions(id INTEGER PRIMARY KEY, lab_id INTEGER, user_id INTEGER, challenge_id TEXT, state TEXT, created REAL, ended REAL);
CREATE TABLE IF NOT EXISTS institutions(id INTEGER PRIMARY KEY, name TEXT UNIQUE, code TEXT UNIQUE, owner_id INTEGER, created REAL);
CREATE TABLE IF NOT EXISTS institution_members(institution_id INTEGER, user_id INTEGER, role TEXT, UNIQUE(institution_id,user_id));
CREATE TABLE IF NOT EXISTS talent_profiles(user_id INTEGER PRIMARY KEY, headline TEXT, skills TEXT, consent INTEGER DEFAULT 0, updated REAL);
CREATE TABLE IF NOT EXISTS sponsor_profiles(tenant TEXT PRIMARY KEY, org_name TEXT, contact TEXT, verified INTEGER DEFAULT 0, verified_by INTEGER, verified_at REAL, updated REAL);
CREATE TABLE IF NOT EXISTS contracts(id INTEGER PRIMARY KEY, tenant TEXT, version INTEGER, title TEXT, body TEXT, created REAL, created_by INTEGER);
CREATE TABLE IF NOT EXISTS contract_acceptances(contract_id INTEGER, user_id INTEGER, accepted_at REAL, digest TEXT, UNIQUE(contract_id,user_id));
CREATE TABLE IF NOT EXISTS funding_allocations(id INTEGER PRIMARY KEY, tenant TEXT, challenge_id TEXT, amount_inr INTEGER, note TEXT, created REAL, created_by INTEGER);
CREATE TABLE IF NOT EXISTS repo_links(id INTEGER PRIMARY KEY, tenant TEXT, challenge_id TEXT, repo TEXT, branch TEXT, created REAL, created_by INTEGER);
"""

COURSES = [
    ("web-basics", "Web application security basics", "Web", "beginner",
     "XSS, access control and injection, the three bugs that fill most reports.",
     [("Reflected vs stored XSS",
       "Reflected XSS echoes input in the response; stored XSS saves it and serves it to other users later. "
       "The fix for both is context-aware output encoding, not a blocklist. A report is stronger when it names the "
       "sink (innerHTML, template, attribute) and the context the payload lands in."),
      ("Access control and IDOR",
       "An IDOR is a missing ownership check: the server trusts an id from the client without checking that the caller "
       "owns the object. It is a BOLA when the same thing happens in an API. The proof is two accounts and the same "
       "request with the other account's id."),
      ("Injection",
       "SQL, command and template injection all come from building code by joining strings. Parameterised queries, "
       "argument arrays and autoescaping are the fixes. Severity depends on what the injected code can reach.")]),
    ("api-security", "API security essentials", "API", "beginner",
     "Object-level authorisation, mass assignment and rate limits.",
     [("BOLA in REST APIs",
       "Broken object level authorisation is the number-one API risk. Every endpoint that takes an object id must "
       "check that the authenticated principal may act on that object, not just that they are logged in."),
      ("Mass assignment",
       "If a handler binds the whole request body onto a model, a client can set fields it never should: role, "
       "verified, balance. The fix is an explicit allow-list of writable fields.")]),
    ("crypto-assurance", "Cryptographic assurance", "Crypto", "intermediate",
     "What a hash proves, what a signature proves, and why canonical form matters.",
     [("Hash vs signature",
       "A SHA-256 digest proves the bytes are unchanged. An Ed25519 signature also proves who produced them and "
       "that they were signed with that key. A hash alone is not authorship."),
      ("Why canonical JSON matters",
       "Two JSON encodings can carry the same data and hash differently. RFC 8785 fixes one canonical form so a "
       "receipt verifies on any machine. Without it, verification depends on key order and number formatting.")]),
]

LABS = [
    ("xss-toy", "Reflected XSS in a toy search page", "Web", "beginner",
     "Find the unescaped reflection, show the sink, propose the encoding fix."),
    ("idor-mock", "IDOR in a mock invoice API", "API", "beginner",
     "Compare two accounts' requests for the same object id."),
    ("jwt-mock", "JWT algorithm confusion in a mock session service", "Crypto", "intermediate",
     "Explain why accepting 'none' or a mismatched key breaks the signature check."),
    ("ssrf-mock", "SSRF in a mock image fetcher", "Cloud", "intermediate",
     "Trace how a server-side fetch reaches an internal address."),
]


def _ready(store):
    if getattr(store, "_ext2_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(SCHEMA)
    for slug, title, domain, level, summary, lessons in COURSES:
        cur = store.db.execute(
            "INSERT OR IGNORE INTO academy_courses(slug,title,domain,level,summary) VALUES(?,?,?,?,?)",
            (slug, title, domain, level, summary))
        if cur.rowcount:
            cid = cur.lastrowid
            for i, (lt, body) in enumerate(lessons, 1):
                store.db.execute("INSERT INTO academy_lessons(course_id,ord,title,body) VALUES(?,?,?,?)",
                                 (cid, i, lt, body))
    for slug, title, domain, diff, obj in LABS:
        store.db.execute("INSERT OR IGNORE INTO labs(slug,title,domain,difficulty,objectives) VALUES(?,?,?,?,?)",
                         (slug, title, domain, diff, obj))
    store.db.commit()
    store._ext2_ready = True


def _staff(user):
    return user["role"] in ("sponsor", "judge", "admin")


def _int(v, name):
    if type(v) is not int:
        raise ValueError(name + " must be an integer")
    return v


# ------------------------------------------------------------------ GET

def get(store, user, path):
    _ready(store)
    if path not in GET_PATHS:
        return None

    if path == "/agents":
        if _staff(user):
            rows = store.db.execute("SELECT * FROM agent_actions WHERE tenant=? ORDER BY id DESC",
                                    (user["tenant"],)).fetchall()
        else:
            rows = store.db.execute("SELECT * FROM agent_actions WHERE requested_by=? ORDER BY id DESC",
                                    (user["id"],)).fetchall()
        return 200, [dict(r) for r in rows]

    if path == "/academy":
        courses = []
        total = done = 0
        for c in store.db.execute("SELECT * FROM academy_courses ORDER BY id").fetchall():
            lessons = store.db.execute("SELECT id,ord,title,body FROM academy_lessons WHERE course_id=? ORDER BY ord",
                                       (c["id"],)).fetchall()
            marks = {r[0] for r in store.db.execute(
                "SELECT lesson_id FROM academy_progress WHERE user_id=?", (user["id"],)).fetchall()}
            out = [dict(l, done=l["id"] in marks) for l in lessons]
            total += len(out)
            done += sum(1 for l in out if l["done"])
            courses.append({"id": c["id"], "slug": c["slug"], "title": c["title"], "domain": c["domain"],
                            "level": c["level"], "summary": c["summary"], "lessons": out})
        return 200, {"courses": courses, "completed": done, "total": total}

    if path == "/labs":
        labs = [dict(r) for r in store.db.execute("SELECT * FROM labs ORDER BY id").fetchall()]
        sessions = [dict(r) for r in store.db.execute(
            "SELECT s.*, l.title FROM lab_sessions s JOIN labs l ON l.id=s.lab_id WHERE s.user_id=? ORDER BY s.id DESC",
            (user["id"],)).fetchall()]
        return 200, {"labs": labs, "sessions": sessions, "execution": "disabled",
                     "runtime": hackasandbox.status()}

    if path == "/campus":
        rows = store.db.execute("SELECT * FROM institutions ORDER BY id").fetchall()
        mine = {r[0] for r in store.db.execute(
            "SELECT institution_id FROM institution_members WHERE user_id=?", (user["id"],)).fetchall()}
        out = []
        for inst in rows:
            pts = store.db.execute(
                "SELECT COALESCE(SUM(l.points),0) p, COUNT(l.id) n FROM ledger l "
                "JOIN institution_members m ON m.user_id=l.hunter_id WHERE m.institution_id=?",
                (inst["id"],)).fetchone()
            members = store.db.execute(
                "SELECT COUNT(*) FROM institution_members WHERE institution_id=?", (inst["id"],)).fetchone()[0]
            out.append({"id": inst["id"], "name": inst["name"], "code": inst["code"], "members": members,
                        "points": pts["p"], "validated": pts["n"], "mine": inst["id"] in mine})
        out.sort(key=lambda x: -x["points"])
        return 200, {"institutions": out, "mine": sorted(mine)}

    if path == "/talent":
        p = store.db.execute("SELECT * FROM talent_profiles WHERE user_id=?", (user["id"],)).fetchone()
        mine = dict(p) if p else None
        rows = store.db.execute(
            "SELECT p.user_id,p.headline,p.skills,p.consent,p.updated FROM talent_profiles p "
            "WHERE p.consent=1 ORDER BY p.updated DESC LIMIT 100").fetchall()
        out = []
        for r in rows:
            n = store.db.execute("SELECT COUNT(*) FROM submissions WHERE hunter_id=? AND status='validated'",
                                 (r["user_id"],)).fetchone()[0]
            out.append({"alias": store.alias(r["user_id"]), "headline": r["headline"], "skills": r["skills"],
                        "validated": n, "updated": r["updated"]})
        return 200, {"profile": mine, "profiles": out, "consent_required": True}

    if path == "/sponsorhub":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        p = store.db.execute("SELECT * FROM sponsor_profiles WHERE tenant=?", (user["tenant"],)).fetchone()
        return 200, {"profile": dict(p) if p else None, "verified": bool(p and p["verified"])}

    if path == "/marketplace":
        rows = store.db.execute(
            "SELECT c.id,c.title,c.track,c.scope,c.pool_inr,c.deadline,c.tenant FROM challenges c "
            "WHERE c.status='live' AND c.deadline>? ORDER BY c.deadline", (time.time(),)).fetchall()
        out = []
        for c in rows:
            ch = store.db.execute("SELECT * FROM challenges WHERE id=?", (c["id"],)).fetchone()
            if not store.authorized(ch):
                continue
            sp = store.db.execute("SELECT org_name FROM sponsor_profiles WHERE tenant=?", (c["tenant"],)).fetchone()
            out.append({"id": c["id"], "title": c["title"], "track": c["track"], "scope": c["scope"],
                        "pool_inr": c["pool_inr"], "deadline": c["deadline"],
                        "sponsor": sp["org_name"] if sp and sp["org_name"]
                        else "sponsor-" + hashlib.sha256(str(c["tenant"]).encode()).hexdigest()[:8],
                        "joined": bool(store.db.execute(
                            "SELECT 1 FROM joins WHERE user_id=? AND challenge_id=?", (user["id"], c["id"])).fetchone())})
        return 200, out

    if path == "/contracts":
        if _staff(user):
            tenants = [user["tenant"]]
        else:
            tenants = [r[0] for r in store.db.execute(
                "SELECT DISTINCT c.tenant FROM joins j JOIN challenges c ON c.id=j.challenge_id WHERE j.user_id=?",
                (user["id"],)).fetchall()]
        out = []
        for t in tenants:
            for c in store.db.execute("SELECT * FROM contracts WHERE tenant=? ORDER BY version DESC", (t,)).fetchall():
                acc = store.db.execute("SELECT 1 FROM contract_acceptances WHERE contract_id=? AND user_id=?",
                                       (c["id"], user["id"])).fetchone()
                out.append({"id": c["id"], "tenant": c["tenant"], "version": c["version"], "title": c["title"],
                            "body": c["body"], "created": c["created"], "accepted": bool(acc)})
        return 200, out

    if path == "/funding":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        rows = store.db.execute(
            "SELECT c.id,c.title,c.pool_inr, COALESCE((SELECT SUM(l.amount_inr) FROM ledger l "
            "JOIN submissions s ON s.id=l.submission_id WHERE s.challenge_id=c.id),0) spent "
            "FROM challenges c WHERE c.tenant=? ORDER BY c.id", (user["tenant"],)).fetchall()
        out = [{"challenge_id": r["id"], "title": r["title"], "pool_inr": r["pool_inr"], "spent": r["spent"],
                "remaining": r["pool_inr"] - r["spent"]} for r in rows]
        allocs = [dict(a) for a in store.db.execute(
            "SELECT * FROM funding_allocations WHERE tenant=? ORDER BY id DESC", (user["tenant"],)).fetchall()]
        return 200, {"challenges": out, "allocations": allocs}

    if path == "/devsecops":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        rows = store.db.execute(
            "SELECT r.*, c.title FROM repo_links r JOIN challenges c ON c.id=r.challenge_id "
            "WHERE r.tenant=? ORDER BY r.id DESC", (user["tenant"],)).fetchall()
        return 200, [dict(r) for r in rows]

    return None


# ------------------------------------------------------------------ POST

def post(store, user, path, data):
    _ready(store)
    if path not in POST_PATHS:
        return None

    if path == "/agents/request":
        agent = str(data.get("agent", "")).strip()[:60] or "agent"
        action = str(data.get("action", "")).strip()[:200]
        subject = str(data.get("subject", "")).strip()[:200]
        if not action:
            raise ValueError("action is required")
        note = str(data.get("note", ""))[:500]
        with store.db:
            cur = store.db.execute(
                "INSERT INTO agent_actions(tenant,agent,action,subject,state,requested_by,note,created) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (user["tenant"], agent, action, subject, "pending", user["id"], note, time.time()))
            aid = cur.lastrowid
        return 201, {"id": aid, "state": "pending"}

    if path == "/agents/decide":
        if user["role"] not in ("judge", "admin"):
            raise PermissionError("judge or admin role required")
        aid = _int(data.get("id"), "id")
        decision = data.get("decision")
        if decision not in ("approved", "rejected"):
            raise ValueError("decision must be approved or rejected")
        row = store.db.execute("SELECT * FROM agent_actions WHERE id=? AND tenant=?",
                               (aid, user["tenant"])).fetchone()
        if not row:
            raise ValueError("unknown agent action")
        if row["state"] != "pending":
            raise ValueError("action is already decided")
        payload = {"type": "agent_decision", "tenant": row["tenant"], "action_id": aid,
                   "agent": row["agent"], "action": row["action"], "decision": decision,
                   "decided_by": user["id"], "created": int(time.time())}
        digest, sig = app.sign(payload)
        receipt = {"payload": payload, "sha256": digest, "signature": sig, "signing": "Ed25519"}
        with store.db:
            store.db.execute("UPDATE agent_actions SET state=?, decided_by=?, decided=?, receipt=? WHERE id=?",
                             (decision, user["id"], time.time(), json.dumps(receipt), aid))
        return 200, {"id": aid, "state": decision, "receipt": receipt}

    if path == "/academy/complete":
        lid = _int(data.get("lesson_id"), "lesson_id")
        if not store.db.execute("SELECT 1 FROM academy_lessons WHERE id=?", (lid,)).fetchone():
            raise ValueError("unknown lesson")
        with store.db:
            store.db.execute("INSERT OR IGNORE INTO academy_progress VALUES(?,?,?)", (user["id"], lid, time.time()))
        n = store.db.execute("SELECT COUNT(*) FROM academy_progress WHERE user_id=?", (user["id"],)).fetchone()[0]
        return 200, {"lesson_id": lid, "completed": n}

    if path == "/labs/start":
        lab_id = _int(data.get("lab_id"), "lab_id")
        cid = str(data.get("challenge_id", "")).strip()
        lab = store.db.execute("SELECT * FROM labs WHERE id=?", (lab_id,)).fetchone()
        if not lab:
            raise ValueError("unknown lab")
        ch = store.db.execute("SELECT * FROM challenges WHERE id=?", (cid,)).fetchone()
        if not ch or ch["status"] != "live" or ch["deadline"] < time.time():
            raise ValueError("a live authorized challenge is required to start a lab")
        if not store.authorized(ch):
            raise PermissionError("challenge has no valid authorization")
        if not store.db.execute("SELECT 1 FROM joins WHERE user_id=? AND challenge_id=?",
                                (user["id"], cid)).fetchone():
            raise PermissionError("join the challenge before starting its lab")
        with store.db:
            cur = store.db.execute(
                "INSERT INTO lab_sessions(lab_id,user_id,challenge_id,state,created) VALUES(?,?,?,?,?)",
                (lab_id, user["id"], cid, "authorized", time.time()))
            sid = cur.lastrowid
        return 201, {"id": sid, "state": "authorized", "execution": "disabled",
                     "note": "no isolated runtime in this build; the session is a record only"}

    if path == "/labs/end":
        sid = _int(data.get("session_id"), "session_id")
        row = store.db.execute("SELECT * FROM lab_sessions WHERE id=? AND user_id=?", (sid, user["id"])).fetchone()
        if not row:
            raise PermissionError("not your lab session")
        if row["state"] == "closed":
            raise ValueError("session already closed")
        with store.db:
            store.db.execute("UPDATE lab_sessions SET state='closed', ended=? WHERE id=?", (time.time(), sid))
        return 200, {"id": sid, "state": "closed"}

    if path == "/campus/institution":
        name = str(data.get("name", "")).strip()
        code = str(data.get("code", "")).strip().upper()
        if not 2 <= len(name) <= 80:
            raise ValueError("institution name must be 2-80 characters")
        if not re.fullmatch(r"[A-Z0-9-]{3,12}", code):
            raise ValueError("code must be 3-12 characters (A-Z, 0-9, -)")
        try:
            with store.db:
                cur = store.db.execute("INSERT INTO institutions(name,code,owner_id,created) VALUES(?,?,?,?)",
                                       (name, code, user["id"], time.time()))
                iid = cur.lastrowid
                store.db.execute("INSERT OR IGNORE INTO institution_members VALUES(?,?,?)", (iid, user["id"], "educator"))
        except Exception as e:
            if "unique" in str(e).lower():
                raise ValueError("institution name or code already exists")
            raise
        return 201, {"id": iid, "name": name, "code": code}

    if path == "/campus/join":
        code = str(data.get("code", "")).strip().upper()
        inst = store.db.execute("SELECT * FROM institutions WHERE code=?", (code,)).fetchone()
        if not inst:
            raise ValueError("unknown institution code")
        with store.db:
            store.db.execute("INSERT OR IGNORE INTO institution_members VALUES(?,?,?)",
                             (inst["id"], user["id"], "student"))
        return 200, {"institution_id": inst["id"], "name": inst["name"]}

    if path == "/talent/profile":
        headline = str(data.get("headline", ""))[:160]
        skills = str(data.get("skills", ""))[:400]
        consent = 1 if data.get("consent") in (True, 1, "1", "true") else 0
        with store.db:
            store.db.execute(
                "INSERT INTO talent_profiles(user_id,headline,skills,consent,updated) VALUES(?,?,?,?,?) "
                "ON CONFLICT(user_id) DO UPDATE SET headline=excluded.headline, skills=excluded.skills, "
                "consent=excluded.consent, updated=excluded.updated",
                (user["id"], headline, skills, consent, time.time()))
        return 200, {"headline": headline, "skills": skills, "consent": bool(consent)}

    if path == "/sponsorhub/profile":
        if user["role"] not in ("sponsor", "admin"):
            raise PermissionError("sponsor role required")
        org = str(data.get("org_name", "")).strip()
        contact = str(data.get("contact", "")).strip()[:200]
        if not 2 <= len(org) <= 120:
            raise ValueError("organisation name must be 2-120 characters")
        with store.db:
            store.db.execute(
                "INSERT INTO sponsor_profiles(tenant,org_name,contact,verified,updated) VALUES(?,?,?,0,?) "
                "ON CONFLICT(tenant) DO UPDATE SET org_name=excluded.org_name, contact=excluded.contact, "
                "updated=excluded.updated",
                (user["tenant"], org, contact, time.time()))
        return 200, {"org_name": org, "contact": contact, "verified": False}

    if path == "/sponsorhub/verify":
        if user["role"] != "admin":
            raise PermissionError("admin role required")
        tenant = str(data.get("tenant", "")).strip()
        if not store.db.execute("SELECT 1 FROM sponsor_profiles WHERE tenant=?", (tenant,)).fetchone():
            raise ValueError("unknown sponsor organisation")
        with store.db:
            store.db.execute("UPDATE sponsor_profiles SET verified=1, verified_by=?, verified_at=? WHERE tenant=?",
                             (user["id"], time.time(), tenant))
        return 200, {"tenant": tenant, "verified": True}

    if path == "/contracts":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        title = str(data.get("title", "")).strip()[:200]
        body = str(data.get("body", "")).strip()[:20000]
        if not title or not body:
            raise ValueError("title and body are required")
        v = store.db.execute("SELECT COALESCE(MAX(version),0) FROM contracts WHERE tenant=?",
                             (user["tenant"],)).fetchone()[0] + 1
        with store.db:
            cur = store.db.execute(
                "INSERT INTO contracts(tenant,version,title,body,created,created_by) VALUES(?,?,?,?,?,?)",
                (user["tenant"], v, title, body, time.time(), user["id"]))
            cid = cur.lastrowid
        return 201, {"id": cid, "version": v}

    if path == "/contracts/accept":
        cid = _int(data.get("contract_id"), "contract_id")
        c = store.db.execute("SELECT * FROM contracts WHERE id=?", (cid,)).fetchone()
        if not c:
            raise ValueError("unknown contract")
        digest = hashlib.sha256(c["body"].encode()).hexdigest()
        with store.db:
            store.db.execute("INSERT OR IGNORE INTO contract_acceptances VALUES(?,?,?,?)",
                             (cid, user["id"], time.time(), digest))
        return 200, {"contract_id": cid, "accepted": True, "digest": digest}

    if path == "/funding/allocate":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        cid = str(data.get("challenge_id", "")).strip()
        amount = _int(data.get("amount_inr"), "amount_inr")
        if amount <= 0:
            raise ValueError("amount must be positive")
        ch = store.db.execute("SELECT * FROM challenges WHERE id=? AND tenant=?", (cid, user["tenant"])).fetchone()
        if not ch:
            raise ValueError("unknown challenge in your tenant")
        note = str(data.get("note", ""))[:200]
        with store.db:
            cur = store.db.execute(
                "INSERT INTO funding_allocations(tenant,challenge_id,amount_inr,note,created,created_by) "
                "VALUES(?,?,?,?,?,?)", (user["tenant"], cid, amount, note, time.time(), user["id"]))
            aid = cur.lastrowid
        return 201, {"id": aid, "challenge_id": cid, "amount_inr": amount}

    if path == "/devsecops/link":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        cid = str(data.get("challenge_id", "")).strip()
        repo = str(data.get("repo", "")).strip()
        branch = str(data.get("branch", "main")).strip() or "main"
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
            raise ValueError("repo must look like owner/name")
        if not store.db.execute("SELECT 1 FROM challenges WHERE id=? AND tenant=?", (cid, user["tenant"])).fetchone():
            raise ValueError("unknown challenge in your tenant")
        with store.db:
            cur = store.db.execute(
                "INSERT INTO repo_links(tenant,challenge_id,repo,branch,created,created_by) VALUES(?,?,?,?,?,?)",
                (user["tenant"], cid, repo, branch, time.time(), user["id"]))
            rid = cur.lastrowid
        return 201, {"id": rid, "repo": repo, "branch": branch, "contacted": False}

    return None
