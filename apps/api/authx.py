"""MFA (TOTP) and session hardening.

- TOTP (RFC 6238, SHA-1, 30 s, 6 digits) with replay protection: a step is
  accepted once (last_step is stored per user, a code for an older step fails).
- 8 single-use recovery codes (stored as SHA-256 hashes, shown once).
- Login with MFA active returns a short-lived mfa_token instead of a session
  token; POST /login/mfa exchanges it for a real session token.
- Sessions: idle timeout (30 min), absolute expiry (24 h), a cap of 10 sessions
  per user, list / revoke-all / rotate endpoints.
"""
import base64, hashlib, hmac, os, secrets, struct, time

import app

GET_PATHS = {"/mfa", "/sessions"}
POST_PATHS = {"/mfa/enroll", "/mfa/activate", "/mfa/disable", "/login/mfa", "/mfa/recovery",
              "/sessions/revoke-all", "/sessions/rotate"}

IDLE = 30 * 60          # a session unused for 30 minutes is dead
MAX_SESSIONS = 10       # per user
MFA_TOKEN_TTL = 300     # 5 minutes to finish the second step

SCHEMA = """
CREATE TABLE IF NOT EXISTS mfa(user_id INTEGER PRIMARY KEY, secret TEXT, active INTEGER DEFAULT 0,
    last_step INTEGER DEFAULT 0, created REAL);
CREATE TABLE IF NOT EXISTS mfa_recovery(user_id INTEGER, code_hash TEXT, used INTEGER DEFAULT 0,
    PRIMARY KEY(user_id, code_hash));
CREATE TABLE IF NOT EXISTS mfa_pending(token_hash TEXT PRIMARY KEY, user_id INTEGER, expires REAL);
CREATE TABLE IF NOT EXISTS session_meta(token_hash TEXT PRIMARY KEY, created REAL, last_used REAL);
"""


