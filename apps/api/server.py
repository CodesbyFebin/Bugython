#!/usr/bin/env python3
"""Bugython Ultimate 4.0 MAX PRO - web server.

Serves the built React SPA (apps/web/dist) and the JSON API on one origin.
`python3 server.py add-judge EMAIL SPONSOR_EMAIL` provisions a judge.
"""
import getpass, os, sys, threading
from http.server import ThreadingHTTPServer
import re
import protocol, app, extensions, extensions2, extensions3, extensions4, authx, emailverify, oidc, hacksandbox, sandbox_bridge, execution_authorization, workloads, execution_admission, checkpoints, notebooks, blackboard, agentgit

LOCK = threading.Lock()
HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "..", "web", "dist")
MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".json": "application/json", ".webmanifest": "application/manifest+json; charset=utf-8",
        ".webp": "image/webp", ".png": "image/png", ".ico": "image/x-icon"}


def rows(sql, *a):
    return [dict(r) for r in app.STORE.db.execute(sql, a)]


class Web(app.Handler):
    timeout = 15

    # ---- static SPA (only files inside DIST) ----
    def serve_static(self, path):
        rel = path.lstrip("/") or "index.html"
        if rel.startswith("assets/") or rel in ("index.html", "manifest.webmanifest") or rel.endswith((".svg", ".webp", ".png", ".ico")):
            full = os.path.realpath(os.path.join(DIST, rel))
            if not full.startswith(os.path.realpath(DIST) + os.sep) or not os.path.isfile(full):
                return False
            with open(full, "rb") as f:
                b = f.read()
            self.send_response(200)
            self.send_header("Content-Type", MIME.get(os.path.splitext(full)[1], "application/octet-stream"))
            self.send_header("Content-Length", str(len(b)))
            app.add_security_headers(self, cache="no-cache")
            self.end_headers()
            self.wfile.write(b)
            return True
        return False

    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/":
            if self.serve_static("index.html"):
                return
            return self.send_json(404, {"error": "frontend not built: run scripts/build_web.sh"})
        if not p.startswith("/api/") and self.serve_static(p):
            return
        with LOCK:
            if p == "/pubkey":
                return self.send_json(200, {"active": app.public_hex(), "keys": [
                    {"pub": k["pub"], "revoked": k["revoked"]} for k in app.keys.load(app.KEY_PATH)["keys"].values()]})
            if p == "/leaderboard":
                return self.send_json(200, [dict(r, email=app.STORE.alias(rows("SELECT id FROM users WHERE email=?", r["email"])[0]["id"]))
                                            for r in app.STORE.leaderboard() if r["validated"]])
            if p == "/benchmarklab":
                return self.send_json(*protocol.benchmarklab(app.STORE))
            if p == "/health":
                return super().do_GET()
            if p in oidc.PUBLIC_GET:
                try:
                    return self.send_json(*oidc.get(app.STORE, None, p))
                except ValueError as e:
                    return self.send_json(400, {"error": str(e)})
            u = self.auth()
            if not u:
                return self.send_json(401, {"error": "authentication required"})
            if p == "/exec/runtime":                       # Read-only project-scoped status, never submission
                try:
                    return self.send_json(*sandbox_bridge.get(app.STORE, u, "/execution-center"))
                except PermissionError as e:
                    return self.send_json(403, {"error": str(e)})
            if p.startswith("/exec/"):                     # Local historical records only
                return self.send_json(*hacksandbox.historical_get(p, u))
            if p.startswith("/workloads"):                 # RC24 pinned educational workload catalog
                return self.send_json(*workloads.dispatch("GET", p, u))
            if p.startswith("/execution-admission"):        # RC25 single-use leased admission
                return self.send_json(*execution_admission.dispatch("GET", p, u))
            if p.startswith("/checkpoints"):                # RC25/RC27 signed rollback-detection checkpoints
                return self.send_json(*checkpoints.dispatch("GET", p, u))
            if p.startswith(("/receipts", "/identity/", "/scope/", "/mcp/", "/imports/", "/asi/", "/guardian/", "/retests", "/escrows", "/credentials", "/sandbox/", "/benchmarklab/", "/models/", "/secrets/", "/deployment")) or p.startswith("/compliance/pack"):
                from urllib.parse import parse_qs
                qs = {k: v[0] for k, v in parse_qs(self.path.split("?", 1)[1]).items()} if "?" in self.path else {}
                return self.send_json(*protocol.dispatch("GET", p, u, qs))
            if p.startswith("/notebooks"):                  # RC28 educational notebooks (simulated kernel)
                return self.send_json(*notebooks.dispatch("GET", p, u))
            if p == "/agentgit/status":
                return self.send_json(200, {"enabled":agentgit.enabled(),"mode":"local-only","remoteExecution":False})
            if p.startswith("/agentgit/"):
                from urllib.parse import parse_qs
                query = {k:v[0] for k,v in parse_qs(self.path.split("?",1)[1]).items()} if "?" in self.path else {}
                return self.send_json(*agentgit.dispatch("GET", p, u, query))
            if p.startswith("/blackboard/"):
                return self.send_json(*blackboard.dispatch("GET", p, u))
            if p == "/me":
                return self.send_json(200, {"id": u["id"], "email": u["email"], "role": u["role"], "tenant": u["tenant"],
                                            "email_verified": emailverify.is_verified(app.STORE, u["id"])})
            if p == "/challenges":
                where, arg = {"hunter": ("status='live' AND deadline>?", app.time.time()),
                              "admin": ("?", 1)}.get(u["role"], ("tenant=?", u["tenant"]))
                out = rows(f"SELECT id,title,track,scope,pool_inr,deadline,status,tenant FROM challenges WHERE {where} ORDER BY deadline DESC", arg)
                for c in out:
                    ch = app.STORE.db.execute("SELECT * FROM challenges WHERE id=?", (c["id"],)).fetchone()
                    c["authorized"] = bool(app.STORE.authorized(ch))
                    if u["role"] == "hunter":
                        c["joined"] = bool(app.STORE.db.execute("SELECT 1 FROM joins WHERE user_id=? AND challenge_id=?", (u["id"], c["id"])).fetchone())
                return self.send_json(200, out)
            if p == "/submissions":
                col, val = {"hunter": ("hunter_id", u["id"]), "admin": ("1", 1)}.get(u["role"], ("tenant", u["tenant"]))
                out = rows(f"SELECT * FROM submissions WHERE {col}=? ORDER BY id DESC", val)
                if u["role"] in ("judge", "admin"):
                    for s in out:
                        s["duplicates"] = [d["submission_id"] for d in app.STORE.duplicate_candidates(
                            s["challenge_id"], s["title"], s["vtype"], s["endpoint"]) if d["submission_id"] < s["id"]]
                for s in out:
                    d = rows("SELECT receipt FROM decisions WHERE submission_id=?", s["id"])
                    s["decision_receipt"] = d[0]["receipt"] if d else None
                    fix = app.STORE.find("remediation", s["id"]); test = app.STORE.find("regression", s["id"])
                    done = fix and test and test["payload"]["remediation_sha256"] == fix["sha256"]
                    s["fix"] = None if not fix else ("passed" if test["payload"]["passed"] else "failed") if done else "awaiting retest"
                return self.send_json(200, out)
            if p == "/stats":
                # real counts from the database, scoped to the caller
                if u["role"] == "admin":
                    subs = rows("SELECT status, COUNT(*) n FROM submissions GROUP BY status")
                    led = rows("SELECT COALESCE(SUM(amount_inr),0) amt, COALESCE(SUM(points),0) pts, COUNT(*) n "
                               "FROM ledger l JOIN submissions s ON s.id=l.submission_id")
                else:
                    cond, arg = ("hunter_id=?", [u["id"]]) if u["role"] == "hunter" else ("tenant=?", [u["tenant"]])
                    subs = rows(f"SELECT status, COUNT(*) n FROM submissions WHERE {cond} GROUP BY status", *arg)
                    led = rows(f"SELECT COALESCE(SUM(amount_inr),0) amt, COALESCE(SUM(points),0) pts, COUNT(*) n "
                               f"FROM ledger l JOIN submissions s ON s.id=l.submission_id WHERE s.{cond}", *arg)
                by = {r["status"]: r["n"] for r in subs}
                if u["role"] == "hunter":
                    ch = rows("SELECT COUNT(*) n FROM challenges WHERE status='live' AND deadline>?", app.time.time())[0]["n"]
                else:
                    ch = rows(f"SELECT COUNT(*) n FROM challenges WHERE {'1=1' if u['role']=='admin' else 'tenant=?'}", *( [] if u["role"] == "admin" else [u["tenant"]]))[0]["n"]
                return self.send_json(200, {"submissions": by, "total_submissions": sum(by.values()),
                                            "challenges": ch, "ledger_total_inr": led[0]["amt"], "ledger_points": led[0]["pts"],
                                            "ledger_entries": led[0]["n"]})
            if p == "/ledger":
                if u["role"] == "hunter":
                    out = rows("SELECT l.id,l.submission_id,l.points,l.amount_inr,l.created,s.title FROM ledger l JOIN submissions s ON s.id=l.submission_id WHERE l.hunter_id=? ORDER BY l.id DESC", u["id"])
                elif u["role"] == "admin":
                    out = rows("SELECT l.id,l.submission_id,l.points,l.amount_inr,l.created,s.title FROM ledger l JOIN submissions s ON s.id=l.submission_id ORDER BY l.id DESC")
                else:
                    out = rows("SELECT l.id,l.submission_id,l.points,l.amount_inr,l.created,s.title FROM ledger l JOIN submissions s ON s.id=l.submission_id WHERE s.tenant=? ORDER BY l.id DESC", u["tenant"])
                return self.send_json(200, out)
            if p == "/audit":
                if u["role"] != "admin":
                    return self.send_json(403, {"error": "admin role required"})
                return self.send_json(200, rows("SELECT id,actor,action,detail,created FROM audit ORDER BY id DESC LIMIT 200"))
            if p == "/events":
                if u["role"] not in ("sponsor", "judge", "admin"):
                    return self.send_json(403, {"error": "tenant event log is sponsor/judge/admin only"})
                tenant = u["tenant"] if u["role"] != "admin" else (u["tenant"] or u["email"])
                limit = None
                if "?" in self.path:
                    from urllib.parse import parse_qs
                    q = parse_qs(self.path.split("?", 1)[1])
                    if "limit" in q:
                        try: limit = int(q["limit"][0])
                        except ValueError: return self.send_json(400, {"error": "limit must be an integer"})
                        if not 0 < limit <= 1000: return self.send_json(400, {"error": "limit must be 1-1000"})
                count, head = app.STORE.event_head(tenant)
                if limit:                                   # bounded response: last N only
                    return self.send_json(200, {"count": count, "head": head,
                                                "events": app.STORE.last_events(tenant, limit), "limit": limit})
                return self.send_json(200, {"count": count, "head": head,
                                            "events": app.STORE.export(tenant)["events"]})
            for ext in (extensions, extensions2, extensions3, extensions4, authx, emailverify, oidc, sandbox_bridge, execution_authorization):
                if p in ext.GET_PATHS:
                    try:
                        return self.send_json(*ext.get(app.STORE, u, p))
                    except PermissionError as e:
                        return self.send_json(403, {"error": str(e)})
                    except ValueError as e:
                        return self.send_json(400, {"error": str(e)})
            return self.send_json(404, {"error": "not found"})
        return self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if int(self.headers.get("Content-Length") or 0) > 65536:
            return self.send_json(413, {"error": "request too large"})
        p = self.path.split("?")[0]
        if p.startswith("/agentgit/"):
            with LOCK:
                try:
                    user = self.auth()
                    if not user:
                        return self.send_json(401, {"error": "authentication required"})
                    data = self.body()
                    if not isinstance(data, dict):
                        raise ValueError("JSON object required")
                    return self.send_json(*agentgit.dispatch("POST",p,user,data))
                except ValueError as e:
                    return self.send_json(400, {"error":str(e)})
        if p.startswith("/blackboard/"):
            with LOCK:
                try:
                    user = self.auth()
                    if not user:
                        return self.send_json(401, {"error": "authentication required"})
                    data = self.body()
                    if not isinstance(data, dict):
                        raise ValueError("JSON object required")
                    return self.send_json(*blackboard.dispatch("POST", p, user, data))
                except ValueError as e:
                    return self.send_json(400, {"error": str(e)})
        if p.startswith("/notebooks"):                      # RC28 educational notebooks (simulated kernel)
            with LOCK:
                try:
                    data = self.body()
                    user = self.auth()
                    if not user:
                        return self.send_json(401, {"error": "authentication required"})
                    return self.send_json(*notebooks.dispatch("POST", p, user, data))
                except ValueError as e:
                    return self.send_json(400, {"error": str(e)})
        if p.startswith("/checkpoints"):                    # RC25/RC27 signed rollback-detection checkpoints
            with LOCK:
                try:
                    data = self.body()
                    user = self.auth()
                    if not user:
                        return self.send_json(401, {"error": "authentication required"})
                    return self.send_json(*checkpoints.dispatch("POST", p, user, data))
                except ValueError as e:
                    return self.send_json(400, {"error": str(e)})
        if p.startswith(("/receipts", "/identity/", "/scope/", "/mcp/", "/imports/", "/asi/", "/guardian/", "/retests", "/escrows", "/credentials", "/sandbox/", "/benchmarklab/", "/models/", "/secrets/", "/deployment")):
            with LOCK:
                try:
                    data = self.body()
                    user = self.auth()
                    if not user:
                        return self.send_json(401, {"error": "authentication required"})
                    return self.send_json(*protocol.dispatch("POST", p, user, data))
                except ValueError as e:
                    return self.send_json(400, {"error": str(e)})
        if p.startswith("/execution-admission"):            # RC25 single-use leased admission
            with LOCK:
                try:
                    data = self.body()
                    user = self.auth()
                    if not user:
                        return self.send_json(401, {"error": "authentication required"})
                    return self.send_json(*execution_admission.dispatch("POST", p, user, data))
                except ValueError as e:
                    return self.send_json(400, {"error": str(e)})
        if p.startswith("/exec/"):
            # HARD DENIAL: no legacy remote mutation dispatch at the HTTP boundary.
            # Only local historical signature verification is retained.
            with LOCK:
                user = self.auth()
                if not user:
                    return self.send_json(401, {"error": "authentication required"})
                match = re.fullmatch(r"/exec/jobs/([0-9]{1,18})/verify", p)
                if match:
                    return self.send_json(*hacksandbox.verify_historical(user, int(match.group(1))))
                return self.send_json(403, {"error": "Execution disabled: no runtime admission is available",
                                           "executionEnabled": False})
        for ext in (extensions, extensions2, extensions3, extensions4, authx, emailverify, oidc, sandbox_bridge, execution_authorization):
            if p in ext.POST_PATHS:
                with LOCK:
                    if not app.rate_ok(self.client_address[0] + p, 10 if p in execution_authorization.POST_PATHS else 60):
                        return self.send_json(429, {"error": "rate limited"})
                    try:
                        data = self.body()
                        user = self.auth()
                        if not user and p not in getattr(ext, "PUBLIC_POST", ()):
                            return self.send_json(401, {"error": "authentication required"})
                        status, obj = ext.post(app.STORE, user, p, data)
                        return self.send_json(status, obj)
                    except PermissionError as e:
                        return self.send_json(403, {"error": str(e)})
                    except ValueError as e:
                        return self.send_json(400, {"error": str(e)})
                    except Exception:
                        return self.send_json(400, {"error": "invalid request"})
        with LOCK:
            super().do_POST()


