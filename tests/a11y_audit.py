#!/usr/bin/env python3
"""Automated accessibility audit of the built SPA with axe-core in Chromium.

Starts the API server with seeded data, signs in as each role, visits every
module route and runs axe-core (WCAG 2.0/2.1/2.2 A + AA rules).

Usage:  python3 tests/a11y_audit.py [--json docs/a11y-report.json]
Needs:  pip install playwright ; npm i axe-core  (AXE_PATH env, or /scratch/work/a11y/node_modules/axe-core/axe.min.js)
"""
import json, os, re, sys, tempfile, threading
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "apps", "api"))
os.environ.setdefault("BUGYTHON_KEY_PASS", "a11y-test-pass")

import app, server  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

PW = "pw123456"
CHROMIUM = os.environ.get("CHROMIUM", "/usr/local/bin/chromium")
BROWSER = os.environ.get("BROWSER", "chromium")        # chromium | firefox | webkit
def _axe_path():
    cands = [os.environ.get("AXE_PATH"),
             os.path.join(ROOT, "apps", "web", "node_modules", "axe-core", "axe.min.js"),
             "/scratch/work/a11y/node_modules/axe-core/axe.min.js"]
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


AXE = _axe_path()


UNIFIED_VIEWS = ["command", "attack", "defend", "secure", "bounty", "proof", "lab", "kali", "compete", "platform", "forge", "board", "modules"]


def routes():
    src = open(os.path.join(ROOT, "apps", "web", "src", "modules.ts"), encoding="utf-8").read()
    return re.findall(r'route: "([a-z0-9-]+)"', src) + UNIFIED_VIEWS


def main():
    out_json = None
    if "--json" in sys.argv:
        out_json = sys.argv[sys.argv.index("--json") + 1]

    d = tempfile.mkdtemp()
    app.KEY_PATH = os.path.join(d, "k")
    app.RATE.clear()
    app.STORE = s = app.Store(os.path.join(d, "db.sqlite"))
    s.create_user("sp@x.io", PW, "sponsor")
    s.create_user("j@x.io", PW, "judge", "sp@x.io")
    s.create_user("a@x.io", PW, "admin")
    s.create_user("h@x.io", PW, "hunter")
    sp = s.user_for_token(s.login("sp@x.io", PW))
    h = s.user_for_token(s.login("h@x.io", PW))
    j = s.user_for_token(s.login("j@x.io", PW))
    s.create_challenge(sp, "A11Y", "Accessibility audit sprint", "Web", "lab.test", 1000)
    s.approve("A11Y")
    s.join(h, "A11Y")
    M = dict(av="N", ac="L", pr="N", ui="N", s="U", c="H", i="H", a="H")
    s.submit(h, "A11Y", "Reflected XSS in the search parameter", "XSS", "/search?q=", "lab.test", M)
    s.triage(j, 1, "validated", 50)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Web)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    if not AXE:
        print("axe-core not found: npm i axe-core in apps/web (or set AXE_PATH)")
        return 2
    # CSP is script-src 'self' (no inline scripts), so axe is served from the app origin
    axe_dest = os.path.join(ROOT, "apps", "web", "dist", "assets", "__axe_audit.min.js")
    os.makedirs(os.path.dirname(axe_dest), exist_ok=True)
    with open(AXE, "rb") as src, open(axe_dest, "wb") as dst:
        dst.write(src.read())
    axe_url = "/assets/__axe_audit.min.js"

    results = {"pages": 0, "violations": {}, "by_rule": {}, "routes": routes()}
    with sync_playwright() as p:
        launch = {"executable_path": CHROMIUM} if (BROWSER == "chromium" and os.path.exists(CHROMIUM)) else {}
        b = getattr(p, BROWSER).launch(args=["--no-sandbox"] if BROWSER == "chromium" else [], **launch)
        errors = []
        context = b.new_context(viewport={"width": 1280, "height": 900})
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))

        def axe(tag):
            page.add_script_tag(url=base + axe_url)
            res = page.evaluate("""async () => {
                const r = await axe.run(document, {
                  runOnly: { type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa'] }
                });
                return r.violations.map(v => ({id: v.id, impact: v.impact, help: v.help,
                    nodes: v.nodes.length, sample: v.nodes[0].target.join(' ')}));
            }""")
            results["pages"] += 1
            for v in res:
                key = v["id"]
                cur = results["by_rule"].setdefault(key, {"impact": v["impact"], "help": v["help"],
                                                          "pages": 0, "nodes": 0, "sample_page": tag,
                                                          "sample_target": v["sample"]})
                cur["pages"] += 1
                cur["nodes"] += v["nodes"]

        # login page (no session), both colour schemes
        for scheme in ("light", "dark"):
            page.emulate_media(color_scheme=scheme)
            page.goto(base + "/")
            page.wait_for_selector("input[type=email]")
            axe(f"login/{scheme}")

        for email, tag in (("h@x.io", "hunter"), ("sp@x.io", "sponsor"), ("j@x.io", "judge"), ("a@x.io", "admin")):
            # A fresh context per role avoids persistent storage, previous role state,
            # and browser-specific reload/cache races. Exercise the actual login form.
            context.close()
            context = b.new_context(viewport={"width": 1280, "height": 900})
            page = context.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base + "/")
            page.get_by_label("Email").fill(email)
            page.get_by_label("Password").fill(PW)
            page.get_by_role("button", name="Sign in", exact=True).click()
            try:
                page.wait_for_selector(".topbar")
            except Exception as exc:
                raise RuntimeError(f"Accessibility role login failed for {tag}: {page.locator('body').inner_text()[:500]}") from exc
            schemes = ("light", "dark") if tag == "hunter" else ("dark",)
            for scheme in schemes:
                page.emulate_media(color_scheme=scheme)
                page.wait_for_timeout(100)
                axe(f"dashboard/{tag}/{scheme}")
                for r in routes() + (["execution"] if tag != "hunter" else []):
                    page.evaluate("r => { location.hash = '#/' + r }", r)
                    page.wait_for_timeout(120)
                    axe(f"{tag}/{scheme}/{r}")
        context.close()
        b.close()
    srv.shutdown()

    total = sum(v["nodes"] for v in results["by_rule"].values())
    print(json.dumps({"pages_audited": results["pages"], "rules_violated": len(results["by_rule"]),
                      "violating_nodes": total, "page_errors": errors}, indent=1))
    for k, v in sorted(results["by_rule"].items(), key=lambda kv: -kv[1]["nodes"]):
        print(f'  {k} ({v["impact"]}) — {v["nodes"]} nodes on {v["pages"]} pages · e.g. {v["sample_page"]}: {v["sample_target"]}')
    if out_json:
        with open(out_json, "w", encoding="utf-8") as fh:
            json.dump(results, fh, indent=1)
        print("wrote", out_json)
    return 1 if results["by_rule"] or errors else 0


if __name__ == "__main__":
    sys.exit(main())
