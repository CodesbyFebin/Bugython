"""Email verification: single-use tokens, a dev outbox (SMTP when configured), a verified flag.

Flow: POST /register creates the user UNVERIFIED and issues a token; the token is
"sent" — through SMTP if BUGYTHON_SMTP_URL is set, and always into the `outbox`
table (the dev mail sink an admin can read: GET /email/outbox).
POST /verify-email {token} marks the account verified.  Operator-provisioned
accounts (create_user) are verified from the start.
POST /submit is refused until the account is verified.
"""
import hashlib, os, secrets, smtplib, time
from email.message import EmailMessage

import app

GET_PATHS = {"/email/status", "/email/outbox"}
POST_PATHS = {"/verify-email", "/verify-email/resend", "/password-reset/request", "/password-reset/confirm"}
PUBLIC_POST = {"/verify-email", "/verify-email/resend", "/password-reset/request", "/password-reset/confirm"}

TOKEN_TTL = 24 * 3600
SCHEMA = """
CREATE TABLE IF NOT EXISTS email_verified(user_id INTEGER PRIMARY KEY, verified_at REAL);
CREATE TABLE IF NOT EXISTS email_tokens(user_id INTEGER, token_hash TEXT PRIMARY KEY, expires REAL, used INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY, to_addr TEXT, subject TEXT, body TEXT, created REAL);
CREATE TABLE IF NOT EXISTS password_reset(user_id INTEGER, token_hash TEXT PRIMARY KEY, expires REAL, used INTEGER DEFAULT 0);
"""


