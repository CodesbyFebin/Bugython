"""Pinned educational catalog; verify source bytes before any preflight signature.

Verification here establishes the local reviewed snapshot, not runtime isolation.
The runtime must separately verify the identical staged bytes at admission.
"""
import hashlib
import json
import os
import stat
from pathlib import Path

import app
from workloads_pin import CATALOG_DIGEST

GET_PATHS = set()          # routed by prefix from server.py
POST_PATHS = set()
CATALOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "workloads_catalog.json")
FIXTURE_ROOT = Path(__file__).resolve().parents[2] / "fixtures"
SCHEMA = "bugython.workloads.v1"
MAX_SOURCE_BYTES = 1024 * 1024
MAX_SOURCE_ENTRIES = 256


def _sha(value):
    return hashlib.sha256(app.canonical(value).encode()).hexdigest()


def _source_files(root):
    """Hash the exact regular-file tree, rejecting symlinks and extra files."""
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise ValueError("workload fixture directory unavailable")
    files = []
    pending = [root]
    entries = 0
    total = 0
    while pending:
        directory = pending.pop()
        for path in directory.iterdir():
            entries += 1
            if entries > MAX_SOURCE_ENTRIES:
                raise ValueError("workload fixture entry limit exceeded")
            mode = path.lstat().st_mode
            if stat.S_ISDIR(mode):
                pending.append(path)
            elif stat.S_ISREG(mode):
                flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
                with os.fdopen(os.open(path, flags), "rb") as fd:
                    info = os.fstat(fd.fileno())
                    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_SOURCE_BYTES - total:
                        raise ValueError("workload fixture byte limit exceeded")
                    data = fd.read(MAX_SOURCE_BYTES - total + 1)
                    total += len(data)
                    if total > MAX_SOURCE_BYTES:
                        raise ValueError("workload fixture byte limit exceeded")
                    digest = hashlib.sha256(data).hexdigest()
                files.append({"path": path.relative_to(root).as_posix(), "sha256": digest})
            else:
                raise ValueError("workload fixture contains non-regular source")
    return sorted(files, key=lambda f: f["path"])


def reviewed_catalog():
    """Return the exact pinned catalog only when every fixture matches the pin."""
    try:
        with open(CATALOG_PATH, encoding="utf-8") as fh:
            raw = fh.read(MAX_SOURCE_BYTES + 1)
            if len(raw) > MAX_SOURCE_BYTES:
                raise ValueError("workload catalog byte limit exceeded")
            doc = json.loads(raw)
        if not isinstance(doc, dict) or set(doc) != {"schema", "workloads", "catalog_digest"}:
            raise ValueError("invalid workload catalog shape")
        body = {"schema": doc["schema"], "workloads": doc["workloads"]}
        if body["schema"] != SCHEMA or _sha(body) != doc["catalog_digest"] or doc["catalog_digest"] != CATALOG_DIGEST:
            raise ValueError("workload catalog digest mismatch")
        if not stat.S_ISDIR(FIXTURE_ROOT.lstat().st_mode):
            raise ValueError("workload fixture root unavailable")
        for w in body["workloads"]:
            # Path is derived from the pinned catalog, never a client path.
            if w["path"] != "fixtures/" + w["id"] or Path(w["id"]).name != w["id"]:
                raise ValueError("invalid workload fixture path")
            files = _source_files(FIXTURE_ROOT / w["id"])
            if files != w["files"] or _sha(files) != w["source_digest"]:
                raise ValueError("workload fixture digest mismatch")
        return body
    except (OSError, KeyError, TypeError, UnicodeError, json.JSONDecodeError):
        raise ValueError("workload catalog or fixture unavailable") from None


def catalog():
    return reviewed_catalog()["workloads"]


def workload(wid, reviewed=None):
    for w in (catalog() if reviewed is None else reviewed["workloads"]):
        if w["id"] == wid:
            return w
    return None


def get_workloads(store, user):
    reviewed = reviewed_catalog()
    return 200, {"schema": SCHEMA, "catalog_sha256": CATALOG_DIGEST, "execution_enabled": False,
                 "workloads": [{**w, "files": len(w["files"])} for w in reviewed["workloads"]]}


def dispatch(method, path, user, data=None):
    try:
        if method == "GET" and path.rstrip("/") == "/workloads":
            return get_workloads(app.STORE, user)
        return 404, {"error": "not found"}
    except ValueError as e:
        return 400, {"error": str(e)}
