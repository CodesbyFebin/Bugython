#!/usr/bin/env python3
"""Performance benchmark — measures real numbers on this machine and writes docs/PERFORMANCE.md.

Sections: API latency (p50/p95/p99), receipt signing, offline verification,
database throughput, concurrent users, backup throughput, restore time, browser
load (if playwright is available), peak memory.

Usage: python3 tests/perf_benchmark.py
"""
import json, os, platform, resource, sqlite3, sys, tempfile, threading, time
import urllib.request as u
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "apps", "api"))
os.environ.setdefault("BUGYTHON_KEY_PASS", "perf-test-pass")

import app, server, backup  # noqa: E402

PW = "pw123456"
M = dict(av="N", ac="L", pr="N", ui="N", s="U", c="H", i="H", a="H")
RES = {}


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round((p / 100.0) * (len(xs) - 1))))]


def stats(xs):
    return {"n": len(xs), "p50_ms": round(pct(xs, 50), 3), "p95_ms": round(pct(xs, 95), 3),
            "p99_ms": round(pct(xs, 99), 3), "mean_ms": round(sum(xs) / len(xs), 3)}


def req(base, path, body=None, token=None, timeout=30):
    r = u.Request(base + path, None if body is None else json.dumps(body).encode(),
                  {"Authorization": "Bearer " + token} if token else {})
    with u.urlopen(r, timeout=timeout) as x:
        return json.loads(x.read())