def _ready(store):
    if getattr(store, "_email_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(SCHEMA)
        store.db.commit()
    store._email_ready = True


def is_verified(store, uid):
    _ready(store)
    try:
        return bool(store.db.execute("SELECT 1 FROM email_verified WHERE user_id=?", (uid,)).fetchone())
    except Exception:
        return True


def mark_verified(store, uid):
    _ready(store)
    store.db.execute("INSERT OR REPLACE INTO email_verified VALUES(?,?)", (uid, time.time()))
    store.db.commit()


def _h(s):
    return hashlib.sha256(s.encode()).hexdigest()


def _send(store, to, token, subject="Bugython — verify your email", lead="Welcome to Bugython.\n\nVerify your email address with this token:"):
    body = (lead + "\n\n    %s\n\nIt is valid for 24 hours.\n" % token)
    store.db.execute("INSERT INTO outbox(to_addr, subject, body, created) VALUES(?,?,?,?)",
                     (to, subject, body, time.time()))
    store.db.commit()
    smtp = os.environ.get("BUGYTHON_SMTP_URL")
    if smtp:                                   # e.g. smtp://user:pass@host:587  (optional; off by default)
        try:
            from urllib.parse import urlsplit
            u = urlsplit(smtp)
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = os.environ.get("BUGYTHON_SMTP_FROM", "no-reply@bugython.in")
            msg["To"] = to
            msg.set_content(body)
            with smtplib.SMTP(u.hostname or "localhost", u.port or 25, timeout=10) as s:
                if u.username:
                    s.starttls(); s.login(u.username, u.password or "")
                s.send_message(msg)
        except Exception:
            pass                               # the outbox row above is still there


def issue(store, uid, email):
    _ready(store)
    token = secrets.token_urlsafe(24)
    store.db.execute("INSERT INTO email_tokens VALUES(?,?,?,0)", (uid, _h(token), time.time() + TOKEN_TTL))
    store.db.commit()
    _send(store, email, token)
    return token


def latest_token(store, email, subject=None):
    """The token from the last outbox mail for this address (tests / dev)."""
    if subject:
        row = store.db.execute("SELECT body FROM outbox WHERE to_addr=? AND subject=? ORDER BY id DESC LIMIT 1",
                               (email.lower(), subject)).fetchone()
    else:
        row = store.db.execute("SELECT body FROM outbox WHERE to_addr=? ORDER BY id DESC LIMIT 1", (email.lower(),)).fetchone()
    if not row:
        return None
    for line in row[0].splitlines():
        line = line.strip()
        if line and " " not in line and len(line) >= 20:
            return line
    return None


# ------------------------------------------------------------------ endpoints

def post_verify_email(store, user, d):
    _ready(store)
    token = str(d.get("token", "")).strip()
    if not token:
        raise ValueError("token required")
    row = store.db.execute("SELECT * FROM email_tokens WHERE token_hash=? AND used=0", (_h(token),)).fetchone()
    if not row or row["expires"] < time.time():
        raise ValueError("invalid or expired token")
    with store.db:
        store.db.execute("UPDATE email_tokens SET used=1 WHERE token_hash=?", (_h(token),))
        store.db.execute("INSERT OR REPLACE INTO email_verified VALUES(?,?)", (row["user_id"], time.time()))
    store.audit(row["user_id"], "email_verified")
    return 200, {"verified": True}


def post_verify_email_resend(store, user, d):
    _ready(store)
    email = str(d.get("email", "")).strip().lower()
    u = store.db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
    if u and not is_verified(store, u["id"]):
        issue(store, u["id"], email)
    return 200, {"ok": True, "note": "if the account exists and is unverified, a new token was sent"}


def get_email_status(store, user):
    _ready(store)
    return 200, {"verified": is_verified(store, user["id"])}


def get_email_outbox(store, user):
    _ready(store)
    if user["role"] != "admin":
        raise PermissionError("admin role required")
    rows = store.db.execute("SELECT id, to_addr, subject, body, created FROM outbox ORDER BY id DESC LIMIT 20").fetchall()
    return 200, {"messages": [{"id": r["id"], "to": r["to_addr"], "subject": r["subject"],
                               "body": r["body"], "created": r["created"]} for r in rows]}


RESET_SUBJECT = "Bugython — password reset"


def post_password_reset_request(store, user, d):
    """Always 200: never reveals whether the address has an account."""
    _ready(store)
    email = str(d.get("email", "")).strip().lower()
    u = store.db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
    if u:
        token = secrets.token_urlsafe(24)
        with store.db:
            store.db.execute("INSERT OR REPLACE INTO password_reset VALUES(?,?,?,0)", (u["id"], _h(token), time.time() + 3600))
        _send(store, email, token, subject=RESET_SUBJECT,
              lead="Someone asked to reset the Bugython password for this address. Use this token:")
    return 200, {"ok": True, "note": "if the account exists, a reset token was sent (valid 1 hour)"}


def post_password_reset_confirm(store, user, d):
    _ready(store)
    token = str(d.get("token", "")).strip()
    password = str(d.get("password", ""))
    if len(password) < 8:
        raise ValueError("password must be at least 8 characters")
    row = store.db.execute("SELECT * FROM password_reset WHERE token_hash=? AND used=0", (_h(token),)).fetchone()
    if not row or row["expires"] < time.time():
        raise ValueError("invalid or expired reset token")
    with store.db:
        if store.db.execute("UPDATE password_reset SET used=1 WHERE token_hash=? AND used=0 AND expires>=?",
                            (_h(token), time.time())).rowcount != 1:
            raise ValueError("invalid or expired reset token")
        store.set_password(row["user_id"], password, commit=False)
        store.db.execute("DELETE FROM password_reset WHERE user_id=? AND token_hash<>?", (row["user_id"], _h(token)))
        store.db.execute("DELETE FROM mfa_pending WHERE user_id=?", (row["user_id"],))
        store.db.execute("DELETE FROM session_meta WHERE token_hash IN (SELECT token_hash FROM sessions WHERE user_id=?)", (row["user_id"],))
        store.db.execute("DELETE FROM sessions WHERE user_id=?", (row["user_id"],))     # every session dies
    store.audit(row["user_id"], "password_reset")
    return 200, {"reset": True, "sessions_revoked": True}


GET = {"/email/status": get_email_status, "/email/outbox": get_email_outbox}
POST = {"/verify-email": post_verify_email, "/verify-email/resend": post_verify_email_resend,
        "/password-reset/request": post_password_reset_request, "/password-reset/confirm": post_password_reset_confirm}


def get(store, user, path):
    return GET[path](store, user)


def post(store, user, path, data):
    return POST[path](store, user, data)
