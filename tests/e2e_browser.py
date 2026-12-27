"""Chromium end-to-end test: python3 e2e_browser.py (needs playwright)."""
import os,sys,tempfile,threading
os.environ.setdefault("BUGYTHON_KEY_PASS","test-pass")
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"backend"))
import app,server
from playwright.sync_api import sync_playwright, expect
d=tempfile.mkdtemp(); app.KEY_PATH=d+"/k"; s=app.STORE=app.Store(d+"/db")
s.create_user("s@x.io","pw123456","sponsor"); s.create_user("j@x.io","pw123456","judge","s@x.io")
srv=server.ThreadingHTTPServer(("127.0.0.1",0),server.Web); threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(); errors=[]; g.on("pageerror",lambda e:errors.append(str(e)))
    g.goto(f"http://127.0.0.1:{srv.server_port}/")
    def msg(t): expect(g.locator("#msg")).to_have_text(t)
    def click(n): g.get_by_role("button",name=n,exact=True).click()
    def fill(n,v): g.locator(f'[name="{n}"]').first.fill(v)
    def login(e,button="Sign in"):
        fill("email",e); fill("password","pw123456"); click(button)
    def out(): click("Sign out"); msg("Signed out")
    login("s@x.io")
    for k,v in dict(cid="A",title="Lab",track="Web",scope="lab.test",pool_inr="100").items(): fill(k,v)
    click("Publish challenge"); msg("Challenge published"); s.approve("A"); out()
    login("h@x.io","Create hunter account"); click("Join"); msg("Joined A")
    for k,v in dict(challenge_id="A",title="Reflected input",vtype="XSS",endpoint="/q",target="lab.test").items(): fill(k,v)
    click("Submit report"); msg("Report submitted"); out()
    login("j@x.io"); fill("amount_inr","50"); click("Record decision"); msg("Decision recorded"); out()
    login("s@x.io"); fill("commit","abc1234"); click("Record fix"); msg("Fix recorded"); out()
    login("j@x.io"); click("Retest passed"); msg("Retest recorded"); out()
    login("h@x.io"); click("Get credential"); msg("Credential placed in the verify box"); click("Verify receipt"); msg("Signature valid")
    g.set_viewport_size({"width":375,"height":800})
    wide=g.evaluate("document.documentElement.scrollWidth>innerWidth")
    b.close()
srv.shutdown()
print("browser workflow passed; page errors:",errors,"; sideways scroll at 375px:",wide); sys.exit(1 if errors else 0)
