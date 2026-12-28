#!/usr/bin/env python3
# Bugython Ultimate 2.0 - RC1-RC4 standalone core (stdlib only)
# Real: auth, RBAC, tenant scope, ScopeGuard, CVSS 3.1, signed hash-chained
# receipts, duplicate adjudication, transactional reward ledger, audit log.
# Not included: hosted labs, real AI inference, real-money payouts (RC5-RC8).
import keys, hashlib, hmac, json, math, os, re, secrets, sqlite3, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from keys import jcs as canonical
from urllib.parse import urlparse
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

def env(name, default=None):
    """BUGYTHON_* first, then the legacy BUGBOUNTYTHON_* name (backward compatible)."""
    return (os.environ.get("BUGYTHON_" + name) or os.environ.get("BUGBOUNTYTHON_" + name)
            or default)

SECRET = env("SECRET", "dev-only-change-me").encode()
_OLD_DB = os.path.join(os.path.dirname(__file__), "bugbountython.db")
_NEW_DB = os.path.join(os.path.dirname(__file__), "bugython.db")
# keep using an existing legacy database file instead of starting an empty one
DB_PATH = env("DB", _OLD_DB if (not os.path.exists(_NEW_DB) and os.path.exists(_OLD_DB)) else _NEW_DB)

def cvss31(av, ac, pr, ui, s, c, i, a):
    AV={"N":0.85,"A":0.62,"L":0.55,"P":0.2}[av]; AC={"L":0.77,"H":0.44}[ac]
    PR=({"N":0.85,"L":0.62,"H":0.27} if s=="U" else {"N":0.85,"L":0.68,"H":0.50})[pr]
    UI={"N":0.85,"R":0.62}[ui]
    C={"N":0,"L":0.22,"H":0.56}[c]; I={"N":0,"L":0.22,"H":0.56}[i]; A={"N":0,"L":0.22,"H":0.56}[a]
    iss=1-((1-C)*(1-I)*(1-A))
    impact=6.42*iss if s=="U" else 7.52*(iss-0.029)-3.25*((iss-0.02)**15)
    if impact<=0: return 0.0
    exploit=8.22*AV*AC*PR*UI
    raw=min(impact+exploit,10) if s=="U" else min(1.08*(impact+exploit),10)
    n=int(round(raw*100000))
    return n/100000 if n%10000==0 else (math.floor(n/10000)+1)/10

def vector(av,ac,pr,ui,s,c,i,a):
    return f"CVSS:3.1/AV:{av}/AC:{ac}/PR:{pr}/UI:{ui}/S:{s}/C:{c}/I:{i}/A:{a}"

KEY_PATH=env("KEY", DB_PATH+".key")
def public_hex(): return keys.active(KEY_PATH)[1].public_key().public_bytes_raw().hex()
def rotate_key(): return keys.rotate(KEY_PATH)
def revoke_key(kid): keys.revoke(KEY_PATH,kid)
def sign(payload):
    with keys.locked(KEY_PATH):
        kid,key=keys.active(KEY_PATH); payload["kid"]=kid; payload["v"]=2
        raw=canonical(payload).encode()
        return hashlib.sha256(raw).hexdigest(), key.sign(raw).hex()
def verify_receipt(receipt, pubkey=None):
    try:
        # Historical envelopes may omit the label, but an explicit unknown scheme is invalid.
        if "signing" in receipt and receipt["signing"] != "Ed25519": return False
        trusted=pubkey.split(",") if pubkey else [k["pub"] for k in keys.load(KEY_PATH)["keys"].values() if not k["revoked"]]
        p=receipt["payload"]
        legacy=json.dumps(p,sort_keys=True,separators=(",",":"),ensure_ascii=False)   # RC4.3 form
        if "v" in p and (p["v"]!=2 or "kid" not in p): return False
        if "kid" in p: trusted=[x for x in trusted if x[:16]==p["kid"]]
        for raw in [canonical(p).encode()]+([] if "v" in p else [legacy.encode()]):
            if hashlib.sha256(raw).hexdigest()!=receipt["sha256"]: continue
            for pub in trusted:
                try: Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub)).verify(bytes.fromhex(receipt["signature"]),raw); return True
                except Exception: pass
    except Exception: pass
    return False
def verify_chain(chain, pubkey=None, head=None):
    if not chain: return False
    first=chain[0]["payload"]
    if first.get("chain")=="tenant" and first.get("prev_hash")!="GENESIS": return False
    for i,r in enumerate(chain):
        if not verify_receipt(r,pubkey): return False
        if i and (r["payload"]["tenant"]!=chain[0]["payload"]["tenant"] or (r["payload"].get("chain")=="tenant" and r["payload"]["prev_hash"]!=chain[i-1]["sha256"])): return False
    return head is None or chain[-1]["sha256"]==head
LEGACY_EVENT_TYPES = frozenset(("authorization","enrollment","submission","decision","remediation","regression","credential_issued","agentgit_merge"))
def _event_digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()

