"""Read-only HackaSandbox v1 integration. No caller-controlled host, command or target."""
import base64
import hashlib
import http.client
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from cryptography.hazmat.primitives.serialization import load_pem_public_key
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

import app

GET_PATHS = {"/execution-center"}
POST_PATHS = set()


def canonical(value):
    # HackaSandbox canonical format for its fixed-key, integer/string manifest.
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def check_receipt(task, pinned, trust):
    try:
        receipt = task["receipt"]
        if not receipt:
            return "not_recorded"
        key = load_pem_public_key(pinned)
        if not isinstance(key, Ed25519PublicKey):
            return "unverified"
        kid = "ed25519:" + hashlib.sha256(pinned).hexdigest()
        # No trust-on-first-use or accepting a key supplied only by the runtime.
        if receipt["keyId"] != kid or not any(
            k["keyId"] == kid and k["publicKey"].encode() == pinned
            and k["status"] in ("active", "retired") for k in trust
        ):
            return "unverified"
        m = receipt["manifest"]
        raw = canonical(m)
        if (m["schema"] != "hackasandbox.evidence.v1"
                or m["taskId"] != task["id"] or m["commit"] != task["spec"]["commit"]
                or m["taskDigest"] != hashlib.sha256(canonical(task["spec"])).hexdigest()
                or receipt["manifestDigest"] != hashlib.sha256(raw).hexdigest()):
            return "unverified"
        key.verify(base64.b64decode(receipt["signature"], validate=True), raw)
        return "manifest_verified"
    except Exception:
        return "unverified"


def get(store, user, path):
    tenant = app.env("SANDBOX_TENANT")
    project = app.env("SANDBOX_PROJECT")
    token = app.env("SANDBOX_TOKEN")
    url = app.env("SANDBOX_ORIGIN")
    keypath = app.env("SANDBOX_PUBLIC_KEY")
    if user["role"] not in ("sponsor", "admin", "judge"):
        raise PermissionError("staff role required")
    if not all((tenant, project, token, url, keypath)):
        return 200, {"status": "not_configured", "executionEnabled": False, "tasks": []}
    if user["tenant"] != tenant:
        raise PermissionError("sandbox is not assigned to this tenant")
    try:
        u = urlsplit(url)
        if (u.scheme != "http" or u.hostname != "127.0.0.1" or not u.port
                or u.username or u.password or u.path not in ("", "/") or u.query or u.fragment
                or not re.fullmatch(r"bugython-[a-zA-Z0-9_.-]{1,60}", project)
                or len(token) < 32):
            raise ValueError("invalid configuration")
        pinned = Path(keypath).read_bytes()
        if len(pinned) > 2048 or not isinstance(load_pem_public_key(pinned), Ed25519PublicKey):
            raise ValueError("invalid independent key")
        conn = http.client.HTTPConnection("127.0.0.1", u.port, timeout=3)
        try:
            conn.request("GET", "/v1/status/bugython", headers={"Authorization": "Bearer " + token})
            res = conn.getresponse()
            if res.status != 200:
                raise ValueError("runtime rejected request")
            raw = res.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("response exceeds limit")
            data = json.loads(raw)
        finally:
            conn.close()
        if (data["schema"] != "hackasandbox.bugython.status.v1" or data["project"] != project
                or data["executionEnabled"] is not False or not isinstance(data["tasks"], list)
                or len(data["tasks"]) > 100):
            raise ValueError("unexpected runtime contract")
        result = []
        for task in data["tasks"]:
            if task["spec"]["project"] != project:
                raise ValueError("project mismatch")
            receipt = task["receipt"]
            verified = check_receipt(task, pinned, data["trust"])
            result.append({"id": task["id"], "state": task["state"], "created": task["created"],
                           "deadline": task["deadline"], "commit": task["spec"]["commit"],
                           "receiptStatus": verified,
                           "outcome": receipt["manifest"]["outcome"] if receipt and verified == "manifest_verified" else None})
        return 200, {"status": "connected", "executionEnabled": False, "tasks": result,
                     "assurance": "Signed manifest metadata only; artifact bytes and isolation are not verified."}
    except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException):
        return 503, {"status": "unavailable", "executionEnabled": False, "tasks": [],
                     "error": "HackaSandbox connection or trust configuration unavailable"}
