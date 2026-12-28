#!/usr/bin/env python3
"""Chromium browser test of the built SPA against the real API server.

Usage: python3 tests/e2e_spa.py
Needs: pip install playwright, and a Chromium binary (CHROMIUM env var or PATH).
"""
import json, os, sys, tempfile, threading
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "apps", "api"))
os.environ.setdefault("BUGYTHON_KEY_PASS", "e2e-test-pass")

import app, server, emailverify  # noqa: E402
from playwright.sync_api import sync_playwright, expect  # noqa: E402

PW = "pw123456"
CHROMIUM = os.environ.get("CHROMIUM", "/usr/local/bin/chromium")
BROWSER = os.environ.get("BROWSER", "chromium")        # chromium | firefox | webkit


def main():
    d = tempfile.mkdtemp()
    app.KEY_PATH = os.path.join(d, "k")
    app.RATE.clear()
    app.STORE = s = app.Store(os.path.join(d, "db.sqlite"))
    s.create_user("sp@x.io", PW, "sponsor")
    s.create_user("j@x.io", PW, "judge", "sp@x.io")
    s.create_user("a@x.io", PW, "admin")
    # Independent harmless account for browser MFA; actual TOTP login, no mocked API.
    import authx
    uid = s.create_user("mfa@x.io", PW, "hunter")
    secret = "JBSWY3DPEHPK3PXP"
    with s.db:
        s.db.execute("INSERT INTO mfa(user_id,secret,active,last_step,created) VALUES(?,?,1,0,?)",
                     (uid, secret, app.time.time()))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Web)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    pubkey = app.public_hex()

    with sync_playwright() as p:
        launch = {"executable_path": CHROMIUM} if (BROWSER == "chromium" and os.path.exists(CHROMIUM)) else {}
        b = getattr(p, BROWSER).launch(args=["--no-sandbox"] if BROWSER == "chromium" else [], **launch)
        page = b.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def go(hash_route):
            page.evaluate(f"location.hash = '#/{hash_route}'")

        def login(email, register=False):
            page.goto(base + "/")
            if register:
                page.get_by_role("button", name="Need an account?").click()
            page.locator('input[type="email"]').fill(email)
            page.locator('input[type="password"]').fill(PW)
            page.get_by_role("button", name="Create hunter account" if register else "Sign in").click()
            expect(page.locator(".topbar")).to_be_visible()

        def signout():
            page.get_by_role("button", name="Sign out").click()
            expect(page.get_by_role("button", name="Sign in")).to_be_visible()

        # --- full-stack static shell, PWA metadata and API health on one origin
        shell_response = page.request.get(base + "/")
        assert shell_response.status == 200
        assert 'id="root"' in shell_response.text()
        manifest_response = page.request.get(base + "/manifest.webmanifest")
        assert manifest_response.status == 200
        assert manifest_response.headers.get("content-type", "").startswith("application/manifest+json")
        assert manifest_response.json()["display"] == "standalone"
        favicon_response = page.request.get(base + "/favicon.svg")
        assert favicon_response.status == 200
        health_response = page.request.get(base + "/health")
        assert health_response.status == 200 and health_response.json()["ok"] is True
        assert page.request.get(base + "/me").status == 401

        # --- sponsor creates a challenge
        login("sp@x.io")
        # Boot reference layout uses real API records, not scripted POST telemetry.
        expect(page.locator(".dashboard-metrics .card")).to_have_count(4)
        expect(page.locator(".operator-state")).to_contain_text("OPERATOR ONLINE")
        page.get_by_role("button", name="Replay boot and verify current session").click()
        expect(page.locator(".main .boot-notice")).to_contain_text("Session verified")
        expect(page.locator(".main .boot-notice")).to_have_attribute("role", "status")
        # Revoke this synthetic sponsor session through the actual local API.
        session_token = page.evaluate("localStorage.getItem('bb.token')")
        assert session_token
        revoked = page.request.post(base + "/logout", headers={"Authorization": "Bearer " + session_token}, data={})
        assert revoked.ok
        page.get_by_role("button", name="Replay boot and verify current session").click()
        expect(page.get_by_role("button", name="Sign in")).to_be_visible()
        assert page.evaluate("localStorage.getItem('bb.token')") is None
        login("sp@x.io")
        expect(page.locator(".dashboard-workspaces .workspace-card")).to_have_count(3)
        expect(page.get_by_role("heading", name="Recent proof receipts")).to_be_visible()
        expect(page.locator(".catalog-strip")).to_contain_text("62 declared product modules")
        page.emulate_media(color_scheme="dark")
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(2, 6, 4)"
        page.emulate_media(color_scheme="light")
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(241, 248, 243)"
        page.emulate_media(color_scheme="dark")
        route_before = page.evaluate("location.hash")
        page.get_by_role("link", name="Skip to content").focus()
        page.keyboard.press("Enter")
        expect(page.locator("#main-content")).to_be_focused()
        assert page.evaluate("location.hash") == route_before
        page.set_viewport_size({"width": 375, "height": 800})
        page.get_by_role("button", name="Collapse sidebar").click()
        expect(page.locator(".sidebar")).to_be_hidden()
        expect(page.get_by_role("button", name="Expand sidebar")).to_have_attribute("aria-expanded", "false")
        page.get_by_role("button", name="Expand sidebar").click()
        expect(page.locator(".sidebar")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        expect(page.get_by_role("group", name="Operate")).to_be_visible()
        expect(page.get_by_role("group", name="Prove")).to_be_visible()
        page.get_by_role("group", name="Operate").get_by_role("link", name="Defend").click()
        expect(page.locator(".sidebar")).to_be_hidden()
        expect(page.locator("#main-content")).to_be_focused()
        expect(page).to_have_url(base + "/#/defend")
        page.get_by_role("button", name="Expand sidebar").click()
        page.get_by_role("group", name="Operate").get_by_role("link", name="Dashboard").focus()
        page.keyboard.press("Escape")
        expect(page.locator(".sidebar")).to_be_hidden()
        expect(page.get_by_role("button", name="Expand sidebar")).to_be_focused()
        page.get_by_role("button", name="Expand sidebar").click()
        page.set_viewport_size({"width": 1280, "height": 900})
        go("challengehub")
        page.get_by_label("Challenge id").fill("E1")
        page.get_by_label("Title").fill("E2E Sprint")
        page.get_by_label("Scope (domain suffix)").fill("lab.test")
        page.get_by_label("Pool (INR)").fill("1000")
        page.get_by_role("button", name="Publish challenge (pending approval)").click()
        expect(page.locator(".notice")).to_contain_text("pending")
        signout()

        # The service holds server.LOCK for database access. Direct fixture
        # actions share this connection and must take the same lock even if
        # signout has already updated the UI but its HTTP request is in flight.
        # A normal CLI runs in another process with its own DB connection.
        with server.LOCK:
            s.approve("E1")

        # --- hunter registers (unverified), verifies the email, joins, submits
        login("h@x.io", register=True)
        with server.LOCK:
            vtok = emailverify.latest_token(s, "h@x.io")
        vstat = page.evaluate("""async (t) => (await fetch('/verify-email', {method:'POST',
            headers:{'content-type':'application/json'}, body: JSON.stringify({token: t})})).status""", vtok)
        assert vstat == 200, vstat
        go("arena")
        page.get_by_role("button", name="Join challenge").click()
        expect(page.locator(".notice")).to_contain_text("Joined E1")
        go("bugsubmit")
        page.get_by_label("Challenge").select_option("E1")
        page.get_by_label("Title").fill("Reflected input")
        page.get_by_label("Vulnerability type").fill("XSS")
        page.get_by_label("Endpoint").fill("/q")
        page.get_by_label("Target (inside scope)").fill("lab.test")
        page.get_by_role("button", name="Submit report").click()
        expect(page.locator(".notice")).to_contain_text("submitted")
        expect(page.locator(".item h3").first).to_contain_text("Report #1")
        signout()

        # --- judge decides
        login("j@x.io")
        go("triage")
        page.locator(".item select").first.select_option("validated")
        page.locator('.item input[type="number"]').first.fill("50")
        page.get_by_role("button", name="Record decision").click()
        expect(page.locator(".notice")).to_contain_text("Decision recorded")
        signout()

        # --- sponsor records fix
        login("sp@x.io")
        go("remediation")
        page.get_by_label("fix commit").fill("abc1234")
        page.get_by_role("button", name="Record fix").click()
        expect(page.locator(".notice")).to_contain_text("Fix recorded")

        go("agentgovernance")
        page.get_by_label("Action").fill("close duplicate")
        page.get_by_role("button", name="Request approval").click()
        expect(page.locator(".notice")).to_contain_text("Action requested")

        go("researchercontracts")
        page.get_by_label("Title").fill("Researcher terms")
        page.get_by_label("Body").fill("v1 text")
        page.get_by_role("button", name="Publish version").click()
        expect(page.locator(".notice")).to_contain_text("Contract version created")

        go("fundingcenter")
        page.get_by_label("challenge").select_option(index=1)
        page.get_by_label("amount").fill("500")
        page.get_by_role("button", name="Allocate").click()
        expect(page.locator(".notice")).to_contain_text("Allocation recorded")

        go("devsecopsconnect")
        page.get_by_label("challenge").select_option(index=1)
        page.get_by_label("repo").fill("acme/shop")
        page.get_by_role("button", name="Link").click()
        expect(page.locator(".notice")).to_contain_text("Repository linked")

        go("sponsorhub")
        page.get_by_label("Organisation name").fill("Acme")
        page.get_by_role("button", name="Save").click()
        expect(page.locator(".notice")).to_contain_text("Organisation saved")

        go("threatintelligence")
        page.get_by_label("Value").fill("lab.test")
        page.get_by_role("button", name="Record indicator").click()
        expect(page.locator(".notice")).to_contain_text("Indicator recorded")
        signout()

        # --- judge attests retest
        login("j@x.io")
        go("remediation")
        page.get_by_role("button", name="Retest passed").click()
        expect(page.locator(".notice")).to_contain_text("Retest recorded")
        signout()

        # --- hunter gets credential, verifies it
        login("h@x.io")
        go("passport")
        page.get_by_role("button", name="Get credential").click()
        expect(page.locator(".notice")).to_contain_text("Credential issued")
        cred = page.locator(".item pre").first.inner_text()
        go("proofverify")
        page.locator("textarea").fill(cred)
        page.get_by_role("button", name="Verify receipt").click()
        expect(page.locator(".notice")).to_contain_text("Signature valid")

        # --- every module is wired or partial now: no not-implemented dots in the sidebar
        expect(page.locator(".dot.not-implemented")).to_have_count(0)

        # --- next 10 modules: team, vault, bench, trust
        go("teamspace")
        page.get_by_label("team name").fill("Browser Crew")
        page.get_by_role("button", name="Create team").click()
        expect(page.locator(".notice")).to_contain_text("Team created")

        go("proofvault")
        page.get_by_label("Report").select_option("1")
        page.get_by_label("Evidence text").fill("poc body")
        page.get_by_role("button", name="Encrypt and store").click()
        expect(page.locator(".notice")).to_contain_text("Stored (encrypted)")
        page.get_by_role("button", name="Reveal").first.click()
        expect(page.locator(".item pre").first).to_contain_text("poc body")

        go("modelbench")
        page.get_by_role("button", name="Run benchmark").click()
        expect(page.locator(".notice")).to_contain_text("Benchmark run")

        go("trustgraph")
        expect(page.locator("table.table")).to_contain_text("active")

        # --- module pack 2 (hunter side)
        go("cyberacademy")
        page.get_by_role("button", name="Mark complete").first.click()
        expect(page.locator(".notice")).to_contain_text("Lesson completed")

        go("campusleague")
        page.get_by_label("institution name").fill("Browser College")
        page.get_by_label("institution code").fill("BRW1")
        page.get_by_role("button", name="Create", exact=True).click()
        expect(page.locator(".notice")).to_contain_text("Institution created")

        go("talenthub")
        page.get_by_label("Headline").fill("API hunter")
        page.get_by_role("button", name="Save profile").click()
        expect(page.locator(".notice")).to_contain_text("Profile saved")

        go("programmarketplace")
        expect(page.locator(".item").first).to_contain_text("E2E Sprint")

        go("cyberlab")
        expect(page.get_by_role("heading", name="HackaSandbox Sovereign OS")).to_be_visible()
        expect(page.get_by_text("Pinned source verified", exact=True)).to_be_visible()
        expect(page.get_by_text("277 source files checked.", exact=False)).to_be_visible()
        expect(page.get_by_text("Sandbox execution is disabled.", exact=False)).to_be_visible()
        page.get_by_label("lab").select_option(index=1)
        page.get_by_label("challenge").select_option("E1")
        page.get_by_role("button", name="Start session").click()
        expect(page.locator(".notice")).to_contain_text("Lab session authorized")

        go("researchercontracts")
        page.get_by_role("button", name="Accept").first.click()
        expect(page.locator(".notice")).to_contain_text("Contract accepted")

        # --- RC31: real Blackboard creation and deliberately disabled optional local Git.
        go("board")
        board = page.locator("section.agentsec-workspace")
        expect(board.get_by_role("heading", name="BLACKBOARD", exact=True)).to_be_visible()
        board.get_by_label("Name", exact=True).fill("Browser evidence board")
        board.get_by_role("button", name="Create board", exact=True).click()
        expect(board.get_by_role("button", name="Browser evidence board", exact=False)).to_be_visible()
        go("forge")
        expect(page.get_by_text("Local Git workspace is disabled by default", exact=False)).to_be_visible()
        go("notebook")
        expect(page.get_by_role("heading", name="Notebook", exact=True)).to_be_visible()

        # --- responsive check at 375px on every new module page
        page.set_viewport_size({"width": 375, "height": 800})
        wide_pages = []
        for r in ["teamspace", "proofvault", "modelbench", "trustgraph", "disclosurecenter",
                  "disputecourt", "replaylab", "compliancecenter", "hackbot", "aisecurityarena",
                  "agentgovernance", "cyberacademy", "cyberlab", "campusleague", "talenthub",
                  "sponsorhub", "programmarketplace", "researchercontracts", "fundingcenter",
                  "devsecopsconnect", "knowledgegraph", "threatintelligence", "benchmarkhub",
                  "federationhub"]:
            go(r)
            page.wait_for_timeout(150)
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                wide_pages.append(r)
        wide = bool(wide_pages)
        page.set_viewport_size({"width": 1280, "height": 900})

        # --- keyboard: tab to the first control
        page.goto(base + "/")
        page.keyboard.press("Tab")
        focused = page.evaluate("document.activeElement && document.activeElement.tagName")

        # --- judge: hackbot baseline and the arena
        signout()
        login("j@x.io")
        go("hackbot")
        page.get_by_label("report").select_option("1")
        page.get_by_role("button", name="Assess report").click()
        expect(page.locator(".item").first).to_contain_text("deterministic-rule-baseline-v1")
        go("aisecurityarena")
        page.get_by_role("button", name="Run evaluation").click()
        expect(page.locator(".notice")).to_contain_text("agreement")
        go("compliancecenter")
        expect(page.locator("table.table")).to_contain_text("C-01")

        go("agentgovernance")
        page.get_by_role("button", name="Approve").first.click()
        expect(page.locator(".notice")).to_contain_text("Approved")

        go("knowledgegraph")
        expect(page.locator(".item").first).to_contain_text("challenge")

        go("benchmarkhub")
        page.get_by_label("report title").fill("Baseline report")
        # Benchmark options arrive asynchronously; assert the real expected fixture is loaded.
        run_option = page.get_by_label("run").locator("option").filter(has_text="frozen-200").first
        expect(run_option).to_be_attached(timeout=10000)
        run_value = run_option.get_attribute("value")
        assert run_value, "no frozen-200 benchmark run in the list"
        page.get_by_label("run").select_option(run_value)
        page.get_by_role("button", name="Publish report").click()
        expect(page.locator(".notice")).to_contain_text("Report published")
        page.get_by_role("button", name="Reproduce").first.click()
        expect(page.locator(".notice")).to_contain_text("Reproduction checked")

        go("federationhub")
        page.get_by_label("Name").fill("Peer One")
        page.get_by_label("Endpoint").fill("https://peer.example")
        page.get_by_label("Pinned public key (hex)").fill(pubkey)
        page.get_by_role("button", name="Add peer").click()
        expect(page.locator(".notice")).to_contain_text("Peer added")
        page.get_by_label("peer").select_option(index=1)
        page.get_by_label("receipt JSON").fill(cred)
        page.get_by_role("button", name="Verify against pinned key").click()
        expect(page.locator(".notice")).to_contain_text("Verified against")
        signout()

        # --- admin: verify the sponsor organisation
        login("a@x.io")
        go("sponsorhub")
        page.get_by_label("tenant to verify").fill("sp@x.io")
        page.get_by_role("button", name="Verify organisation").click()
        expect(page.locator(".notice")).to_contain_text("Organisation verified")

        signout()
        page.goto(base + "/")
        page.get_by_label("Email").fill("mfa@x.io")
        page.get_by_label("Password").fill(PW)
        page.get_by_role("button", name="Sign in").click()
        expect(page.get_by_role("heading", name="Two-factor verification")).to_be_visible()
        page.get_by_label("Authenticator code").fill(authx.totp_at(secret, int(app.time.time() // 30)))
        page.get_by_role("button", name="Verify second factor").click()
        expect(page.locator(".topbar")).to_be_visible()

        # RC24: selected pinned workload -> API -> DB -> signed preflight; no execution.
        signout()
        # Independent scenario starts with a fresh rate-window in this disposable test DB.
        # The production limiter remains unchanged; the preceding workflows exhaust its login budget.
        with server.LOCK, s.db:
            s.db.execute("DELETE FROM rate")
        import execution_authorization as ea, extensions4
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
        pin = os.path.join(d, "preflight.pem")
        with open(pin, "wb") as f:
            f.write(Ed25519PrivateKey.generate().public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))
        os.environ.update(BUGYTHON_SANDBOX_TENANT="preflight@x.io",
                          BUGYTHON_SANDBOX_PROJECT="bugython-preflight", BUGYTHON_SANDBOX_PUBLIC_KEY=pin)
        with server.LOCK:
            sponsor_id = s.create_user("preflight@x.io", PW, "sponsor")
            judge_id = s.create_user("review@x.io", PW, "judge", "preflight@x.io")
            sp = s.user_for_token(s.login("preflight@x.io", PW))
            admin = s.user_for_token(s.login("a@x.io", PW))
            s.create_challenge(sp, "RC23", "Educational fixture", "Web", ea.SCOPE, 0)
            extensions4._ready(s)
            extensions4.post_scopeguard_policy(s, sp, {"challenge_id":"RC23","scope":ea.SCOPE})
            extensions4.post_scopeguard_approve(s, admin, {"challenge_id":"RC23"})
            with s.db:
                for uid in (sponsor_id, judge_id):
                    s.db.execute("INSERT INTO mfa(user_id,secret,active,last_step,created) VALUES(?,?,1,0,?)",
                                 (uid, secret, app.time.time()))
        # A controlled test-only TOTP clock avoids sleeping for successive 30-second steps.
        from unittest.mock import patch
        clock = [int(app.time.time() // 30) * 30]
        def preflight_login(email):
            page.goto(base + "/")
            page.get_by_label("Email").fill(email)
            page.get_by_label("Password").fill(PW)
            page.get_by_role("button", name="Sign in").click()
            expect(page.get_by_role("heading", name="Two-factor verification")).to_be_visible()
            page.get_by_label("Authenticator code").fill(authx.totp_at(secret, int(clock[0] // 30)))
            page.get_by_role("button", name="Verify second factor").click()
            expect(page.locator(".topbar")).to_be_visible()
            clock[0] += 30
            go("execution")
        with patch.object(authx, "_now", lambda: clock[0]):
            preflight_login("preflight@x.io")
            page.get_by_label("Approved educational challenge").select_option("RC23")
            expect(page.get_by_role("button", name="Request signed preflight approval")).to_be_disabled()
            page.get_by_label("Educational workload").select_option("idor-invoice")
            expect(page.get_by_text("Catalog budget ceiling: 120s.", exact=False)).to_be_visible()
            page.get_by_label("Fresh authenticator code").fill(authx.totp_at(secret, int(clock[0] // 30)))
            page.get_by_role("button", name="Request signed preflight approval").click()
            expect(page.get_by_text("Signed request recorded; awaiting a judge.", exact=True)).to_be_visible()
            with server.LOCK:
                row = s.db.execute("SELECT request_json FROM execution_approvals WHERE tenant=?", ("preflight@x.io",)).fetchone()
            request = json.loads(row["request_json"])
            import workloads
            assert request["payload"]["binding"]["workload_id"] == "idor-invoice"
            assert request["payload"]["binding"]["source_digest"] == workloads.workload("idor-invoice")["source_digest"]
            assert app.verify_receipt(request)
            signout()
            preflight_login("review@x.io")
            expect(page.get_by_label("Pending tenant request").locator("option")).to_have_count(2)
            page.get_by_label("Pending tenant request").select_option(index=1)
            page.get_by_label("Fresh authenticator code").fill(authx.totp_at(secret, int(clock[0] // 30)))
            page.get_by_role("button", name="Approve reviewed request").click()
            expect(page.get_by_text("Signed authorization recorded. Execution remains disabled.", exact=True)).to_be_visible()
            page.get_by_role("button", name="Verify current approval").click()
            expect(page.get_by_text("Current authorization verified; no execution authorized.", exact=True)).to_be_visible()
            page.get_by_role("button", name="Revoke preflight approval").click()
            expect(page.get_by_text("Local approval revoked.", exact=True)).to_be_visible()
        b.close()
    srv.shutdown()
    print(json.dumps({"browser": BROWSER, "page_errors": errors, "sideways_scroll_375": wide,
                      "wide_pages": wide_pages, "first_tab_focus": focused}, indent=2))
    ok = not errors and not wide
    print("browser workflow passed" if ok else "browser workflow FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
