#!/usr/bin/env python3
"""Real cross-repository qualification: Bugython <-> HackaSandbox Sovereign OS.

Starts the actual HackaSandbox control service (node sovereign/server.mjs, needs
Node >= 22.5 for node:sqlite) and the Bugython API, then runs the whole execution
lifecycle: discovery, authorized job, worker claim/heartbeat/finish with artifacts,
judge approval, evidence export, OSRP receipt verification, tamper detection,
cancellation, crash recovery (server killed and restarted on the same data dir),
runtime unreachable and unconfigured (fail closed), tenant isolation.

Needs:  BUGYTHON_NODE24 (or NODE24) = path to a node >= 22.5 binary
        HACKASANDBOX_DIR = path to the HackaSandbox checkout (sovereign/server.mjs)
Skips cleanly (exit 0) when either is missing.

Usage: python3 tests/hsx_integration.py
"""
import json, os, socket, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request as u
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "apps", "api"))
os.environ.setdefault("BUGYTHON_KEY_PASS", "hsx-test-pass")

import app, server  # noqa: E402

PW = "pw123456"
M = dict(av="N", ac="L", pr="N", ui="N", s="U", c="H", i="H", a="H")
checks = []


def check(name, ok, note=""):
    checks.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (" — " + str(note) if note and not ok else ""))


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def node24():
    for c in (os.environ.get("BUGYTHON_NODE24"), os.environ.get("NODE24"), "/tmp/node24/bin/node", "/usr/local/bin/node"):
        if c and os.path.exists(c):
            try:
                v = subprocess.run([c, "-e", "console.log(process.versions.node)"], capture_output=True, text=True, timeout=20).stdout.strip()
                if tuple(int(x) for x in v.split(".")[:2]) >= (22, 5):
                    return c
            except Exception:
                pass
    return None


def hsx_dir():
    for c in (os.environ.get("HACKASANDBOX_DIR"), "/scratch/work/hsx/HackAsandboX-main",
              os.path.join(ROOT, "..", "HackAsandboX")):
        if c and os.path.exists(os.path.join(c, "sovereign", "server.mjs")):
            return os.path.abspath(c)
    return None


def req(url, body=None, token=None, timeout=20):
    r = u.Request(url, None if body is None else json.dumps(body).encode(),
                  {"Authorization": "Bearer " + token} if token else {})
    if body is not None:
        r.add_header("Content-Type", "application/json")
    try:
        with u.urlopen(r, timeout=timeout) as x:
            raw = x.read()
            return x.status, (json.loads(raw) if raw else {})
    except u.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"raw": raw[:100].decode("utf-8", "replace")}