def v1_metadata(kind, actor_id, subject, scope_token_hash, evidence_refs, decision):
    """Signed additive human-action metadata; no agent authority is created."""
    return {"event_schema":"bugython.event.v1","receipt_id":secrets.token_hex(16),
            "actor_id":actor_id,"actor_type":"human","delegation_chain":[],
            "subject_sha256":_event_digest(subject),"scope_token_hash":scope_token_hash,
            "evidence_refs":evidence_refs,"policy_decision":decision,
            "timestamp":int(time.time()),"hash_alg":"sha256"}

def valid_event_type(payload):
    """Versioned extension: legacy signed bytes retain their exact semantics."""
    schema = payload.get("event_schema")
    kind = payload.get("type")
    if schema is None:
        return kind in LEGACY_EVENT_TYPES
    digest = lambda x: isinstance(x,str) and re.fullmatch(r"[0-9a-f]{64}",x) is not None
    if (schema != "bugython.event.v1" or type(payload.get("actor_id")) is not int
        or payload["actor_id"] <= 0 or not digest(payload.get("subject_sha256"))):
        return False
    # RC35 program_created receipts remain valid without the expanded metadata.
    if kind == "program_created" and "receipt_id" not in payload:
        return isinstance(payload.get("challenge"),str) and bool(payload["challenge"])
    if (not isinstance(payload.get("receipt_id"),str) or re.fullmatch(r"[0-9a-f]{32}",payload["receipt_id"]) is None
        or payload.get("actor_type") != "human" or payload.get("delegation_chain") != []
        or type(payload.get("timestamp")) is not int or payload["timestamp"] <= 0
        or payload.get("hash_alg") != "sha256" or not isinstance(payload.get("evidence_refs"),list)):
        return False
    if kind == "program_created":
        return (isinstance(payload.get("challenge"),str) and bool(payload["challenge"])
                and payload.get("scope_token_hash") is None and payload["evidence_refs"] == []
                and payload.get("policy_decision") == "pending_scope_review")
    if kind == "submission":
        fields=("challenge","hunter_id","title","endpoint","target","cvss","vector","authorization_sha256")
        if any(k not in payload for k in fields): return False
        subject={k:payload[k] for k in fields}
        return (payload["actor_id"] == payload["hunter_id"] and digest(payload["authorization_sha256"])
                and payload.get("scope_token_hash") == payload["authorization_sha256"]
                and payload["evidence_refs"] == [payload["authorization_sha256"]]
                and payload.get("policy_decision") == "authorized_report_intake"
                and payload["subject_sha256"] == _event_digest(subject))
    if kind == "decision":
        fields=("submission_id","submission_sha256","decision","amount_inr","judge_id")
        if any(k not in payload for k in fields): return False
        subject={k:payload[k] for k in fields}
        return (payload["actor_id"] == payload["judge_id"] and digest(payload["submission_sha256"])
                and (payload.get("scope_token_hash") is None or digest(payload["scope_token_hash"]))
                and payload["evidence_refs"] == [payload["submission_sha256"]]
                and payload.get("policy_decision") == "human_"+payload["decision"]
                and payload["decision"] in ("validated","duplicate","rejected","informative")
                and payload["subject_sha256"] == _event_digest(subject))
    return False

def verify_events(events, pubkey, count, head):
    """Retain the legacy public verifier contract; use the same streaming validator."""
    try: return verify_events_iter(iter(events), pubkey, count, head)
    except TypeError: return False
def verify_events_iter(events, pubkey, count, head, expected_tenant=None):
    """verify_events over any iterator (e.g. Store.iter_events): the chain is never materialised."""
    try:
        if type(count) is not int or count < 1: return False
        prev="GENESIS"; seen={"authorization":set(),"submission":set()}
        n=0; tenant=expected_tenant; last=None; receipt_ids=set(); submissions={}
        for r in events:
            n+=1; p=r["payload"]
            if n > count or type(p.get("seq")) is not int or not isinstance(p.get("tenant"), str) or not p["tenant"]: return False
            if tenant is None: tenant=p["tenant"]
            if not verify_receipt(r,pubkey) or p.get("v")!=2 or p["seq"]!=n or p["prev_event"]!=prev or p["tenant"]!=tenant: return False
            if not valid_event_type(p): return False
            if p.get("event_schema") == "bugython.event.v1" and "receipt_id" in p:
                if p["receipt_id"] in receipt_ids: return False
                receipt_ids.add(p["receipt_id"])
                if p["type"] == "decision" and not p.get("before_event_log"):
                    if p["scope_token_hash"] != submissions.get(p["submission_sha256"]): return False
            if p["type"] == "submission": submissions[r["sha256"]] = p.get("authorization_sha256")
            if p["type"]=="submission" and p["authorization_sha256"] not in seen["authorization"]: return False
            if p["type"]=="decision" and not p.get("before_event_log") and p["submission_sha256"] not in seen["submission"]: return False
            for field,kind in (("decision_sha256","decision"),("remediation_sha256","remediation")):
                if field in p and p[field] not in seen.get(kind,()): return False
            seen.setdefault(p["type"],set()).add(r["sha256"]); prev=r["sha256"]; last=r["sha256"]
        return n==count and last==head
    except Exception: return False