if __name__ == "__main__":
    app.STORE = app.Store()
    if sys.argv[1:2] == ["add-sponsor"]:
        app.STORE.create_user(sys.argv[2], getpass.getpass(), "sponsor"); sys.exit()
    if sys.argv[1:2] == ["add-judge"]:
        app.STORE.create_user(sys.argv[2], getpass.getpass(), "judge", sys.argv[3].lower()); sys.exit()
    cmd, arg = (sys.argv[1:3] + ["", ""])[:2]
    if cmd == "approve": app.STORE.approve(arg); sys.exit()
    if cmd == "rotate-key": print(app.rotate_key()); sys.exit()
    if cmd == "revoke-key": app.revoke_key(arg); sys.exit()
    if cmd == "export": print(app.json.dumps(app.STORE.export(arg))); sys.exit()
    if cmd == "backup":
        import backup as bk
        if str(app.DB_PATH).startswith("postgres"):
            out = bk.backup_postgres(app.DB_PATH, app.KEY_PATH, arg)
        else:
            out = bk.backup_sqlite(app.DB_PATH, app.KEY_PATH, arg, os.environ.get("BUGYTHON_BACKUP_PASS") or os.environ.get("BUGBOUNTYTHON_BACKUP_PASS", ""))
        print(json.dumps(out, indent=1)); sys.exit()
    if cmd == "checkpoint":
        ev = app.STORE.export(arg)["events"]; print(len(ev), ev[-1]["sha256"] if ev else "-"); sys.exit()
    host = os.environ.get("HOST", "127.0.0.1")
    if host != "127.0.0.1" and not (os.environ.get("BUGYTHON_KEY_PASS") or os.environ.get("BUGBOUNTYTHON_KEY_PASS")):
        sys.exit("set BUGYTHON_KEY_PASS before exposing the server")
    app.public_hex()
    print(f"http://{host}:8787")
    ThreadingHTTPServer((host, 8787), Web).serve_forever()
