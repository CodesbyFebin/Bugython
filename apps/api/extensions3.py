"""Ultimate 3.1 module pack 3 — the last 4 modules.

SecurityKnowledgeGraph, ThreatIntelligence, BenchmarkHub, FederationHub.

State lives in the same SQLite store. No external service is called: the
knowledge graph is derived from real rows, the indicator store is local, the
benchmark re-run is the deterministic baseline, and federation verification
uses a public key the tenant pinned itself.
"""
import hashlib, json, re, time

import app

GET_PATHS = {"/graph", "/threatintel", "/benchmarkhub", "/federation"}
POST_PATHS = {"/graph/query", "/threatintel", "/benchmarkhub", "/benchmarkhub/verify",
              "/federation/peer", "/federation/verify", "/federation/export"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS indicators(id INTEGER PRIMARY KEY, tenant TEXT, kind TEXT, value TEXT, confidence INTEGER, source TEXT, license TEXT, created REAL, created_by INTEGER);
CREATE TABLE IF NOT EXISTS benchmark_reports(id INTEGER PRIMARY KEY, tenant TEXT, title TEXT, run_id INTEGER, dataset TEXT, metrics TEXT, digest TEXT, created REAL, created_by INTEGER);
CREATE TABLE IF NOT EXISTS federation_peers(id INTEGER PRIMARY KEY, tenant TEXT, name TEXT, endpoint TEXT, pubkey TEXT, created REAL, created_by INTEGER);
CREATE TABLE IF NOT EXISTS federation_imports(id INTEGER PRIMARY KEY, tenant TEXT, peer_id INTEGER, receipt_sha256 TEXT, kind TEXT, verified INTEGER, created REAL);
"""


def _ready(store):
    if getattr(store, "_ext3_ready", False):
        return
    if not getattr(store, "is_pg", False):
        store.db.executescript(SCHEMA)
        store.db.commit()
    store._ext3_ready = True


def _staff(user):
    return user["role"] in ("sponsor", "judge", "admin")


def _int(v, name):
    if type(v) is not int:
        raise ValueError(name + " must be an integer")
    return v


def _scope_where(user, table_alias=""):
    """Staff see their tenant; a hunter sees only their own submissions."""
    p = (table_alias + ".") if table_alias else ""
    if user["role"] == "hunter":
        return f"{p}hunter_id=?", [user["id"]]
    if user["role"] == "admin":
        return "1=1", []
    return f"{p}tenant=?", [user["tenant"]]


# ------------------------------------------------------------------ knowledge graph

def build_graph(store, user):
    cond, arg = _scope_where(user)
    subs = store.db.execute(f"SELECT id,title,vtype,challenge_id,hunter_id,tenant FROM submissions WHERE {cond}",
                            arg).fetchall()
    ch_ids = sorted({s["challenge_id"] for s in subs})
    nodes, edges = {}, []
    for cid in ch_ids:
        ch = store.db.execute("SELECT id,title FROM challenges WHERE id=?", (cid,)).fetchone()
        if ch:
            nodes[f"challenge:{cid}"] = {"id": f"challenge:{cid}", "kind": "challenge", "label": ch["title"]}
    for s in subs:
        nid = f"submission:{s['id']}"
        nodes[nid] = {"id": nid, "kind": "submission", "label": s["title"]}
        edges.append({"from": f"challenge:{s['challenge_id']}", "to": nid, "rel": "has_report"})
        vt = f"vtype:{s['vtype']}"
        nodes.setdefault(vt, {"id": vt, "kind": "vtype", "label": s["vtype"]})
        edges.append({"from": nid, "to": vt, "rel": "typed_as"})
        h = f"hunter:{store.alias(s['hunter_id'])}"
        nodes.setdefault(h, {"id": h, "kind": "researcher", "label": store.alias(s["hunter_id"])})
        edges.append({"from": h, "to": nid, "rel": "submitted"})
    return {"nodes": list(nodes.values()), "edges": edges,
            "counts": {"nodes": len(nodes), "edges": len(edges)}}


# ------------------------------------------------------------------ GET

def get(store, user, path):
    _ready(store)
    if path not in GET_PATHS:
        return None

    if path == "/graph":
        return 200, build_graph(store, user)

    if path == "/threatintel":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        rows = [dict(r) for r in store.db.execute(
            "SELECT * FROM indicators WHERE tenant=? ORDER BY id DESC", (user["tenant"],)).fetchall()]
        chs = store.db.execute("SELECT id,scope FROM challenges WHERE tenant=?", (user["tenant"],)).fetchall()
        subs = store.db.execute("SELECT id,target,endpoint FROM submissions WHERE tenant=?",
                                (user["tenant"],)).fetchall()
        matches = []
        for r in rows:
            v = r["value"].lower()
            hits = []
            for c in chs:
                sc = (c["scope"] or "").lower()
                if sc and (v == sc or v.endswith("." + sc)):
                    hits.append({"type": "challenge", "id": c["id"]})
            for s in subs:
                if v and (v in (s["target"] or "").lower() or v in (s["endpoint"] or "").lower()):
                    hits.append({"type": "submission", "id": s["id"]})
            if hits:
                matches.append({"indicator_id": r["id"], "value": r["value"], "matches": hits})
        return 200, {"indicators": rows, "matches": matches, "feed": "local-only",
                     "note": "no licensed feed is connected; indicators are what you recorded"}

    if path == "/benchmarkhub":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        rows = [dict(r) for r in store.db.execute(
            "SELECT * FROM benchmark_reports WHERE tenant=? ORDER BY id DESC", (user["tenant"],)).fetchall()]
        for r in rows:
            r["metrics"] = json.loads(r["metrics"])
        runs = [dict(r) for r in store.db.execute(
            "SELECT id,dataset,digest,metrics,created FROM bench_runs ORDER BY id DESC LIMIT 30").fetchall()]
        for r in runs:
            r["metrics"] = json.loads(r["metrics"])
        return 200, {"reports": rows, "runs": runs}

    if path == "/federation":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        peers = [dict(r) for r in store.db.execute(
            "SELECT id,name,endpoint,pubkey,created FROM federation_peers WHERE tenant=? ORDER BY id DESC",
            (user["tenant"],)).fetchall()]
        imports = [dict(r) for r in store.db.execute(
            "SELECT * FROM federation_imports WHERE tenant=? ORDER BY id DESC LIMIT 100", (user["tenant"],)).fetchall()]
        return 200, {"peers": peers, "imports": imports}

    return None


# ------------------------------------------------------------------ POST

def post(store, user, path, data):
    _ready(store)
    if path not in POST_PATHS:
        return None

    if path == "/graph/query":
        q = str(data.get("q", "")).strip().lower()
        g = build_graph(store, user)
        if not q:
            return 200, g
        keep = {n["id"] for n in g["nodes"] if q in n["label"].lower() or q in n["kind"]}
        nodes = [n for n in g["nodes"] if n["id"] in keep]
        edges = [e for e in g["edges"] if e["from"] in keep and e["to"] in keep]
        return 200, {"nodes": nodes, "edges": edges, "counts": {"nodes": len(nodes), "edges": len(edges)}}

    if path == "/threatintel":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        kind = str(data.get("kind", "")).strip()
        value = str(data.get("value", "")).strip()
        if kind not in ("domain", "ip", "hash", "url", "cve"):
            raise ValueError("kind must be one of domain, ip, hash, url, cve")
        if not 1 <= len(value) <= 200:
            raise ValueError("value must be 1-200 characters")
        conf = data.get("confidence", 50)
        if type(conf) is not int or not 0 <= conf <= 100:
            raise ValueError("confidence must be an integer 0-100")
        src = str(data.get("source", ""))[:200]
        lic = str(data.get("license", ""))[:200]
        with store.db:
            cur = store.db.execute(
                "INSERT INTO indicators(tenant,kind,value,confidence,source,license,created,created_by) "
                "VALUES(?,?,?,?,?,?,?,?)", (user["tenant"], kind, value, conf, src, lic, time.time(), user["id"]))
            iid = cur.lastrowid
        return 201, {"id": iid, "kind": kind, "value": value, "confidence": conf}

    if path == "/benchmarkhub":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        title = str(data.get("title", "")).strip()[:200]
        if not title:
            raise ValueError("title is required")
        rid = _int(data.get("run_id"), "run_id")
        run = store.db.execute("SELECT * FROM bench_runs WHERE id=?", (rid,)).fetchone()
        if not run:
            raise ValueError("unknown benchmark run")
        with store.db:
            cur = store.db.execute(
                "INSERT INTO benchmark_reports(tenant,title,run_id,dataset,metrics,digest,created,created_by) "
                "VALUES(?,?,?,?,?,?,?,?)",
                (user["tenant"], title, rid, run["dataset"], run["metrics"], run["digest"], time.time(), user["id"]))
            bid = cur.lastrowid
        return 201, {"id": bid, "title": title, "run_id": rid}

    if path == "/benchmarkhub/verify":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        bid = _int(data.get("id"), "id")
        rep = store.db.execute("SELECT * FROM benchmark_reports WHERE id=? AND tenant=?",
                               (bid, user["tenant"])).fetchone()
        if not rep:
            raise ValueError("unknown benchmark report")
        if rep["dataset"] != "frozen-200":
            raise ValueError("only the frozen-200 dataset is re-runnable here")
        from extensions import run_benchmark, _bench_digest
        fresh = run_benchmark()
        stored = json.loads(rep["metrics"])
        reproduced = all(stored.get(k) == fresh.get(k) for k in ("n", "accuracy", "precision", "recall"))
        return 200, {"id": bid, "reproduced": reproduced, "fresh": fresh,
                     "digest_matches": _bench_digest() == rep["digest"]}

    if path == "/federation/peer":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        name = str(data.get("name", "")).strip()[:120]
        endpoint = str(data.get("endpoint", "")).strip()[:200]
        pubkey = str(data.get("pubkey", "")).strip().lower()
        if not name:
            raise ValueError("peer name is required")
        if not re.match(r"https?://", endpoint):
            raise ValueError("endpoint must start with http:// or https://")
        if not re.fullmatch(r"[0-9a-f]{64}", pubkey):
            raise ValueError("pubkey must be 64 hex characters (an Ed25519 public key)")
        with store.db:
            cur = store.db.execute(
                "INSERT INTO federation_peers(tenant,name,endpoint,pubkey,created,created_by) VALUES(?,?,?,?,?,?)",
                (user["tenant"], name, endpoint, pubkey, time.time(), user["id"]))
            pid = cur.lastrowid
        return 201, {"id": pid, "name": name, "pubkey": pubkey}

    if path == "/federation/verify":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        pid = _int(data.get("peer_id"), "peer_id")
        peer = store.db.execute("SELECT * FROM federation_peers WHERE id=? AND tenant=?",
                                (pid, user["tenant"])).fetchone()
        if not peer:
            raise ValueError("unknown federation peer")
        receipt = data.get("receipt")
        if not isinstance(receipt, dict):
            raise ValueError("receipt must be a JSON object")
        ok = bool(app.verify_receipt(receipt, pubkey=peer["pubkey"]))
        sha = str(receipt.get("sha256", ""))[:64]
        kind = str((receipt.get("payload") or {}).get("type", ""))[:40]
        with store.db:
            cur = store.db.execute(
                "INSERT INTO federation_imports(tenant,peer_id,receipt_sha256,kind,verified,created) "
                "VALUES(?,?,?,?,?,?)", (user["tenant"], pid, sha, kind, 1 if ok else 0, time.time()))
            iid = cur.lastrowid
        return 200, {"id": iid, "verified": ok, "peer": peer["name"]}

    if path == "/federation/export":
        if not _staff(user):
            raise PermissionError("sponsor, judge or admin role required")
        ev = store.export(user["tenant"])["events"]
        return 200, {"tenant": user["tenant"], "count": len(ev),
                     "head": ev[-1]["sha256"] if ev else "-", "events": ev}

    return None
