import os
os.environ.setdefault("BUGYTHON_KEY_PASS","test-pass")
import json,os,tempfile,threading,unittest,urllib.request as u
from http.server import ThreadingHTTPServer
import app,server
M=dict(av="N",ac="L",pr="N",ui="N",s="U",c="H",i="H",a="H")
PW="pw123456"

class Sec(unittest.TestCase):
    def setUp(self):
        self.path=os.path.join(tempfile.mkdtemp(),"t.db")
        app.KEY_PATH=self.path+".key"; app.RATE.clear()
        s=self.s=app.STORE=app.Store(self.path)
        for e,r,t in (("sp@x.io","sponsor",None),("h@x.io","hunter",None),("j@x.io","judge","sp@x.io")): s.create_user(e,PW,r,t)
        self.srv=ThreadingHTTPServer(("127.0.0.1",0),server.Web)
        threading.Thread(target=self.srv.serve_forever,daemon=True).start()
        self.sp,self.h,self.j=(s.login(e+"@x.io",PW) for e in ("sp","h","j"))
        s.create_challenge(s.user_for_token(self.sp),"A","t","Web","lab.test",100); s.approve("A")
    def tearDown(self): self.srv.shutdown(); self.srv.server_close()
    def q(self,p,b=None,t=None):
        r=u.Request(f"http://127.0.0.1:{self.srv.server_port}{p}",None if b is None else json.dumps(b).encode(),{"Authorization":"Bearer "+t} if t else {})
        try:
            with u.urlopen(r) as x: return x.status,json.loads(x.read())
        except u.HTTPError as e: return e.code,json.loads(e.read())
    def report(self,title="x"):
        self.q("/join",{"challenge_id":"A"},self.h)
        return self.q("/submit",dict(cid="A",title=title,vtype="XSS",endpoint="/q",target="lab.test",metrics=M),self.h)[1]
    def decide(self,i=1,amount=50): return self.q("/triage",dict(submission_id=i,decision="validated",amount_inr=amount),self.j)

    def test_n01_no_second_server(self):
        self.assertNotIn("serve_forever",__import__("pathlib").Path(app.__file__).read_text())
    def test_n02_no_self_service_sponsor(self):
        self.assertEqual(self.q("/register",dict(email="e@x.io",password=PW,role="sponsor"))[0],403)
    def test_n03_no_join_after_deadline(self):
        self.s.db.execute("UPDATE challenges SET deadline=0"); self.s.db.commit()
        self.assertNotEqual(self.q("/join",{"challenge_id":"A"},self.h)[0],200)
        self.assertEqual(self.q("/challenges",t=self.h)[1],[])
    def test_n04_challenges_tenant_scoped(self):
        self.s.create_user("o@x.io",PW,"sponsor")
        self.assertEqual(self.q("/challenges",t=self.s.login("o@x.io",PW))[1],[])
    def test_n05_strict_integer_reward(self):
        self.report()
        for bad in (10.9,True,"10"): self.assertEqual(self.decide(amount=bad)[0],400)
    def test_n06_no_duplicate_oracle(self):
        self.report(); self.assertNotIn("possible_duplicate",self.report())
    def test_n07_no_email_on_leaderboard(self):
        self.report(); self.decide()
        self.assertTrue(self.q("/leaderboard")[1][0]["email"].startswith("hunter-"))
    def test_n08_logout_revokes(self):
        self.q("/logout",{},self.h); self.assertEqual(self.q("/me",t=self.h)[0],401)
    def test_n09_rate_limit_survives_restart(self):
        for _ in range(10): self.q("/login",dict(email="h@x.io",password="bad"))
        app.RATE.clear(); app.STORE=app.Store(self.path)
        self.assertEqual(self.q("/login",dict(email="h@x.io",password="bad"))[0],429)
    def test_n10_errors_sanitized(self):
        self.assertEqual(self.q("/login",{})[1],{"error":"invalid request"})
    def test_n11_signed_decision_linked(self):
        r=self.report(); self.decide()
        d=json.loads(self.q("/submissions",t=self.h)[1][0]["decision_receipt"])
        self.assertTrue(app.verify_receipt(d))
        self.assertEqual(d["payload"]["submission_sha256"],r["receipt"]["sha256"])
    def test_n12_concurrent_pool(self):
        self.report("a"); self.report("b")
        judge=self.s.user_for_token(self.j); gate=threading.Barrier(2); won=[]
        def run(i):
            st=app.Store(self.path); gate.wait()
            try: st.triage(judge,i,"validated",100); won.append(i)
            except Exception: pass
        ts=[threading.Thread(target=run,args=(i,)) for i in (1,2)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(len(won),1)
    def test_b08_scope_needs_approval(self):
        self.q("/challenges",dict(cid="N",title="t",track="Web",scope="lab.test",pool_inr=1),self.sp)
        self.assertNotEqual(self.q("/join",{"challenge_id":"N"},self.h)[0],200)
        self.s.approve("N"); self.assertEqual(self.q("/join",{"challenge_id":"N"},self.h)[0],200)
        r=self.q("/submit",dict(cid="N",title="x",vtype="XSS",endpoint="/q",target="lab.test",metrics=M),self.h)[1]["receipt"]
        self.assertTrue(r["payload"]["authorization_sha256"])
