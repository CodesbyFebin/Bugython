#!/usr/bin/env python3
"""Exercise the generated Python SDK against a live server — full lifecycle.

The client is generated from docs/openapi.json (scripts/gen_sdk.py); this test
proves the generated methods actually work against the running API.

Usage: python3 tests/sdk_smoke.py
"""
import os, sys, tempfile, threading
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "apps", "api"))
sys.path.insert(0, os.path.join(ROOT, "packages", "sdk", "python"))
os.environ.setdefault("BUGYTHON_KEY_PASS", "sdk-test-pass")

import app, server  # noqa: E402
from bugython_sdk import BugythonClient, ApiError  # noqa: E402

PW = "pw123456"
M = dict(av="N", ac="L", pr="N", ui="N", s="U", c="H", i="H", a="H")
checks = []


def check(name, ok):
    checks.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name)


def main():
    d = tempfile.mkdtemp()
    app.KEY_PATH = os.path.join(d, "k")
    app.RATE.clear()
    app.STORE = s = app.Store(os.path.join(d, "db.sqlite"))
    s.create_user("sp@x.io", PW, "sponsor")
    s.create_user("j@x.io", PW, "judge", "sp@x.io")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Web)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"

    # ---- sponsor
    sp = BugythonClient(base)
    check("sdk: public get_health works without a token", sp.get_health()["ok"] is True)
    sp.post_login("sp@x.io", PW)
    check("sdk: post_login stores the token", bool(sp.token))
    check("sdk: get_me returns the sponsor role", sp.get_me()["role"] == "sponsor")
    out = sp.post_challenges(cid="S1", title="SDK sprint", track="Web", scope="lab.test", pool_inr=1000, hours=48)
    check("sdk: post_challenges creates a pending challenge", out["status"] == "pending")
    s.approve("S1")

    # ---- hunter registers through the SDK
    h = BugythonClient(base)
    h.post_register(email="h@x.io", password=PW)
    h.post_login("h@x.io", PW)
    check("sdk: the new account is unverified until the email token is used",
          h.get_me()["email_verified"] is False)
    import emailverify
    h.post_verify_email(token=emailverify.latest_token(s, "h@x.io"))
    check("sdk: post_verify_email marks the account verified", h.get_me()["email_verified"] is True)
    ch = h.get_challenges()
    check("sdk: hunter sees the approved challenge", len(ch) == 1 and ch[0]["authorized"])
    check("sdk: post_join", h.post_join(challenge_id="S1")["joined"] == "S1")
    sub = h.post_submit(cid="S1", title="Reflected XSS in the search parameter", vtype="XSS",
                        endpoint="/q", target="lab.test", metrics=M)
    check("sdk: post_submit returns the server score and a signed receipt",
          sub["score"] == 9.8 and bool(sub["receipt"]["signature"]))

    # ---- judge
    j = BugythonClient(base)
    j.post_login("j@x.io", PW)
    j.post_triage(submission_id=sub["id"], decision="validated", amount_inr=50)
    sp.post_fix(submission_id=sub["id"], commit="abc1234")
    j.post_retest(submission_id=sub["id"], passed=True)
    cred = h.post_credential(submission_id=sub["id"])
    check("sdk: credential verifies with post_verify", h.post_verify(receipt=cred)["verified"] is True)

    # ---- read endpoints through the SDK
    check("sdk: get_stats reflects the reward", sp.get_stats()["ledger_total_inr"] == 50)
    check("sdk: get_ledger has the entry", sp.get_ledger()[0]["amount_inr"] == 50)
    ev = sp.get_events()
    check("sdk: get_events returns count + head", ev["count"] > 0 and len(ev["events"]) == ev["count"])
    check("sdk: get_leaderboard is aliased", h.get_leaderboard()[0]["email"].startswith("hunter-"))

    # ---- module-pack calls through the SDK
    check("sdk: module pack works (compliance)", sp.get_compliance()["total"] == 6)
    check("sdk: module pack works (bench run)", h.post_bench_run()["n"] == 200)
    check("sdk: module pack works (graph)", j.get_graph()["counts"]["nodes"] > 0)
    check("sdk: module pack works (academy)", len(h.get_academy()["courses"]) == 3)

    # ---- error handling
    try:
        h.post_triage(submission_id=sub["id"], decision="validated", amount_inr=0)
        raised = False
    except ApiError as e:
        raised = e.status == 403 and "judge" in e.message.lower()
    check("sdk: ApiError carries the HTTP status and the server message", raised)

    srv.shutdown()
    failed = [n for n, ok in checks if not ok]
    print(f"\n{len(checks) - len(failed)}/{len(checks)} SDK checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
