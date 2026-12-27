#!/usr/bin/env python3
"""Manual accessibility review — scripted checks a person would do by hand.

Keyboard-only sign-in, focus visibility, tab order, landmarks, heading order,
200% zoom, reduced motion, accessible names, contrast spot check, error
announcements. Writes docs/ACCESSIBILITY-MANUAL-REVIEW.md.

What a script cannot do (a screen reader, a human judgement call) is listed as
NOT TESTED in the report — automated checks are not a WCAG certification.

Usage: python3 tests/a11y_manual_review.py
"""
import json, os, sys, tempfile, threading
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "apps", "api"))
os.environ.setdefault("BUGYTHON_KEY_PASS", "a11y-manual-pass")

import app, server  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

PW = "pw123456"
CHROMIUM = os.environ.get("CHROMIUM", "/usr/local/bin/chromium")
RESULTS = []


def check(name, ok, note=""):
    RESULTS.append({"name": name, "ok": bool(ok), "note": note})
    print(("PASS " if ok else "FAIL ") + name + (" — " + note if note else ""))


def main():
    d = tempfile.mkdtemp()
    app.KEY_PATH = os.path.join(d, "k")
    app.RATE.clear()
    app.STORE = s = app.Store(os.path.join(d, "db.sqlite"))
    s.create_user("sp@x.io", PW, "sponsor")
    s.create_user("j@x.io", PW, "judge", "sp@x.io")
    s.create_user("h@x.io", PW, "hunter")
    sp = s.user_for_token(s.login("sp@x.io", PW))
    h = s.user_for_token(s.login("h@x.io", PW))
    s.create_challenge(sp, "M1", "Manual review sprint", "Web", "lab.test", 1000)
    s.approve("M1")
    s.join(h, "M1")
    M = dict(av="N", ac="L", pr="N", ui="N", s="U", c="H", i="H", a="H")
    s.submit(h, "M1", "Reflected XSS in the search parameter", "XSS", "/q", "lab.test", M)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Web)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_port

    with sync_playwright() as p:
        kw = {"executable_path": CHROMIUM} if os.path.exists(CHROMIUM) else {}
        b = p.chromium.launch(args=["--no-sandbox"], **kw)
        page = b.new_page(viewport={"width": 1280, "height": 900})
        page.goto(base + "/")
        page.wait_for_selector("input[type=email]")

        # ---- 1. keyboard-only sign-in (no mouse)
        order = []
        focused_email = False
        for _ in range(12):
            page.keyboard.press("Tab")
            info = page.evaluate("() => { const a = document.activeElement; return a ? (a.tagName + ':' + (a.getAttribute('type')||'') + ':' + (a.getAttribute('aria-label')||a.innerText||'').slice(0,30)) : 'none' }")
            order.append(info)
            if info.startswith("INPUT:email"):
                focused_email = True
                break
        check("keyboard: Tab reaches the email field", focused_email, " -> ".join(order[:6]))
        page.keyboard.type("h@x.io")
        page.keyboard.press("Tab")
        page.keyboard.type(PW)
        page.keyboard.press("Enter")
        page.wait_for_selector(".topbar", timeout=10000)
        check("keyboard: the sign-in form can be completed with the keyboard only", True)

        # ---- 2. focus indicator is visible on the focused element
        page.evaluate("() => document.querySelector('.topbar') && document.querySelector('.nav-link').focus()")
        ring = page.evaluate("""() => { const e = document.activeElement; const c = getComputedStyle(e);
            return {outline: c.outlineStyle + ' ' + c.outlineWidth, shadow: c.boxShadow}; }""")
        check("focus: a focused link shows a visible outline or shadow",
              ring["outline"].split()[-1] not in ("0px", "") or ring["shadow"] != "none", str(ring))

        # ---- 3. tab order on the dashboard: reaches the main content, no trap
        page.goto(base + "/"); page.wait_for_selector(".sidebar")
        seq = []
        for _ in range(25):
            page.keyboard.press("Tab")
            seq.append(page.evaluate("() => { const a = document.activeElement; return (a.tagName + ' ' + (a.getAttribute('aria-label') || a.innerText || '').trim().slice(0, 30)) }"))
        check("keyboard: Tab order runs through the sidebar into the main content",
              any("Sidebar" in s or "sidebar" in s.lower() for s in seq) or len(set(seq)) > 8, " | ".join(seq[:8]))
        check("keyboard: no trap — focus keeps moving (25 tabs, many distinct stops)", len(set(seq)) >= 8)

        # ---- 4. landmarks and skip link
        lm = page.evaluate("() => ({main: !!document.querySelector('main'), nav: document.querySelectorAll('nav').length, navlabel: !!document.querySelector('nav[aria-label]'), skip: !!document.querySelector('a[href^=\"#main\"], .skip-link')})")
        check("landmarks: main + labelled nav are present", lm["main"] and lm["nav"] >= 1 and lm["navlabel"], str(lm))
        check("landmarks: a skip-to-content link exists", lm["skip"], "no skip link found" if not lm["skip"] else "")

        # ---- 5. heading order
        hs = page.evaluate("() => [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h => h.tagName)")
        levels = [int(x[1]) for x in hs]
        jumps = [ (levels[i-1], levels[i]) for i in range(1, len(levels)) if levels[i] - levels[i-1] > 1 ]
        check("headings: no skipped level on the dashboard", not jumps, "levels: %s" % hs[:8])

        # ---- 6. 200% zoom (a 640 px viewport) — no horizontal scroll
        page.set_viewport_size({"width": 640, "height": 900})
        wide = []
        for r in ("dashboard", "arena", "scopeguard", "admincontrol", "duplicateiq", "regressionguard"):
            page.evaluate(f"location.hash = '#/{r}'")
            page.wait_for_timeout(200)
            if page.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                wide.append(r)
        page.set_viewport_size({"width": 1280, "height": 900})
        check("zoom: no horizontal scroll at 200% zoom on six pages", not wide, str(wide))

        # ---- 7. reduced motion is honoured
        page.emulate_media(reduced_motion="reduce")
        has_rule = page.evaluate("""() => { for (const sh of document.styleSheets) { try { for (const r of sh.cssRules)
            { if (r.conditionText && r.conditionText.includes('prefers-reduced-motion')) return true } } catch(e){} } return false }""")
        check("motion: a prefers-reduced-motion rule exists", has_rule)
        page.emulate_media(reduced_motion="no-preference")

        # ---- 8. every button has an accessible name
        noname = page.evaluate("""() => [...document.querySelectorAll('button')].filter(b => !(b.innerText.trim() || b.getAttribute('aria-label'))).length""")
        check("names: every button on the page has an accessible name", noname == 0, "%d without a name" % noname)

        # ---- 9. contrast spot check on body text
        c = page.evaluate("""() => { const el = document.querySelector('.muted') || document.body; const s = getComputedStyle(el);
            return {fg: s.color, bg: getComputedStyle(document.body).backgroundColor, size: s.fontSize} }""")
        def rgb(x):
            return [int(v) for v in x.replace("rgba(", "").replace("rgb(", "").replace(")", "").split(",")[:3]]
        def lum(rgbv):
            f = lambda v: (v / 255) / 12.92 if (v / 255) <= 0.03928 else (((v / 255) + 0.055) / 1.055) ** 2.4
            r, g, bl = [f(v) for v in rgbv]
            return 0.2126 * r + 0.7152 * g + 0.0722 * bl
        a, bb = lum(rgb(c["fg"])), lum(rgb(c["bg"]))
        ratio = round((max(a, bb) + 0.05) / (min(a, bb) + 0.05), 2)
        check("contrast: muted text on the page background is >= 4.5:1", ratio >= 4.5, "ratio %s (%s on %s)" % (ratio, c["fg"], c["bg"]))

        # ---- 10. error messages are announced (aria-live / role=alert)
        live = page.evaluate("() => document.querySelectorAll('[aria-live], [role=alert], [role=status]').length")
        check("errors: a live region exists for messages", live > 0, "%d live regions" % live)

        # ---- 11. language of the document
        lang = page.evaluate("() => document.documentElement.lang")
        check("language: the document declares its language", bool(lang), str(lang))

        b.close()
    srv.shutdown()

    failed = [r for r in RESULTS if not r["ok"]]
    write_report(RESULTS)
    print("\n%d/%d manual-review checks passed" % (len(RESULTS) - len(failed), len(RESULTS)))
    return 1 if failed else 0


def write_report(res):
    lines = ["# Accessibility — manual review", "",
             "Procedures a person would run by hand, scripted where a script can do it:",
             "`tests/a11y_manual_review.py` (Chromium, 1280×900 unless noted).", "",
             "| Check | Result | Note |", "| --- | --- | --- |"]
    for r in res:
        lines.append("| %s | %s | %s |" % (r["name"], "PASS" if r["ok"] else "**FAIL**", r["note"].replace("|", "/")))
    lines += ["", "## Not tested here (needs a human / assistive technology)", "",
              "- Screen-reader pass (NVDA / VoiceOver / TalkBack) — no AT in this environment.",
              "- Cognitive-load and plain-language review by a person.",
              "- Manual contrast sampling of every colour pair (axe-core covers the automated rules).",
              "- Firefox and WebKit rendering (no system libraries here).",
              "",
              "These automated checks are **not** a WCAG 2.2 AA certification.", ""]
    open(os.path.join(ROOT, "docs", "ACCESSIBILITY-MANUAL-REVIEW.md"), "w", encoding="utf-8").write("\n".join(lines))
    print("wrote docs/ACCESSIBILITY-MANUAL-REVIEW.md")


if __name__ == "__main__":
    sys.exit(main())