def _ready(store):
    if getattr(store, "_authx_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(SCHEMA)
        store.db.commit()
    store._authx_ready = True


def _h(s):
    return hashlib.sha256(s.encode()).hexdigest()


def _now():
    """One clock for MFA/session time — tests patch this."""
    return time.time()


# ------------------------------------------------------------------ TOTP

def totp_at(secret, step, digits=6):
    key = base64.b32decode(secret + "=" * (-len(secret) % 8))
    mac = hmac.new(key, struct.pack(">Q", step), hashlib.sha1).digest()
    o = mac[-1] & 0x0F
    return "%0*d" % (digits, (struct.unpack(">I", mac[o:o + 4])[0] & 0x7FFFFFFF) % 10 ** digits)


def match_step(secret, code, last_step):
    """The matching time step, or None. A step already used is rejected (replay)."""
    cur = int(_now() // 30)
    for s in (cur - 1, cur, cur + 1):
        if s > last_step and hmac.compare_digest(totp_at(secret, s), str(code)):
            return s
    return None


def _mfa(store, uid):
    return store.db.execute("SELECT * FROM mfa WHERE user_id=?", (uid,)).fetchone()


def _new_session(store, uid):
    """Create a session token + meta, enforce the per-user cap."""
    token = secrets.token_urlsafe(32)
    h = _h(token)
    now = _now()
    store.db.execute("INSERT INTO sessions VALUES(?,?,?)", (h, uid, now + 86400))
    store.db.execute("INSERT OR REPLACE INTO session_meta VALUES(?,?,?)", (h, now, now))
    rows = store.db.execute("SELECT s.token_hash FROM sessions s WHERE s.user_id=? ORDER BY s.expires", (uid,)).fetchall()
    for r in rows[:-MAX_SESSIONS]:                      # oldest sessions over the cap
        store.db.execute("DELETE FROM sessions WHERE token_hash=?", (r[0],))
        store.db.execute("DELETE FROM session_meta WHERE token_hash=?", (r[0],))
    store.db.commit()
    return token


# ------------------------------------------------------------------ endpoints

def get_mfa(store, user):
    m = _mfa(store, user["id"])
    left = store.db.execute("SELECT COUNT(*) FROM mfa_recovery WHERE user_id=? AND used=0", (user["id"],)).fetchone()[0]
    return {"enrolled": bool(m), "active": bool(m and m["active"]), "recovery_codes_left": left}


def post_mfa_enroll(store, user, d):
    current = _mfa(store, user["id"])
    if current and current["active"]:
        raise PermissionError("disable active MFA using a current code before replacing it")
    secret = base64.b32encode(os.urandom(20)).decode().rstrip("=")
    with store.db:
        if store.db.execute("INSERT INTO mfa(user_id, secret, active, last_step, created) VALUES(?,?,0,0,?) "
                            "ON CONFLICT(user_id) DO UPDATE SET secret=excluded.secret, last_step=0, "
                            "created=excluded.created WHERE mfa.active=0",
                            (user["id"], secret, _now())).rowcount != 1:
            raise PermissionError("active MFA cannot be replaced")
    store.audit(user["id"], "mfa_enroll_started")
    uri = "otpauth://totp/Bugython:%s?secret=%s&issuer=Bugython&digits=6&period=30" % (user["email"], secret)
    return 201, {"secret": secret, "otpauth_url": uri,
                 "next": "POST /mfa/activate with a 6-digit code from your authenticator"}


def post_mfa_activate(store, user, d):
    m = _mfa(store, user["id"])
    if not m or m["active"]:
        raise ValueError("enroll first; active MFA cannot be reactivated")
    step = match_step(m["secret"], str(d.get("code", "")), m["last_step"])
    if step is None:
        raise ValueError("invalid or already-used code")
    codes = ["%s-%s" % (secrets.token_hex(2), secrets.token_hex(2)) for _ in range(8)]
    with store.db:
        if store.db.execute("UPDATE mfa SET active=1, last_step=? WHERE user_id=? AND active=0 AND secret=?",
                            (step, user["id"], m["secret"])).rowcount != 1:
            raise ValueError("enrollment changed")
        # The current session just proved possession; all other pre-MFA sessions die.
        store.db.execute("DELETE FROM sessions WHERE user_id=? AND token_hash<>?",
                         (user["id"], user.get("_session_token_hash", "")))
        store.db.execute("DELETE FROM session_meta WHERE token_hash NOT IN (SELECT token_hash FROM sessions)")
        store.db.execute("DELETE FROM mfa_pending WHERE user_id=?", (user["id"],))
        store.db.execute("DELETE FROM mfa_recovery WHERE user_id=?", (user["id"],))
        for c in codes:
            store.db.execute("INSERT INTO mfa_recovery VALUES(?,?,0)", (user["id"], _h(c)))
    store.audit(user["id"], "mfa_activated")
    return 200, {"active": True, "recovery_codes": codes}


def post_mfa_disable(store, user, d):
    m = _mfa(store, user["id"])
    if not m or not m["active"]:
        raise ValueError("MFA is not active")
    step = match_step(m["secret"], str(d.get("code", "")), m["last_step"])
    if step is None:
        raise ValueError("invalid or already-used code")
    with store.db:
        if store.db.execute("UPDATE mfa SET active=0, last_step=? WHERE user_id=? AND active=1 AND last_step<?",
                            (step, user["id"], step)).rowcount != 1:
            raise ValueError("invalid or already-used code")
        store.db.execute("DELETE FROM mfa_pending WHERE user_id=?", (user["id"],))
        store.db.execute("DELETE FROM mfa_recovery WHERE user_id=?", (user["id"],))
    store.audit(user["id"], "mfa_disabled")
    return 200, {"active": False}


def _pending(store, uid):
    token = secrets.token_urlsafe(24)
    with store.db:
        store.db.execute("INSERT OR REPLACE INTO mfa_pending VALUES(?,?,?)", (_h(token), uid, _now() + MFA_TOKEN_TTL))
    return token


def _take_pending(store, mfa_token):
    row = store.db.execute("SELECT * FROM mfa_pending WHERE token_hash=?", (_h(str(mfa_token)),)).fetchone()
    if not row or row["expires"] < _now():
        raise ValueError("mfa token expired or unknown")
    return row["user_id"]


def _clear_pending(store, mfa_token):
    if store.db.execute("DELETE FROM mfa_pending WHERE token_hash=? AND expires>=?",
                        (_h(str(mfa_token)), _now())).rowcount != 1:
        raise ValueError("mfa token expired or already used")


def post_login_mfa(store, user, d):
    """Public: exchange an mfa_token + a TOTP code for a session token."""
    uid = _take_pending(store, d.get("mfa_token", ""))
    m = _mfa(store, uid)
    if not m or not m["active"] or store._disabled(uid):
        raise ValueError("MFA is not active for this account")
    step = match_step(m["secret"], str(d.get("code", "")), m["last_step"])
    if step is None:
        raise ValueError("invalid or already-used code")
    with store.db:
        if store.db.execute("UPDATE mfa SET last_step=? WHERE user_id=? AND active=1 AND last_step<?",
                            (step, uid, step)).rowcount != 1:
            raise ValueError("invalid or already-used code")
        _clear_pending(store, d.get("mfa_token", ""))
    token = _new_session(store, uid)
    store.audit(uid, "login_mfa")
    return 200, {"token": token}


def post_mfa_recovery(store, user, d):
    """Public: exchange an mfa_token + a recovery code for a session token."""
    uid = _take_pending(store, d.get("mfa_token", ""))
    m = _mfa(store, uid)
    if not m or not m["active"] or store._disabled(uid):
        raise ValueError("MFA is not active for this account")
    code = str(d.get("code", "")).strip()
    row = store.db.execute("SELECT * FROM mfa_recovery WHERE user_id=? AND code_hash=? AND used=0",
                           (uid, _h(code))).fetchone()
    if not row:
        raise ValueError("unknown or used recovery code")
    with store.db:
        if store.db.execute("UPDATE mfa_recovery SET used=1 WHERE user_id=? AND code_hash=? AND used=0",
                            (uid, _h(code))).rowcount != 1:
            raise ValueError("unknown or used recovery code")
        _clear_pending(store, d.get("mfa_token", ""))
    token = _new_session(store, uid)
    store.audit(uid, "login_recovery_code")
    return 200, {"token": token}


def get_sessions(store, user):
    rows = store.db.execute(
        "SELECT s.token_hash, s.expires, m.created, m.last_used FROM sessions s"
        " LEFT JOIN session_meta m ON m.token_hash=s.token_hash WHERE s.user_id=? ORDER BY s.expires", (user["id"],)).fetchall()
    return {"sessions": [{"id": r[0][:12], "created": r[2], "last_used": r[3], "expires": r[1]} for r in rows],
            "idle_timeout_seconds": IDLE, "max_sessions": MAX_SESSIONS}


def post_sessions_revoke_all(store, user, d):
    n = store.db.execute("SELECT COUNT(*) FROM sessions WHERE user_id=?", (user["id"],)).fetchone()[0]
    with store.db:
        store.db.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
        store.db.execute("DELETE FROM session_meta WHERE token_hash NOT IN (SELECT token_hash FROM sessions)")
    store.audit(user["id"], "sessions_revoked", str(n))
    return 200, {"revoked": n}


def post_sessions_rotate(store, user, d):
    """Invalidate every session of the user and issue a fresh token."""
    with store.db:
        store.db.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
    token = _new_session(store, user["id"])
    store.audit(user["id"], "session_rotated")
    return 200, {"token": token}


GET = {"/mfa": get_mfa, "/sessions": get_sessions}
POST = {"/mfa/enroll": post_mfa_enroll, "/mfa/activate": post_mfa_activate, "/mfa/disable": post_mfa_disable,
        "/login/mfa": post_login_mfa, "/mfa/recovery": post_mfa_recovery,
        "/sessions/revoke-all": post_sessions_revoke_all, "/sessions/rotate": post_sessions_rotate}
PUBLIC_POST = {"/login/mfa", "/mfa/recovery"}          # no session needed: the mfa_token is the credential


def get(store, user, path):
    _ready(store)
    return 200, GET[path](store, user)


def post(store, user, path, data):
    _ready(store)
    return POST[path](store, user, data)
