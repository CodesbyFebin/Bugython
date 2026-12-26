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



def verify_artifacts(manifest, artifacts):
    """Match exact signed metadata to independently fetched plaintext evidence bytes."""
    try:
        expected = manifest["artifacts"]
        if (not isinstance(expected, list) or len(expected) > 20
                or not isinstance(artifacts, list) or len(artifacts) != len(expected)):
            return False
        if len({e.get("name") for e in expected if isinstance(e, dict) and isinstance(e.get("name"), str)}) != len(expected):
            return False
        by_name = {}
        total = 0
        for item in artifacts:
            name, content = item["name"], item["content"]
            if (not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,120}", name)
                    or not isinstance(content, str) or name in by_name):
                return False
            raw = content.encode("utf-8")
            total += len(raw)
            if len(raw) > 200_000 or total > 500_000:
                return False
            by_name[name] = (len(raw), hashlib.sha256(raw).hexdigest())
        return all(
            isinstance(e.get("name"), str) and e["name"] in by_name
            and e.get("bytes") == by_name[e["name"]][0]
            and e.get("sha256") == by_name[e["name"]][1]
            for e in expected
        )
    except (ValueError, KeyError, TypeError, AttributeError, UnicodeError):
        return False


def fetch_evidence(port, token, project, task_id, manifest_digest):
    if not re.fullmatch(r"[0-9a-f-]{36}", task_id):
        return False
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        conn.request("GET", "/v1/evidence/bugython/" + task_id,
                     headers={"Authorization": "Bearer " + token})
        res = conn.getresponse()
        if res.status != 200:
            return False
        raw = res.read(700_001)
        if len(raw) > 700_000:
            return False
        body = json.loads(raw)
        if (body.get("schema") != "hackasandbox.bugython.artifacts.v1"
                or body.get("project") != project
                or body.get("taskId") != task_id
                or body.get("manifestDigest") != manifest_digest):
            return False
        return body.get("artifacts")
    except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException):
        return False
    finally:
        conn.close()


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
            if verified == "manifest_verified":
                artifacts = fetch_evidence(u.port, token, project, task["id"],
                                           receipt["manifestDigest"])
                verified = ("artifact_verified" if artifacts is not False and
                            verify_artifacts(receipt["manifest"], artifacts) else
                            "unverified")
            result.append({"id": task["id"], "state": task["state"], "created": task["created"],
                           "deadline": task["deadline"], "commit": task["spec"]["commit"],
                           "receiptStatus": verified,
                           "outcome": receipt["manifest"]["outcome"] if receipt and verified == "artifact_verified" else None})
        return 200, {"status": "connected", "executionEnabled": False, "tasks": result,
                     "assurance": "Signed manifest and artifact bytes checked where available; worker outcome and host isolation remain unverified."}
    except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException):
        return 503, {"status": "unavailable", "executionEnabled": False, "tasks": [],
                     "error": "HackaSandbox connection or trust configuration unavailable"}
