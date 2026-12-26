"""Immutable educational workload catalog (RC24).

`apps/api/workloads_catalog.json` (schema `bugython.workloads.v1`) lists the only
workloads Bugython may ask a runtime to run: harmless fixtures from `fixtures/`, each
with the SHA-256 of every file and a `source_digest` over the whole tree. The catalog
digest is pinned in `apps/api/workloads_pin.py`; `catalog()` recomputes it and refuses
to load a catalog that differs, so an edited catalog or fixture is detected before
anything is read.

This module is the *catalog* only. The signed request → judge approval → validate
workflow for one workload lives in `execution_authorization.py` (RC23), and execution
itself stays disabled until isolation is qualified.

Regenerate after changing a fixture:  python3 scripts/gen_workload_catalog.py
"""
import hashlib, json, os

import app

GET_PATHS = set()          # routed by prefix from server.py
POST_PATHS = set()

CATALOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "workloads_catalog.json")


def _sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def catalog():
    """The pinned workload catalog. Raises ValueError when the catalog is not the pinned one."""
    with open(CATALOG_PATH, encoding="utf-8") as fh:
        doc = json.load(fh)
    body = {"schema": doc.get("schema"), "workloads": doc.get("workloads", [])}
    digest = _sha(app.canonical(body))
    if digest != doc.get("catalog_digest"):
        raise ValueError("workload catalog digest mismatch")
    try:
        from workloads_pin import CATALOG_DIGEST as PINNED
    except Exception:
        raise ValueError("workload catalog pin is missing")
    if digest != PINNED:
        raise ValueError("workload catalog is not the pinned catalog")
    return doc["workloads"]


def workload(wid):
    for w in catalog():
        if w["id"] == wid:
            return w
    return None


def get_workloads(store, user):
    return 200, {"schema": "bugython.workloads.v1", "execution_enabled": False,
                 "workloads": [{"id": w["id"], "name": w["name"], "module": w["module"],
                                "description": w["description"], "path": w["path"],
                                "source_digest": w["source_digest"], "files": len(w["files"]),
                                "capabilities": w["capabilities"], "budget_seconds": w["budget_seconds"],
                                "network": w["network"]} for w in catalog()]}


def dispatch(method, path, user, data=None):
    try:
        if method == "GET" and path.rstrip("/") == "/workloads":
            return get_workloads(app.STORE, user)
        return 404, {"error": "not found"}
    except ValueError as e:
        return 400, {"error": str(e)}
