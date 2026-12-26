"""OIDC login (authorization-code flow, RS256 id_token verified against the provider JWKS).

Configuration (all required, else the whole feature stays disabled and answers 503):
    BUGYTHON_OIDC_ISSUER          e.g. https://accounts.example.com
    BUGYTHON_OIDC_CLIENT_ID
    BUGYTHON_OIDC_CLIENT_SECRET
    BUGYTHON_OIDC_REDIRECT_URI    default http://127.0.0.1:8787/oidc/callback

Endpoints: GET /oidc/status (public), GET /oidc/login (public -> authorize_url),
POST /oidc/callback {code, state} (public -> session token).  The state and the
nonce are stored server-side and single-use; the id_token signature, iss, aud,
exp and nonce are all checked before a session is issued.
"""
import base64, hashlib, json, os, secrets, time, urllib.parse, urllib.request

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

import app, authx

GET_PATHS = {"/oidc/status", "/oidc/login"}
POST_PATHS = {"/oidc/callback"}
PUBLIC_GET = {"/oidc/status", "/oidc/login"}
PUBLIC_POST = {"/oidc/callback"}

STATE_TTL = 600
SCHEMA = "CREATE TABLE IF NOT EXISTS oidc_state(state TEXT PRIMARY KEY, nonce TEXT, created REAL, expires REAL);"

_cache = {}


def _ready(store):
    if getattr(store, "_oidc_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(SCHEMA)
        store.db.commit()
    store._oidc_ready = True


def _cfg():
    issuer = os.environ.get("BUGYTHON_OIDC_ISSUER", "").rstrip("/")
    cid = os.environ.get("BUGYTHON_OIDC_CLIENT_ID", "")
    secret = os.environ.get("BUGYTHON_OIDC_CLIENT_SECRET", "")
    if not (issuer and cid and secret):
        return None
    return {"issuer": issuer, "client_id": cid, "client_secret": secret,
            "redirect_uri": os.environ.get("BUGYTHON_OIDC_REDIRECT_URI", "http://127.0.0.1:8787/oidc/callback")}


def _b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _get_json(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.loads(r.read())


def _discover(cfg):
    if cfg["issuer"] not in _cache:
        _cache[cfg["issuer"]] = _get_json(cfg["issuer"] + "/.well-known/openid-configuration")
    return _cache[cfg["issuer"]]


def _jwks(cfg):
    doc = _discover(cfg)
    keys = _get_json(doc["jwks_uri"]).get("keys", [])
    return {k.get("kid"): k for k in keys if k.get("kty") == "RSA"}


def _verify_id_token(token, cfg, nonce):
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("id_token is not a JWT")
    header = json.loads(_b64d(parts[0])); claims = json.loads(_b64d(parts[1]))
    if header.get("alg") != "RS256":
        raise ValueError("id_token alg must be RS256")
    jwk = _jwks(cfg).get(header.get("kid"))
    if not jwk:
        raise ValueError("id_token kid not found in the provider JWKS")
    key = rsa.RSAPublicNumbers(int.from_bytes(_b64d(jwk["e"]), "big"),
                               int.from_bytes(_b64d(jwk["n"]), "big")).public_key()
    try:
        key.verify(_b64d(parts[2]), (parts[0] + "." + parts[1]).encode(), padding.PKCS1v15(), hashes.SHA256())
    except Exception:
        raise ValueError("id_token signature is invalid")
    if claims.get("iss") != cfg["issuer"]:
        raise ValueError("id_token issuer mismatch")
    aud = claims.get("aud")
    if isinstance(aud, list):
        aud = cfg["client_id"] if cfg["client_id"] in aud else None
    if aud != cfg["client_id"]:
        raise ValueError("id_token audience mismatch")
    if int(claims.get("exp", 0)) <= time.time():
        raise ValueError("id_token expired")
    if nonce is not None and claims.get("nonce") != nonce:
        raise ValueError("id_token nonce mismatch")
    return claims


# ------------------------------------------------------------------ endpoints

def get_oidc_status(store, user):
    return 200, {"configured": _cfg() is not None}


def get_oidc_login(store, user):
    _ready(store)
    cfg = _cfg()
    if not cfg:
        return 503, {"error": "OIDC is not configured (set BUGYTHON_OIDC_ISSUER, _CLIENT_ID, _CLIENT_SECRET)"}
    doc = _discover(cfg)
    state, nonce = secrets.token_urlsafe(24), secrets.token_urlsafe(16)
    with store.db:
        store.db.execute("INSERT OR REPLACE INTO oidc_state VALUES(?,?,?,?)", (state, nonce, time.time(), time.time() + STATE_TTL))
    q = urllib.parse.urlencode({"response_type": "code", "client_id": cfg["client_id"], "redirect_uri": cfg["redirect_uri"],
                                "scope": "openid email profile", "state": state, "nonce": nonce})
    return 200, {"authorize_url": doc["authorization_endpoint"] + ("&" if "?" in doc["authorization_endpoint"] else "?") + q,
                 "state": state}


def post_oidc_callback(store, user, d):
    _ready(store)
    cfg = _cfg()
    if not cfg:
        raise ValueError("OIDC is not configured")
    state = str(d.get("state", ""))
    row = store.db.execute("SELECT * FROM oidc_state WHERE state=?", (state,)).fetchone()
    if not row or row["expires"] < time.time():
        raise ValueError("unknown or expired OIDC state")
    with store.db:
        if store.db.execute("DELETE FROM oidc_state WHERE state=? AND expires>=?",
                            (state, time.time())).rowcount != 1:
            raise ValueError("unknown or expired OIDC state")
    doc = _discover(cfg)
    form = urllib.parse.urlencode({"grant_type": "authorization_code", "code": d.get("code", ""),
                                   "redirect_uri": cfg["redirect_uri"], "client_id": cfg["client_id"],
                                   "client_secret": cfg["client_secret"]}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(doc["token_endpoint"], form, {"Accept": "application/json"}), timeout=10) as r:
            tok = json.loads(r.read())
    except Exception:
        raise ValueError("token endpoint rejected the code")
    claims = _verify_id_token(tok.get("id_token", ""), cfg, row["nonce"])
    email = (claims.get("email") or "").strip().lower()
    if claims.get("email_verified") is not True or not email or "@" not in email:
        raise ValueError("the provider did not return a verified email claim")
    u = store.db.execute("SELECT id, role FROM users WHERE email=?", (email,)).fetchone()
    if not u:
        uid = store.create_user(email, secrets.token_urlsafe(18), "hunter", verified=True)
    else:
        uid = u["id"]
    if store._disabled(uid):
        raise ValueError("account unavailable")
    mfa = authx._mfa(store, uid)
    if mfa and mfa["active"]:
        return 200, {"mfa_required": True, "mfa_token": authx._pending(store, uid)}
    if u and u["role"] != "hunter":
        raise ValueError("staff OIDC login requires local MFA")
    token = authx._new_session(store, uid)
    store.audit(uid, "login_oidc")
    return 200, {"token": token, "email": email}


GET = {"/oidc/status": get_oidc_status, "/oidc/login": get_oidc_login}
POST = {"/oidc/callback": post_oidc_callback}


def get(store, user, path):
    return GET[path](store, user)


def post(store, user, path, data):
    return POST[path](store, user, data)