def main():
    d = tempfile.mkdtemp()
    app.KEY_PATH = os.path.join(d, "k")
    app.RATE.clear()
    s = app.STORE = app.Store(os.path.join(d, "db.sqlite"))
    for e, r in (("sp@x.io", "sponsor"), ("h@x.io", "hunter")):
        s.create_user(e, PW, r)
    s.create_user("j@x.io", PW, "judge", "sp@x.io")
    sp = s.login("sp@x.io", PW); h = s.login("h@x.io", PW); j = s.login("j@x.io", PW)
    s.create_challenge(s.user_for_token(sp), "P1", "Perf sprint", "Web", "lab.test", 1000000)
    s.approve("P1")
    s.join(s.user_for_token(h), "P1")
    for i in range(50):                       # some data for the list endpoints
        s.submit(s.user_for_token(h), "P1", "Reflected XSS in the search parameter %d" % i, "XSS",
                 "/q%d" % i, "lab.test", M)

    app.rate_ok = lambda *a, **k: True          # the benchmark measures latency, not the rate limiter

    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Web)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_port

    # ---- API latency
    api = {}
    for name, path, body, tok, n in (
            ("GET /health", "/health", None, None, 200),
            ("GET /challenges", "/challenges", None, h, 100),
            ("GET /submissions", "/submissions", None, j, 50),
            ("GET /leaderboard", "/leaderboard", None, None, 100),
            ("GET /events", "/events", None, sp, 50),
            ("POST /submit", "/submit", dict(cid="P1", title="Another XSS in the search parameter", vtype="XSS",
                                             endpoint="/q", target="lab.test", metrics=M), h, 30),
            ("POST /verify", "/verify", None, None, 50)):
        if path == "/verify":
            r = s.submit(s.user_for_token(h), "P1", "Reflected XSS in the search parameter", "XSS", "/qv", "lab.test", M)
            body = {"receipt": r["receipt"]}
        xs = []
        for _ in range(n):
            t0 = time.perf_counter(); req(base, path, body, tok); xs.append((time.perf_counter() - t0) * 1000)
        api[name] = stats(xs)
    RES["api_latency"] = api

    # ---- receipt signing (app.sign) + verification
    payload = {"type": "authorization", "challenge": "X", "tenant": "sp@x.io", "scope": "lab.test", "deadline": 1}
    xs = []
    for _ in range(300):
        t0 = time.perf_counter(); app.sign(dict(payload)); xs.append((time.perf_counter() - t0) * 1000)
    RES["receipt_sign"] = stats(xs)

    ev = s.export("sp@x.io")["events"]
    xs = []
    for _ in range(300):
        t0 = time.perf_counter(); app.verify_receipt(ev[0]); xs.append((time.perf_counter() - t0) * 1000)
    RES["receipt_verify"] = stats(xs)

    xs = []
    for _ in range(30):
        t0 = time.perf_counter(); app.verify_events(ev, None, len(ev), ev[-1]["sha256"]); xs.append((time.perf_counter() - t0) * 1000)
    RES["verify_chain"] = dict(stats(xs), events=len(ev))

    # ---- database throughput (audit rows)
    n = 2000
    t0 = time.perf_counter()
    with s.db:
        for i in range(n):
            s.db.execute("INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)", ("perf", "row", str(i), time.time()))
    dt = time.perf_counter() - t0
    RES["db_insert"] = {"rows": n, "seconds": round(dt, 3), "rows_per_s": round(n / dt)}

    # ---- concurrent users: 10 threads x 40 requests
    def worker(out):
        for _ in range(40):
            t0 = time.perf_counter(); req(base, "/challenges", None, h); out.append((time.perf_counter() - t0) * 1000)

    outs = [[] for _ in range(10)]
    t0 = time.perf_counter()
    ths = [threading.Thread(target=worker, args=(o,)) for o in outs]
    [t.start() for t in ths]; [t.join() for t in ths]
    total = time.perf_counter() - t0
    allx = [x for o in outs for x in o]
    RES["concurrent"] = {"threads": 10, "requests": len(allx), "seconds": round(total, 2),
                         "req_per_s": round(len(allx) / total), **stats(allx)}

    # ---- backup throughput + restore
    size = os.path.getsize(os.path.join(d, "db.sqlite"))
    bak = os.path.join(d, "b.bbk")
    t0 = time.perf_counter(); backup.backup_sqlite(os.path.join(d, "db.sqlite"), app.KEY_PATH, bak, "perf backup passphrase")
    bsec = time.perf_counter() - t0
    RES["backup"] = {"db_mb": round(size / 1e6, 2), "seconds": round(bsec, 3), "mb_per_s": round(size / 1e6 / bsec, 2)}
    t0 = time.perf_counter()
    rep = backup.restore_sqlite(bak, os.path.join(d, "r.db"), os.path.join(d, "r.key"), "perf backup passphrase",
                                expect=("sp@x.io", len(ev), ev[-1]["sha256"]))
    rsec = time.perf_counter() - t0
    RES["restore"] = {"seconds": round(rsec, 3), "events": rep["events"]["sp@x.io"][0]}

    # ---- browser load (optional)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path="/usr/local/bin/chromium", args=["--no-sandbox"]) \
                if os.path.exists("/usr/local/bin/chromium") else p.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            t0 = time.perf_counter(); pg.goto(base + "/")
            try:
                pg.wait_for_selector("input[type=email]", timeout=8000)
            except Exception as e:                       # noqa: BLE001
                print("browser debug:", repr(pg.inner_text("body")[:200]), file=sys.stderr)
                raise
            cold = (time.perf_counter() - t0) * 1000
            pg.fill("input[type=email]", "h@x.io"); pg.fill("input[type=password]", PW)
            pg.get_by_role("button", name="Sign in").click(); pg.wait_for_selector(".sidebar")
            dash = (time.perf_counter() - t0) * 1000
            t0 = time.perf_counter(); pg.reload(); pg.wait_for_selector(".sidebar")   # signed in -> dashboard
            warm = (time.perf_counter() - t0) * 1000
            RES["browser"] = {"cold_login_page_ms": round(cold), "login_to_dashboard_ms": round(dash),
                              "warm_dashboard_reload_ms": round(warm)}
            b.close()
    except Exception as e:                      # noqa: BLE001
        RES["browser"] = {"skipped": str(e)[:120]}

    RES["env"] = {"python": platform.python_version(), "platform": platform.platform(),
                  "sqlite": sqlite3.sqlite_version, "cpu_count": os.cpu_count(),
                  "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)}
    srv.shutdown()

    print(json.dumps(RES, indent=1))
    write_doc(RES)
    return 0


def write_doc(r):
    L = ["# Performance benchmark", "",
         "Measured by `tests/perf_benchmark.py` on this machine — numbers are real, not targets.", "",
         "Environment: Python %s · %s · SQLite %s · %s CPUs · peak RSS %s MB" % (
             r["env"]["python"], r["env"]["platform"], r["env"]["sqlite"], r["env"]["cpu_count"], r["env"]["peak_rss_mb"]),
         "", "## API latency (single client, in-process server, SQLite)", "",
         "| Endpoint | n | p50 ms | p95 ms | p99 ms |", "| --- | --- | --- | --- | --- |"]
    for k, v in r["api_latency"].items():
        L.append("| `%s` | %d | %s | %s | %s |" % (k, v["n"], v["p50_ms"], v["p95_ms"], v["p99_ms"]))
    L += ["", "## Receipts and verification", "", "| Operation | n | p50 ms | p95 ms | p99 ms |", "| --- | --- | --- | --- | --- |"]
    for k in ("receipt_sign", "receipt_verify", "verify_chain"):
        v = r[k]
        L.append("| %s%s | %d | %s | %s | %s |" % (k, (" (%d events)" % v["events"]) if "events" in v else "",
                                                  v["n"], v["p50_ms"], v["p95_ms"], v["p99_ms"]))
    c = r["concurrent"]
    L += ["", "## Throughput and concurrency", "",
          "- database inserts: **%d rows/s** (%d rows in %s s)" % (r["db_insert"]["rows_per_s"], r["db_insert"]["rows"], r["db_insert"]["seconds"]),
          "- concurrent clients: **%d requests/s** — %d threads, %d requests in %s s; p50 %s ms, p95 %s ms, p99 %s ms" % (
              c["req_per_s"], c["threads"], c["requests"], c["seconds"], c["p50_ms"], c["p95_ms"], c["p99_ms"]),
          "- backup: **%s MB/s** (%s MB in %s s)" % (r["backup"]["mb_per_s"], r["backup"]["db_mb"], r["backup"]["seconds"]),
          "- restore: **%s s** (%d events verified)" % (r["restore"]["seconds"], r["restore"]["events"]),
          ""]
    b = r.get("browser", {})
    if "cold_login_page_ms" in b:
        L += ["## Browser (Chromium, headless, localhost)", "",
              "- cold load of the login page: **%d ms**" % b["cold_login_page_ms"],
              "- login click → dashboard ready: **%d ms**" % b["login_to_dashboard_ms"],
              "- warm reload of the dashboard (signed in): **%d ms**" % b["warm_dashboard_reload_ms"], ""]
    else:
        L += ["## Browser", "", "- skipped: %s" % b.get("skipped", "not available"), ""]
    L += ["## Notes", "",
          "- Single process, localhost, SQLite; no TLS and no reverse proxy in the path.",
          "- These are a snapshot of one run on a shared sandbox CPU — rerun the script for your own numbers.",
          "- No PostgreSQL timing is recorded here; the PostgreSQL suite (`tests/pg_suite.py`) checks correctness only.",
          ""]
    open(os.path.join(ROOT, "docs", "PERFORMANCE.md"), "w", encoding="utf-8").write("\n".join(L))
    print("wrote docs/PERFORMANCE.md")


if __name__ == "__main__":
    sys.exit(main())