def verify_bundle(b, pubkey=None, head=None):
    subs={r["sha256"]:r["payload"] for r in b["submissions"]}
    return verify_chain(b["submissions"],pubkey,head) and all(
        verify_receipt(d,pubkey) and d["payload"]["submission_sha256"] in subs for d in b["decisions"])

MIGRATION="""BEGIN IMMEDIATE;
ALTER TABLE ledger RENAME TO l0;
CREATE TABLE ledger(id INTEGER PRIMARY KEY, submission_id INTEGER UNIQUE NOT NULL REFERENCES submissions(id), hunter_id INTEGER, points INTEGER, amount_inr INTEGER CHECK(amount_inr>=0), created REAL);
INSERT INTO ledger SELECT * FROM l0; DROP TABLE l0;
ALTER TABLE decisions RENAME TO d0;
CREATE TABLE decisions(submission_id INTEGER PRIMARY KEY REFERENCES submissions(id), receipt TEXT NOT NULL);
INSERT INTO decisions SELECT * FROM d0; DROP TABLE d0;
CREATE TABLE authorizations(challenge_id TEXT PRIMARY KEY REFERENCES challenges(id), receipt TEXT NOT NULL);
PRAGMA user_version=1;
COMMIT;"""

def tokens(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))

class Store:
    def __init__(self, path=DB_PATH):
        if os.path.exists(str(path) + ".restoring"):
            raise ValueError("interrupted restore: run the restore again")
        if isinstance(path,str) and path.startswith(("postgresql://","postgres://")):
            import pgdb
            self.is_pg=True
            self.db=pgdb.connect(path)
            pgdb.init_schema(self.db)
            return
        self.is_pg=False
        self.db=sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory=sqlite3.Row
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE, pw TEXT, role TEXT, tenant TEXT);
        CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, user_id INTEGER, expires REAL);
        CREATE TABLE IF NOT EXISTS session_meta(token_hash TEXT PRIMARY KEY, created REAL, last_used REAL);
        CREATE TABLE IF NOT EXISTS mfa(user_id INTEGER PRIMARY KEY, secret TEXT, active INTEGER DEFAULT 0, last_step INTEGER DEFAULT 0, created REAL);
        CREATE TABLE IF NOT EXISTS mfa_recovery(user_id INTEGER, code_hash TEXT, used INTEGER DEFAULT 0, PRIMARY KEY(user_id, code_hash));
        CREATE TABLE IF NOT EXISTS mfa_pending(token_hash TEXT PRIMARY KEY, user_id INTEGER, expires REAL);
        CREATE TABLE IF NOT EXISTS email_verified(user_id INTEGER PRIMARY KEY, verified_at REAL);
        CREATE TABLE IF NOT EXISTS email_tokens(user_id INTEGER, token_hash TEXT PRIMARY KEY, expires REAL, used INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY, to_addr TEXT, subject TEXT, body TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS password_reset(user_id INTEGER, token_hash TEXT PRIMARY KEY, expires REAL, used INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS oidc_state(state TEXT PRIMARY KEY, nonce TEXT, created REAL, expires REAL);
        CREATE TABLE IF NOT EXISTS challenges(id TEXT PRIMARY KEY, tenant TEXT, sponsor TEXT, title TEXT, track TEXT, scope TEXT, pool_inr INTEGER, deadline REAL, status TEXT);
        CREATE TABLE IF NOT EXISTS joins(user_id INTEGER, challenge_id TEXT, UNIQUE(user_id,challenge_id));
        CREATE TABLE IF NOT EXISTS submissions(id INTEGER PRIMARY KEY, challenge_id TEXT, tenant TEXT, hunter_id INTEGER, title TEXT, vtype TEXT, endpoint TEXT, target TEXT, score REAL, vector TEXT, status TEXT, receipt TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS ledger(id INTEGER PRIMARY KEY, submission_id INTEGER UNIQUE, hunter_id INTEGER, points INTEGER, amount_inr INTEGER, created REAL);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, actor TEXT, action TEXT, detail TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS decisions(submission_id INTEGER PRIMARY KEY, receipt TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS rate(k TEXT, t REAL);
        """)
        self.db.execute("PRAGMA foreign_keys=ON")
        if self.db.execute("PRAGMA user_version").fetchone()[0]<1:
            try: self.db.executescript(MIGRATION)
            except Exception: self.db.rollback(); raise
        if self.db.execute("PRAGMA user_version").fetchone()[0]<2:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                self.db.execute("CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT NOT NULL)")
                self.db.execute("INSERT OR IGNORE INTO meta VALUES('alias_salt',?)",(secrets.token_hex(32),))
                self.db.execute("UPDATE challenges SET status='pending' WHERE status='live' AND id NOT IN (SELECT challenge_id FROM authorizations)")
                self.db.execute("PRAGMA user_version=2")
        if self.db.execute("PRAGMA user_version").fetchone()[0]<3:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                self.db.execute("CREATE TABLE IF NOT EXISTS events(tenant TEXT, seq INTEGER, sha TEXT UNIQUE, receipt TEXT NOT NULL, PRIMARY KEY(tenant,seq))")
                self.db.execute("UPDATE challenges SET status='pending' WHERE status='live'")
                self.db.execute("PRAGMA user_version=3")
        self.db.commit()
    def __del__(self):
        if hasattr(self,"db"): self.db.close()
    def fu(self):
        """Row-lock suffix for read-modify-write transactions (PostgreSQL only)."""
        return " FOR UPDATE" if self.is_pg else ""
    def authorized(self, ch):
        row=self.db.execute("SELECT receipt FROM authorizations WHERE challenge_id=?",(ch["id"],)).fetchone()
        r=json.loads(row[0]) if row else None
        want={"type":"authorization","challenge":ch["id"],"tenant":ch["tenant"],"scope":ch["scope"],"deadline":int(ch["deadline"])}
        return r if r and self.logged(r["sha256"]) and verify_receipt(r) and all(r["payload"].get(k)==v for k,v in want.items()) else None
    def alias(self, user_id):
        salt=self.db.execute("SELECT v FROM meta WHERE k='alias_salt'").fetchone()[0]
        return "hunter-"+hmac.new(bytes.fromhex(salt),str(user_id).encode(),hashlib.sha256).hexdigest()[:10]
    def export(self, email):
        q=lambda sql:[json.loads(r[0]) for r in self.db.execute(sql,(email.lower(),))]
        return {"events":q("SELECT receipt FROM events WHERE tenant=? ORDER BY seq"),
                "submissions":q("SELECT receipt FROM submissions WHERE tenant=? ORDER BY id"),
                "decisions":q("SELECT d.receipt FROM decisions d JOIN submissions s ON s.id=d.submission_id WHERE s.tenant=? ORDER BY s.id")}
    def emit(self, tenant, body):
        """Sign a receipt and append it to the tenant's event log; caller holds the transaction."""
        # The newest event row is not a stable lock target (including an empty
        # chain). Acquire one transaction-scoped lock per tenant before reading
        # the head. SQLite callers already hold the write transaction.
        if self.is_pg:
            lock_id = int.from_bytes(hashlib.sha256(b"bugython:event-chain:v1\0"+tenant.encode("utf-8")).digest()[:8], "big", signed=True)
            self.db.execute("SELECT pg_advisory_xact_lock(?)", (lock_id,))
        last=self.db.execute("SELECT seq,sha FROM events WHERE tenant=? ORDER BY seq DESC LIMIT 1"+self.fu(),(tenant,)).fetchone()
        body.update(tenant=tenant,seq=last["seq"]+1 if last else 1,prev_event=last["sha"] if last else "GENESIS")
        digest,sig=sign(body)
        receipt={"payload":body,"sha256":digest,"signature":sig,"signing":"Ed25519"}
        self.db.execute("INSERT INTO events VALUES(?,?,?,?)",(tenant,body["seq"],digest,canonical(receipt)))
        return receipt
    def iter_events(self, tenant):
        """Yield the tenant's events one at a time (bounded memory)."""
        for row in self.db.execute("SELECT receipt FROM events WHERE tenant=? ORDER BY seq",(tenant,)):
            yield json.loads(row[0])
    def event_head(self, tenant):
        """(count, head sha) of the tenant's chain, without loading the events."""
        row=self.db.execute("SELECT COUNT(*), (SELECT sha FROM events WHERE tenant=? ORDER BY seq DESC LIMIT 1) FROM events WHERE tenant=?",(tenant,tenant)).fetchone()
        return row[0], (row[1] or "-")
    def last_events(self, tenant, limit):
        """The last `limit` events only."""
        rows=self.db.execute("SELECT receipt FROM events WHERE tenant=? ORDER BY seq DESC LIMIT ?",(tenant,int(limit))).fetchall()
        return [json.loads(r[0]) for r in reversed(rows)]
    def logged(self, sha):
        return bool(self.db.execute("SELECT 1 FROM events WHERE sha=?",(sha,)).fetchone())
    def find(self, kind, submission_id):
        if self.is_pg:
            row=self.db.execute("SELECT receipt FROM events WHERE (receipt::jsonb)->'payload'->>'type'=? AND ((receipt::jsonb)->'payload'->>'submission_id')=? ORDER BY seq DESC LIMIT 1",(kind,str(submission_id))).fetchone()
        else:
            row=self.db.execute("SELECT receipt FROM events WHERE json_extract(receipt,'$.payload.type')=? AND json_extract(receipt,'$.payload.submission_id')=? ORDER BY rowid DESC LIMIT 1",(kind,submission_id)).fetchone()
        return json.loads(row[0]) if row else None
    def stage(self, user, action, submission_id, commit=None, passed=None):
        """Post-validation steps: sponsor records a fix, judge attests the retest, researcher gets a credential."""
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            sub=self.db.execute("SELECT * FROM submissions WHERE id=?"+self.fu(),(submission_id,)).fetchone()
            if type(submission_id) is not int or not sub: raise ValueError("unknown submission")
            role,owner={"fix":("sponsor",user["tenant"]==sub["tenant"]),"retest":("judge",user["tenant"]==sub["tenant"]),
                        "credential":("hunter",user["id"]==sub["hunter_id"])}[action]
            if user["role"]!=role or not owner: raise PermissionError("not permitted for this report")
            decision=self.find("decision",submission_id)
            if sub["status"]!="validated" or not decision: raise ValueError("report has no logged validation")
            fix=self.find("remediation",submission_id); test=self.find("regression",submission_id)
            tested=fix and test and test["payload"]["remediation_sha256"]==fix["sha256"]
            body={"submission_id":submission_id}
            if action=="fix":
                if not isinstance(commit,str) or not re.fullmatch(r"[0-9a-f]{7,64}",commit): raise ValueError("commit must be a hex hash")
                if fix and not (tested and not test["payload"]["passed"]): raise ValueError("a fix is already awaiting retest or has passed")
                body.update(type="remediation",commit=commit,decision_sha256=decision["sha256"])
            elif action=="retest":
                if type(passed) is not bool: raise ValueError("passed must be true or false")
                if not fix or tested: raise ValueError("no fix is awaiting retest")
                body.update(type="regression",passed=passed,commit=fix["payload"]["commit"],remediation_sha256=fix["sha256"],evidence="judge attestation")
            else:
                old=self.find("credential_issued",submission_id)
                if old: return old["payload"]["credential"]
                claim={"type":"credential","holder":self.alias(user["id"]),"vtype":sub["vtype"],"cvss":sub["score"],"decision_sha256":decision["sha256"],"issued":int(time.time())}
                digest,sig=sign(claim)
                cred={"payload":claim,"sha256":digest,"signature":sig,"signing":"Ed25519"}
                body.update(type="credential_issued",decision_sha256=decision["sha256"],credential=cred)
            receipt=self.emit(sub["tenant"],body)
            self.db.execute("INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)",(str(user["id"]),action,str(submission_id),time.time()))
            return body["credential"] if action=="credential" else receipt
    def approve(self, cid):
        ch=self.db.execute("SELECT * FROM challenges WHERE id=? AND status IN ('pending','live')"+self.fu(),(cid,)).fetchone()
        if not ch or self.authorized(ch): raise ValueError("no challenge with that id awaiting approval")
        body={"type":"authorization","challenge":cid,"tenant":ch["tenant"],"scope":ch["scope"],"deadline":int(ch["deadline"])}
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("INSERT OR REPLACE INTO authorizations VALUES(?,?)",(cid,canonical(self.emit(ch["tenant"],body))))
            self.db.execute("UPDATE challenges SET status='live' WHERE id=?",(cid,))
    def audit(self, actor, action, detail=""):
        self.db.execute("INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)",(str(actor),action,detail,time.time())); self.db.commit()
    def create_user(self, email, password, role="hunter", tenant=None, verified=True):
        if role not in ("hunter","judge","sponsor","admin"): raise ValueError("bad role")
        if role=="judge" and not self.db.execute("SELECT 1 FROM users WHERE email=? AND role='sponsor'",((tenant or "").lower(),)).fetchone(): raise ValueError("judge needs an existing sponsor")
        salt=secrets.token_hex(16)
        pw=salt+"$"+hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200000).hex()
        cur=self.db.execute("INSERT INTO users(email,pw,role,tenant) VALUES(?,?,?,?)",(email.lower(),pw,role,tenant or email.lower()))
        if verified:                              # operator-provisioned accounts are verified; self-registered are not
            try:
                self.db.execute("INSERT OR REPLACE INTO email_verified VALUES(?,?)",(cur.lastrowid,time.time()))
            except Exception: pass
        self.db.commit(); return cur.lastrowid
    def set_password(self, uid, password, commit=True):
        salt=secrets.token_hex(16)
        pw=salt+"$"+hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200000).hex()
        self.db.execute("UPDATE users SET pw=? WHERE id=?",(pw,uid))
        if commit: self.db.commit()
    def _disabled(self, uid):
        try:
            row=self.db.execute("SELECT disabled FROM user_flags WHERE user_id=?",(uid,)).fetchone()
            return bool(row and row[0])
        except Exception: return False
    def login(self, email, password):
        u=self.db.execute("SELECT * FROM users WHERE email=?",(email.lower(),)).fetchone()
        if not u: self.audit(email,"login_failed"); return None
        if self._disabled(u["id"]): self.audit(email,"login_disabled"); return None
        salt, expected=u["pw"].split("$")
        got=hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200000).hex()
        if not hmac.compare_digest(got, expected): self.audit(email,"login_failed"); return None
        try: mfa=self.db.execute("SELECT active FROM mfa WHERE user_id=?",(u["id"],)).fetchone()
        except Exception: mfa=None
        if mfa and mfa[0]:                       # second step required: short-lived mfa_token, no session yet
            import authx
            return {"mfa_required":True,"mfa_token":authx._pending(self,u["id"])}
        token=secrets.token_urlsafe(32); h=hashlib.sha256(token.encode()).hexdigest(); now=time.time()
        self.db.execute("INSERT INTO sessions VALUES(?,?,?)",(h,u["id"],now+86400))
        self.db.execute("INSERT OR REPLACE INTO session_meta VALUES(?,?,?)",(h,now,now))
        rows=self.db.execute("SELECT token_hash FROM sessions WHERE user_id=? ORDER BY expires",(u["id"],)).fetchall()
        for r in rows[:-10]:                     # session cap: drop the oldest
            self.db.execute("DELETE FROM sessions WHERE token_hash=?",(r[0],))
            self.db.execute("DELETE FROM session_meta WHERE token_hash=?",(r[0],))
        self.db.commit(); self.audit(u["id"],"login"); return token
    def user_for_token(self, token):
        if not token: return None
        h=hashlib.sha256(token.encode()).hexdigest()
        row=self.db.execute("SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires>?",(h,time.time())).fetchone()
        if not row: return None
        if self._disabled(row["id"]): return None
        meta=self.db.execute("SELECT last_used FROM session_meta WHERE token_hash=?",(h,)).fetchone()
        if meta:
            if time.time()-meta["last_used"]>1800:          # idle timeout
                self.db.execute("DELETE FROM sessions WHERE token_hash=?",(h,)); self.db.commit(); return None
            self.db.execute("UPDATE session_meta SET last_used=? WHERE token_hash=?",(time.time(),h)); self.db.commit()
        return dict(row, _session_token_hash=h)
    def create_challenge(self, user, cid, title, track, scope, pool_inr, hours=48):
        if user["role"] not in ("sponsor","admin"): raise PermissionError("sponsor role required")
        if type(pool_inr) is not int or not 0<=pool_inr<=10**12: raise ValueError("pool must be a non-negative whole number")
        with self.db:
            self.db.execute("INSERT INTO challenges VALUES(?,?,?,?,?,?,?,?,?)",(cid,user["tenant"],user["email"],title,track,scope,pool_inr,time.time()+hours*3600,"pending"))
            self.db.execute("INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)",(str(user["id"]),"challenge_created",cid,time.time()))
            if env("RECEIPT_EVENTS_V1", "0") == "1":
                subject={"challenge":cid,"title":title,"track":track,"scope":scope,"pool_inr":pool_inr,"hours":hours}
                self.emit(user["tenant"], {"type":"program_created","challenge":cid,
                    **v1_metadata("program_created",user["id"],subject,None,[],"pending_scope_review")})
        return cid
    def join(self, user, cid):
        ch=self.db.execute("SELECT * FROM challenges WHERE id=? AND status='live' AND deadline>?",(cid,time.time())).fetchone()
        if not ch: raise ValueError("challenge not live")
        if not self.authorized(ch): raise PermissionError("challenge has no valid authorization")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.db.execute("INSERT OR IGNORE INTO joins VALUES(?,?)",(user["id"],cid)).rowcount:
                self.emit(ch["tenant"],{"type":"enrollment","challenge":cid,"hunter_id":user["id"]})
        return {"joined":cid,"scope":ch["scope"],"deadline":ch["deadline"]}
    def duplicate_candidates(self, cid, title, vtype, endpoint):
        out=[]; mine=tokens(title+" "+endpoint)
        for r in self.db.execute("SELECT * FROM submissions WHERE challenge_id=? AND status!='rejected'",(cid,)):
            theirs=tokens(r["title"]+" "+r["endpoint"])
            sim=len(mine&theirs)/max(1,len(mine|theirs))
            if r["vtype"]==vtype and (sim>=0.45 or r["endpoint"]==endpoint):
                out.append({"submission_id":r["id"],"similarity":round(sim,3),"title":r["title"]})
        return out
    def submit(self, user, cid, title, vtype, endpoint, target, metrics):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            return self._submit(user,cid,title,vtype,endpoint,target,metrics)
    def _submit(self, user, cid, title, vtype, endpoint, target, metrics):
        if not all(isinstance(x,str) and 0<len(x)<=500 for x in (title,vtype,endpoint,target)): raise ValueError("fields must be 1-500 characters")
        ch=self.db.execute("SELECT * FROM challenges WHERE id=?",(cid,)).fetchone()
        if not ch: raise ValueError("unknown challenge")
        if ch["status"]!="live": raise ValueError("challenge is not live")
        auth=self.authorized(ch)
        if not auth: raise PermissionError("challenge has no valid authorization")
        if time.time()>ch["deadline"]: raise ValueError("sprint deadline passed (server time)")
        joined=self.db.execute("SELECT 1 FROM joins WHERE user_id=? AND challenge_id=?",(user["id"],cid)).fetchone()
        if not joined: raise PermissionError("join challenge before submitting (A17)")
        scope=ch["scope"].lower(); tgt=(target or "").lower()
        if not (re.fullmatch(r"([a-z0-9-]+\.)*"+re.escape(scope),tgt)):
            raise PermissionError("ScopeGuard: target outside authorized scope (A08)")
        score=cvss31(**metrics); vec=vector(**metrics)
        dupes=self.duplicate_candidates(cid,title,vtype,endpoint)
        prev=self.db.execute("SELECT receipt FROM submissions WHERE tenant=? ORDER BY id DESC LIMIT 1",(ch["tenant"],)).fetchone()
        prev_hash=json.loads(prev["receipt"])["sha256"] if prev else "GENESIS"
        payload={"chain":"tenant","authorization_sha256":auth["sha256"],"challenge":cid,"tenant":ch["tenant"],"hunter_id":user["id"],"title":title,"type":vtype,
                 "endpoint":endpoint,"target":tgt,"cvss":score,"vector":vec,
                 "server_timestamp":int(time.time()),"prev_hash":prev_hash,"policy_version":"1.0"}
        payload["type"]="submission"
        if env("RECEIPT_EVENTS_V1", "0") == "1":
            subject={k:payload[k] for k in ("challenge","hunter_id","title","endpoint","target","cvss","vector","authorization_sha256")}
            payload.update(v1_metadata("submission",user["id"],subject,auth["sha256"],[auth["sha256"]],"authorized_report_intake"))
        receipt=self.emit(ch["tenant"],payload)
        cur=self.db.execute("INSERT INTO submissions(challenge_id,tenant,hunter_id,title,vtype,endpoint,target,score,vector,status,receipt,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (cid,ch["tenant"],user["id"],title,vtype,endpoint,tgt,score,vec,"pending",canonical(receipt),time.time()))
        self.db.execute("INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)",(str(user["id"]),"submit",str(cur.lastrowid),time.time()))
        return {"id":cur.lastrowid,"score":score,"vector":vec,"receipt":receipt,"possible_duplicate":bool(dupes)}
    def triage(self, judge, submission_id, decision, amount_inr=0):
        if type(amount_inr) is not int or type(submission_id) is not int: raise ValueError("amount and id must be integers")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            return self._decide(judge,submission_id,decision,amount_inr)
    def _decide(self, judge, submission_id, decision, amount_inr):
        if judge["role"] not in ("judge","admin"): raise PermissionError("judge RBAC required (A02)")
        if decision not in ("validated","duplicate","rejected","informative"): raise ValueError("bad decision")
        sub=self.db.execute("SELECT * FROM submissions WHERE id=?"+self.fu(),(submission_id,)).fetchone()
        if not sub: raise ValueError("unknown submission")
        if sub["hunter_id"]==judge["id"]: raise PermissionError("cannot triage own report (A04)")
        if judge["role"]!="admin" and judge["tenant"]!=sub["tenant"]: raise PermissionError("report belongs to another tenant")
        pool=self.db.execute("SELECT pool_inr FROM challenges WHERE id=?"+self.fu(),(sub["challenge_id"],)).fetchone()[0]
        spent=self.db.execute("SELECT COALESCE(SUM(l.amount_inr),0) FROM ledger l JOIN submissions s ON s.id=l.submission_id WHERE s.challenge_id=?",(sub["challenge_id"],)).fetchone()[0]
        if not 0<=int(amount_inr)<=pool-spent: raise ValueError("reward exceeds remaining pool or is negative")
        if sub["status"]!="pending": raise ValueError("state machine: already decided")
        self.db.execute("UPDATE submissions SET status=? WHERE id=?",(decision,submission_id))
        points=int(round(sub["score"]*100)) if decision=="validated" else 0
        if decision=="validated":
            # UNIQUE(submission_id) makes reward issuance idempotent (A09/A14)
            self.db.execute("INSERT OR IGNORE INTO ledger(submission_id,hunter_id,points,amount_inr,created) VALUES(?,?,?,?,?)",
                            (submission_id,sub["hunter_id"],points,int(amount_inr),time.time()))
        body={"type":"decision","submission_id":submission_id,"submission_sha256":json.loads(sub["receipt"])["sha256"],
              "decision":decision,"amount_inr":amount_inr if decision=="validated" else 0,"judge_id":judge["id"],
              "server_timestamp":int(time.time())}
        if not self.logged(body["submission_sha256"]): body["before_event_log"]=True
        if env("RECEIPT_EVENTS_V1", "0") == "1":
            subject={k:body[k] for k in ("submission_id","submission_sha256","decision","amount_inr","judge_id")}
            scope_hash=json.loads(sub["receipt"])["payload"].get("authorization_sha256")
            body.update(v1_metadata("decision",judge["id"],subject,scope_hash,[body["submission_sha256"]],"human_"+decision))
        self.db.execute("INSERT INTO decisions VALUES(?,?)",(submission_id,canonical(self.emit(sub["tenant"],body))))
        self.db.execute("INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)",(str(judge["id"]),"triage:"+decision,str(submission_id),time.time()))
        return {"id":submission_id,"status":decision,"points":points}
    def leaderboard(self):
        rows=self.db.execute("SELECT u.email, COALESCE(SUM(l.points),0) points, COUNT(l.id) validated, COALESCE(SUM(l.amount_inr),0) earned FROM users u LEFT JOIN ledger l ON l.hunter_id=u.id GROUP BY u.id ORDER BY points DESC").fetchall()
        return [dict(r) for r in rows]

STORE=None
RATE={}
def rate_ok(key, limit=30):
    now=time.time(); db=STORE.db
    with db:
        db.execute("DELETE FROM rate WHERE t<?",(now-60,))
        if db.execute("SELECT COUNT(*) FROM rate WHERE k=?",(key,)).fetchone()[0]>=limit: return False
        db.execute("INSERT INTO rate VALUES(?,?)",(key,now))
    return True

SECURITY_HEADERS = {
    "Content-Security-Policy": ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                                "img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; "
                                "base-uri 'none'; form-action 'self'; object-src 'none'"),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), camera=(), microphone=(), payment=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
}

