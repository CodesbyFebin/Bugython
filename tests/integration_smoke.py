#!/usr/bin/env python3
"""End-to-end integration smoke test: real HTTP server, real SQLite, real receipts.

Runs the whole lifecycle:
  sponsor -> challenge -> operator approve -> hunter join -> submit ->
  judge decision -> sponsor fix -> judge retest -> credential -> verify.
Also checks the built SPA is served and the read API is tenant-scoped.

Usage: python3 tests/integration_smoke.py
"""
import json, os, sys, tempfile, threading, urllib.request as u
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "apps", "api"))
os.environ.setdefault("BUGYTHON_KEY_PASS", "smoke-test-pass")

import app, server, emailverify  # noqa: E402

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

    def q(path, body=None, tok=None):
        r = u.Request(base + path, None if body is None else json.dumps(body).encode(),
                      {"Authorization": "Bearer " + tok} if tok else {})
        try:
            with u.urlopen(r) as x:
                raw = x.read()
                try:
                    return x.status, json.loads(raw)
                except Exception:
                    return x.status, raw
        except u.HTTPError as e:
            return e.code, json.loads(e.read())

    # --- SPA is served
    st, html = q("/")
    check("GET / serves the built SPA", st == 200 and b"<div id=\"root\">" in html)

    # --- auth
    check("hunter can register", q("/register", dict(email="h@x.io", password=PW, role="hunter"))[0] == 201)
    check("sponsor cannot self-register", q("/register", dict(email="x@x.io", password=PW, role="sponsor"))[0] == 403)
    sp = q("/login", dict(email="sp@x.io", password=PW))[1]["token"]
    h = q("/login", dict(email="h@x.io", password=PW))[1]["token"]
    # --- email verification: a self-registered account starts unverified
    check("/me says the new account is unverified", q("/me", tok=h)[1]["email_verified"] is False)
    vtok = emailverify.latest_token(s, "h@x.io")
    check("verification mail is in the dev outbox", bool(vtok))
    check("submission refused until the email is verified",
          q("/submit", dict(cid="S1", title="t", vtype="XSS", endpoint="/q", target="lab.test", metrics=M), h)[0] == 403)
    check("POST /verify-email marks the account verified", q("/verify-email", dict(token=vtok))[0] == 200)
    check("/me now says verified", q("/me", tok=h)[1]["email_verified"] is True)
    j = q("/login", dict(email="j@x.io", password=PW))[1]["token"]
    check("login works for three roles", all([sp, h, j]))
    check("/me returns the role", q("/me", tok=h)[1]["role"] == "hunter")
    check("unauthenticated read is 401", q("/stats")[0] == 401)

    # --- challenge lifecycle
    st, c = q("/challenges", dict(cid="S1", title="Smoke Sprint", track="Web", scope="lab.test", pool_inr=1000, hours=48), sp)
    check("sponsor creates a challenge", st == 201 and c["status"] == "pending")
    check("pending challenge is not live for hunters", q("/challenges", tok=h)[1] == [])
    s.approve("S1")
    ch = q("/challenges", tok=h)[1]
    check("approved challenge becomes visible and authorized", len(ch) == 1 and ch[0]["authorized"] and ch[0]["id"] == "S1")
    check("hunter joins", q("/join", dict(challenge_id="S1"), h)[0] == 200)

    # --- submission
    st, out = q("/submit", dict(cid="S1", title="Reflected input", vtype="XSS", endpoint="/q", target="lab.test", metrics=M), h)
    check("submission accepted and scored", st == 201 and out["score"] == 9.8)
    check("submission carries a signed receipt", bool(out["receipt"]["signature"]) and len(out["receipt"]["sha256"]) == 64)
    sid = out["id"]
    check("out-of-scope target is rejected", q("/submit", dict(cid="S1", title="x", vtype="XSS", endpoint="/q", target="evil.example", metrics=M), h)[0] == 403)

    # --- adjudication
    check("hunter cannot adjudicate", q("/triage", dict(submission_id=sid, decision="validated", amount_inr=50), h)[0] == 403)
    check("judge validates the report", q("/triage", dict(submission_id=sid, decision="validated", amount_inr=50), j)[0] == 200)
    check("second decision is refused (state machine)", q("/triage", dict(submission_id=sid, decision="validated", amount_inr=50), j)[0] == 400)

    # --- remediation
    check("sponsor records fix", q("/fix", dict(submission_id=sid, commit="abc1234"), sp)[0] == 201)
    check("judge attests retest", q("/retest", dict(submission_id=sid, passed=True), j)[0] == 201)

    # --- credential + verify
    st, cred = q("/credential", dict(submission_id=sid), h)
    check("credential issued", st == 201 and cred["payload"]["type"] == "credential")
    check("credential verifies", q("/verify", dict(receipt=cred))[1]["verified"] is True)
    tampered = json.loads(json.dumps(cred))
    tampered["payload"]["cvss"] = 1.0
    check("tampered credential is rejected", q("/verify", dict(receipt=tampered))[1]["verified"] is False)

    # --- read API scoping
    st, stats = q("/stats", tok=j)
    check("stats show the real validated count", st == 200 and stats["submissions"].get("validated") == 1)
    check("ledger holds the reward", q("/ledger", tok=sp)[1][0]["amount_inr"] == 50)
    check("hunter ledger is own-scope", len(q("/ledger", tok=h)[1]) == 1)
    ev = q("/events", tok=sp)[1]
    check("event log head/count verify independently",
          app.verify_events(ev["events"], None, ev["count"], ev["head"]) is True)
    check("hunter cannot read the tenant event log", q("/events", tok=h)[0] == 403)
    check("non-admin cannot read the audit log", q("/audit", tok=sp)[0] == 403)

    # --- next 10 modules
    st, team = q("/teams", {"name": "Smoke Team"}, h)
    check("TeamSpace: team created", st == 201)
    q("/register", dict(email="h2@x.io", password=PW, role="hunter"))
    h2 = q("/login", dict(email="h2@x.io", password=PW))[1]["token"]
    st, inv = q("/teams/invite", {"team_id": team["id"], "email": "h2@x.io"}, h)
    check("TeamSpace: owner invites", st == 201)
    check("TeamSpace: invitee accepts", q("/teams/accept", {"code": inv["code"]}, h2)[0] == 200)

    st, comp = q("/compliance", tok=j)
    check("ComplianceCenter: controls computed", st == 200 and comp["total"] == 6 and comp["passed"] == 6)

    st, disc = q("/disclosures", {"submission_id": sid, "advisory": "advisory text"}, sp)
    check("DisclosureCenter: disclosure created", st == 201)
    check("DisclosureCenter: state advances",
          q("/disclosures/advance", {"id": disc["id"]}, sp)[1]["state"] == "sponsor_notified")

    st, disp = q("/disputes", {"submission_id": sid, "reason": "the duplicate call is wrong"}, h)
    check("DisputeCourt: hunter files appeal", st == 201)
    check("DisputeCourt: deciding judge cannot rule on own decision",
          q("/disputes/decide", {"id": disp["id"], "outcome": "overturned"}, j)[0] == 403)
    s.create_user("j2@x.io", PW, "judge", "sp@x.io")
    j2 = q("/login", dict(email="j2@x.io", password=PW))[1]["token"]
    check("DisputeCourt: a second judge rules", q("/disputes/decide", {"id": disp["id"], "outcome": "overturned"}, j2)[0] == 200)

    st, v = q("/vault", {"submission_id": sid, "name": "poc.txt", "content": "secret poc body"}, h)
    check("ProofVault: evidence stored encrypted", st == 201)
    check("ProofVault: reveal round-trips", q("/vault/reveal", {"id": v["id"]}, h)[1]["content"] == "secret poc body")

    st, rp = q("/replay/package", {"submission_id": sid}, j)
    check("ReplayLab: signed replay package", st == 201 and rp["package"]["payload"]["executes_code"] is False)
    check("ReplayLab: package verifies", q("/replay/verify", {"package": rp["package"]}, j)[1]["verified"] is True)

    st, trust = q("/trust", tok=h)
    check("TrustGraph: issuer key listed", st == 200 and len(trust["keys"]) >= 1)

    st, hb = q("/hackbot/assess", {"submission_id": sid}, j)
    check("Hackbot AI: deterministic baseline, llm=false", st == 201 and hb["llm"] is False)

    st, arena = q("/arena/run", {}, j)
    check("AI Security Arena: evaluates human decisions", st == 201 and arena["n"] >= 1)

    st, bench = q("/bench/run", {}, h)
    check("ModelBench: frozen 200-case benchmark", st == 201 and bench["n"] == 200 and bench["accuracy"] >= 0.8)

    # --- module pack 2
    st, ag = q("/agents/request", {"agent": "triage-bot", "action": "close duplicate", "subject": "report 1"}, sp)
    check("AgentGovernance: action requested", st == 201)
    st, dec = q("/agents/decide", {"id": ag["id"], "decision": "approved"}, j)
    check("AgentGovernance: judge approves with a signed receipt", st == 200 and bool(dec["receipt"]["signature"]))

    st, ac = q("/academy", tok=h)
    check("CyberAcademy: courses and lessons served", st == 200 and len(ac["courses"]) == 3)
    lid = ac["courses"][0]["lessons"][0]["id"]
    check("CyberAcademy: lesson completion stored", q("/academy/complete", {"lesson_id": lid}, h)[0] == 200)

    labs = q("/labs", tok=h)[1]
    st, lab = q("/labs/start", {"lab_id": labs["labs"][0]["id"], "challenge_id": "S1"}, h)
    check("CyberLab: session authorized, execution disabled", st == 201 and lab["execution"] == "disabled")
    check("CyberLab: session ends", q("/labs/end", {"session_id": lab["id"]}, h)[0] == 200)

    st, inst = q("/campus/institution", {"name": "Kochi College", "code": "KCH1"}, h)
    check("CampusLeague: institution created", st == 201)
    check("CampusLeague: second hunter joins by code", q("/campus/join", {"code": "KCH1"}, h2)[0] == 200)
    rows = q("/campus", tok=h2)[1]["institutions"]
    check("CampusLeague: standings computed from the ledger", rows and rows[0]["points"] > 0)

    q("/talent/profile", {"headline": "API hunter", "skills": "API", "consent": True}, h)
    profs = q("/talent", tok=h2)[1]["profiles"]
    check("TalentHub: consented profile visible by alias only",
          len(profs) == 1 and profs[0]["alias"].startswith("hunter-") and "h@x.io" not in json.dumps(profs))

    q("/sponsorhub/profile", {"org_name": "Acme", "contact": "sec@acme.test"}, sp)
    s.create_user("a@x.io", PW, "admin")
    adm = q("/login", dict(email="a@x.io", password=PW))[1]["token"]
    check("SponsorHub: admin verifies the sponsor", q("/sponsorhub/verify", {"tenant": "sp@x.io"}, adm)[0] == 200)
    check("SponsorHub: sponsor sees verified", q("/sponsorhub", tok=sp)[1]["verified"] is True)

    mp = q("/marketplace", tok=h2)[1]
    check("ProgramMarketplace: authorized live program listed", len(mp) == 1 and mp[0]["id"] == "S1")

    st, con = q("/contracts", {"title": "Terms", "body": "v1 text"}, sp)
    check("ResearcherContracts: version created", st == 201 and con["version"] == 1)
    check("ResearcherContracts: hunter accepts",
          q("/contracts/accept", {"contract_id": con["id"]}, h)[1]["accepted"] is True)

    st, alloc = q("/funding/allocate", {"challenge_id": "S1", "amount_inr": 500, "note": "seed"}, sp)
    check("FundingCenter: allocation recorded", st == 201)
    check("FundingCenter: budget summary served", q("/funding", tok=sp)[1]["challenges"][0]["pool_inr"] == 1000)

    st, link = q("/devsecops/link", {"challenge_id": "S1", "repo": "acme/shop"}, sp)
    check("DevSecOps Connect: repo link recorded, nothing contacted", st == 201 and link["contacted"] is False)

    # --- module pack 3 (the last 4)
    st, g = q("/graph", tok=j)
    check("SecurityKnowledgeGraph: graph built from real rows",
          st == 200 and g["counts"]["nodes"] > 0 and any(e["rel"] == "typed_as" for e in g["edges"]))
    st, gq = q("/graph/query", {"q": "smoke"}, j)
    check("SecurityKnowledgeGraph: query filters nodes", st == 200 and gq["counts"]["nodes"] <= g["counts"]["nodes"])

    st, ind = q("/threatintel", {"kind": "domain", "value": "lab.test", "confidence": 80, "source": "notes"}, sp)
    check("ThreatIntelligence: indicator recorded", st == 201)
    ti = q("/threatintel", tok=sp)[1]
    check("ThreatIntelligence: matched against the challenge scope",
          ti["feed"] == "local-only" and len(ti["matches"]) == 1)

    st, rep = q("/benchmarkhub", {"title": "Baseline report", "run_id": bench["id"]}, sp)
    check("BenchmarkHub: report published from a run", st == 201)
    st, v = q("/benchmarkhub/verify", {"id": rep["id"]}, sp)
    check("BenchmarkHub: reproduction check passes", st == 200 and v["reproduced"] is True)

    st, peer = q("/federation/peer", {"name": "Peer One", "endpoint": "https://peer.example",
                                      "pubkey": app.public_hex()}, sp)
    check("FederationHub: peer with pinned key added", st == 201)
    st, fv = q("/federation/verify", {"peer_id": peer["id"], "receipt": cred}, sp)
    check("FederationHub: imported receipt verifies against the pinned key", st == 200 and fv["verified"] is True)
    bad = json.loads(json.dumps(cred)); bad["payload"]["cvss"] = 0.0
    check("FederationHub: tampered import rejected",
          q("/federation/verify", {"peer_id": peer["id"], "receipt": bad}, sp)[1]["verified"] is False)
    exp = q("/federation/export", {}, sp)[1]
    check("FederationHub: portable tenant export", exp["count"] == len(exp["events"]) and exp["count"] > 0)

    srv.shutdown()
    failed = [n for n, ok in checks if not ok]
    print(f"\n{len(checks) - len(failed)}/{len(checks)} integration checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