def main():
    node, hsx = node24(), hsx_dir()
    if not node or not hsx:
        print("SKIP: needs Node >= 22.5 (BUGYTHON_NODE24) and a HackaSandbox checkout (HACKASANDBOX_DIR)")
        return 0
    print("node:", node, "| hackasandbox:", hsx)

    op_token = "op-" + "a" * 40
    wk_token = "wk-" + "b" * 40
    hsx_port = free_port()
    hsx_data = os.path.join(tempfile.mkdtemp(), "data")
    env = dict(os.environ, SOVEREIGN_PORT=str(hsx_port), SOVEREIGN_DATA=hsx_data,
               SOVEREIGN_OPERATOR_TOKEN=op_token, SOVEREIGN_WORKER_TOKEN=wk_token)

    def start_hsx():
        p = subprocess.Popen([node, "server.mjs"], cwd=os.path.join(hsx, "sovereign"), env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        for _ in range(80):
            try:
                if req("http://127.0.0.1:%d/health" % hsx_port)[0] == 200:
                    return p
            except Exception:
                time.sleep(0.25)
        raise RuntimeError("HackaSandbox did not start: " + (p.stdout.read(400).decode(errors="replace") if p.stdout else ""))

    proc = start_hsx()
    base_hsx = "http://127.0.0.1:%d" % hsx_port

    # ---- Bugython server
    d = tempfile.mkdtemp()
    app.KEY_PATH = os.path.join(d, "k")
    app.RATE.clear()
    app.STORE = s = app.Store(os.path.join(d, "db.sqlite"))
    s.create_user("sp@x.io", PW, "sponsor")
    s.create_user("j@x.io", PW, "judge", "sp@x.io")
    s.create_user("h@x.io", PW, "hunter")
    s.create_user("o@x.io", PW, "sponsor")            # another tenant
    sp = s.user_for_token(s.login("sp@x.io", PW))
    j = s.user_for_token(s.login("j@x.io", PW))
    h = s.user_for_token(s.login("h@x.io", PW))
    s.create_challenge(sp, "CH1", "HSX qualification sprint", "Web", "lab.test", 1000)
    s.approve("CH1")
    s.join(h, "CH1")
    sub = s.submit(h, "CH1", "Reflected XSS in the search parameter", "XSS", "/q", "lab.test", M)
    s.create_challenge(sp, "CH2", "Not authorized yet", "Web", "lab.test", 1000)   # stays pending

    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Web)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_port
    tok = {"sp": s.login("sp@x.io", PW), "j": s.login("j@x.io", PW), "h": s.login("h@x.io", PW),
           "o": s.login("o@x.io", PW)}

    def bq(path, body=None, who="j"):
        return req(base + path, body, tok[who])

    # ---- fail closed: not configured
    os.environ.pop("BUGYTHON_HSX_TOKEN", None)
    st, out = bq("/exec/runtime")
    check("unconfigured: /exec/runtime says configured false", st == 200 and out["configured"] is False)
    st, _ = bq("/exec/jobs", {"challenge_id": "CH1", "repository": "CodesbyFebin/Bugython", "commit": "c" * 40})
    check("unconfigured: creating a job is refused (503)", st == 503)

    os.environ["BUGYTHON_HSX_URL"] = base_hsx
    os.environ["BUGYTHON_HSX_TOKEN"] = op_token

    # ---- discovery + pinned runtime identity
    st, rt = bq("/exec/runtime")
    check("discovery: HackaSandbox is reachable and reports the v1 schema",
          st == 200 and rt.get("reachable") and rt["runtime"]["schema"] == "hackasandbox.sovereign.v1", rt)
    fp = rt["runtime"]["public_key_sha256"]
    check("discovery: the runtime identity (Ed25519 public key) is pinned", bool(fp) and rt["pinned"]["public_key_sha256"] == fp)

    # ---- authorization: fail closed
    st, out = bq("/exec/jobs", {"challenge_id": "CH2", "repository": "CodesbyFebin/Bugython", "commit": "c" * 40})
    check("authorization: a challenge without an authorization receipt is refused (403)", st == 403, (st, out))
    st, out = bq("/exec/jobs", {"challenge_id": "CH1", "repository": "CodesbyFebin/Bugython", "commit": "abc"})
    check("validation: a short commit is rejected", st == 400)
    st, out = bq("/exec/jobs", {"challenge_id": "CH1", "repository": "CodesbyFebin/Bugython", "commit": "c" * 40}, "h")
    check("roles: a hunter cannot create an execution job", st == 403)

    # ---- create the authorized job
    st, job = bq("/exec/jobs", {"challenge_id": "CH1", "submission_id": sub["id"], "repository": "CodesbyFebin/Bugython",
                                "commit": "c" * 40, "module": "security", "capabilities": ["read", "test", "local-security-check"],
                                "budgetSeconds": 120})
    check("job created on the real HackaSandbox (state queued)", st == 201 and job["state"] == "queued" and job["task_id"], job)
    jid, tid = job["id"], job["task_id"]

    # ---- tenant isolation
    st, out = bq("/exec/jobs/%d" % jid, who="o")
    check("tenant isolation: another tenant cannot read the job", st == 403)
    st, out = bq("/exec/jobs", who="o")
    check("tenant isolation: another tenant's job list is empty", st == 200 and out["jobs"] == [])

    # ---- the worker (HackaSandbox side) claims, heartbeats and finishes with artifacts
    st, claimed = req(base_hsx + "/v1/worker/claim", {"modules": ["security"], "modes": ["test"]}, wk_token)
    check("worker: HackaSandbox hands the task to the worker with a lease",
          st == 200 and claimed.get("id") == tid and claimed.get("lease"), (st, claimed))
    lease = claimed["lease"]
    st, _ = req(base_hsx + "/v1/worker/tasks/%s/heartbeat" % tid, {"lease": lease}, wk_token)
    check("worker: heartbeat accepted", st == 200)
    st, fin = req(base_hsx + "/v1/worker/tasks/%s/finish" % tid,
                  {"lease": lease, "outcome": "succeeded",
                   "artifacts": [{"name": "report.txt", "content": "defensive check: fixed"}]}, wk_token)
    check("worker: finish records signed evidence (awaiting_approval)",
          st == 200 and fin["state"] == "awaiting_approval" and fin["receipt"]["manifest"]["schema"] == "hackasandbox.evidence.v1")

    st, live = bq("/exec/jobs/%d" % jid)
    check("bugython sees the evidence state and manifest digest",
          st == 200 and live["state"] == "awaiting_approval" and live["manifest_digest"], live.get("state"))

    # ---- approval: judge only
    st, _ = bq("/exec/jobs/%d/approve" % jid, {"decision": "approve"}, "h")
    check("roles: a hunter cannot approve execution evidence", st == 403)
    st, ap = bq("/exec/jobs/%d/approve" % jid, {"decision": "approve"})
    check("judge approval moves the task to approved", st == 200 and ap["state"] == "approved", ap.get("state"))

    # ---- export + verify
    st, ex = bq("/exec/jobs/%d/export" % jid, {})
    check("export: evidence exported and verified against the pinned key", st == 200 and ex.get("evidence_verified") is True, ex)
    receipt = ex["osrp_receipt"]
    check("OSRP: the execution receipt carries the OSRP signature", bool(receipt and receipt["signature"] and receipt["sha256"]))
    check("OSRP: the receipt binds tenant, scope, policy digest, runtime, artifacts",
          receipt["payload"]["tenant"] == "sp@x.io" and receipt["payload"]["policy_digest"]
          and receipt["payload"]["runtime"]["public_key_sha256"] == fp and receipt["payload"]["artifacts"])
    check("OSRP: the receipt verifies with the Bugython key", app.verify_receipt(receipt))
    st, v = bq("/exec/jobs/%d/verify" % jid, {})
    check("re-verification passes", st == 200 and v["verified"] is True, v)

    # ---- tamper detection
    row = s.db.execute("SELECT osrp_receipt FROM hsx_jobs WHERE id=?", (jid,)).fetchone()
    bad = json.loads(row[0]); bad["payload"]["outcome"] = "tampered"
    s.db.execute("UPDATE hsx_jobs SET osrp_receipt=? WHERE id=?", (json.dumps(bad), jid)); s.db.commit()
    st, v = bq("/exec/jobs/%d/verify" % jid, {})
    check("tamper: an edited receipt no longer verifies", st == 200 and v["verified"] is False and v["problems"], v)
    s.db.execute("UPDATE hsx_jobs SET osrp_receipt=? WHERE id=?", (row[0], jid)); s.db.commit()

    # ---- cancellation
    st, job2 = bq("/exec/jobs", {"challenge_id": "CH1", "repository": "CodesbyFebin/Bugython", "commit": "d" * 40,
                                 "capabilities": ["read"], "budgetSeconds": 60})
    st, c = bq("/exec/jobs/%d/cancel" % job2["id"], {})
    check("cancel: a queued job is cancelled", st == 200 and c["state"] == "cancelled", c.get("state"))

    # ---- crash recovery: kill HackaSandbox, restart on the same data dir
    proc.terminate(); proc.wait(timeout=10)
    st, rt2 = bq("/exec/runtime")
    check("runtime unreachable: /exec/runtime reports it instead of failing", st == 200 and rt2["reachable"] is False)
    st, _ = bq("/exec/jobs", {"challenge_id": "CH1", "repository": "CodesbyFebin/Bugython", "commit": "e" * 40})
    check("runtime unreachable: creating a job is refused (503)", st == 503)
    proc = start_hsx()
    st, live2 = bq("/exec/jobs/%d" % jid)
    check("crash recovery: the job and its evidence survive a HackaSandbox restart",
          st == 200 and live2["state"] == "completed" and live2["manifest_digest"], live2.get("state"))
    st, v = bq("/exec/jobs/%d/verify" % jid, {})
    check("crash recovery: the evidence still verifies after the restart", v["verified"] is True)

    proc.terminate(); proc.wait(timeout=10)
    srv.shutdown()
    failed = [c for c in checks if not c[1]]
    print("\n%d/%d HackaSandbox integration checks passed" % (len(checks) - len(failed), len(checks)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