def add_security_headers(handler, cache="no-store"):
    for k, v in SECURITY_HEADERS.items():
        handler.send_header(k, v)
    handler.send_header("Cache-Control", cache)


class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, obj):
        body=json.dumps(obj).encode(); self.send_response(code)
        self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(body)))
        add_security_headers(self)
        self.end_headers(); self.wfile.write(body)
    def body(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
    def auth(self):
        return STORE.user_for_token((self.headers.get("Authorization","").replace("Bearer ","")))
    def do_GET(self):
        if urlparse(self.path).path=="/health": return self.send_json(200,{"ok":True,"version":"2.0.0-rc4"})
        if urlparse(self.path).path=="/leaderboard": return self.send_json(200,STORE.leaderboard())
        return self.send_json(404,{"error":"not found"})
    def do_POST(self):
        path=urlparse(self.path).path
        if not rate_ok(self.client_address[0]+path, 10 if path=="/login" else 30): return self.send_json(429,{"error":"rate limited"})
        try:
            data=self.body()
            if path=="/register":
                role=data.get("role","hunter")
                if role!="hunter": return self.send_json(403,{"error":"sponsor, judge and admin accounts are provisioned"})
                import emailverify
                uid=STORE.create_user(data["email"],data["password"],role,verified=False)
                emailverify.issue(STORE,uid,data["email"])
                return self.send_json(201,{"id":uid,"verification_required":True})
            if path=="/login":
                out=STORE.login(data["email"],data["password"])
                if isinstance(out,dict): return self.send_json(200,out)      # {"mfa_required": true, "mfa_token": ...}
                return self.send_json(200 if out else 401,{"token":out} if out else {"error":"invalid credentials"})
            if path=="/verify":
                return self.send_json(200,{"verified":verify_receipt(data["receipt"])})
            user=self.auth()
            if not user: return self.send_json(401,{"error":"authentication required"})
            if path=="/logout":
                STORE.db.execute("DELETE FROM sessions WHERE token_hash=?",(hashlib.sha256(self.headers["Authorization"].replace("Bearer ","").encode()).hexdigest(),)); STORE.db.commit()
                return self.send_json(200,{"ok":True})
            if path in ("/fix","/retest","/credential"): return self.send_json(201,STORE.stage(user,path[1:],**data))
            if path=="/challenges":
                return self.send_json(201,{"id":STORE.create_challenge(user,**data),"status":"pending"})
            if path=="/join": return self.send_json(200,STORE.join(user,data["challenge_id"]))
            if path=="/submit":
                import emailverify
                if not emailverify.is_verified(STORE,user["id"]):
                    return self.send_json(403,{"error":"verify your email first (POST /verify-email)"})
                out=STORE.submit(user,**data); out.pop("possible_duplicate")
                return self.send_json(201,out)
            if path=="/triage": return self.send_json(200,STORE.triage(user,**data))
            return self.send_json(404,{"error":"not found"})
        except PermissionError as e: return self.send_json(403,{"error":str(e)})
        except ValueError as e: return self.send_json(400,{"error":str(e) if type(e) is ValueError else "invalid request"})
        except Exception: return self.send_json(400,{"error":"invalid request"})
    def log_message(self,*a): pass

