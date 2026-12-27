import os,tempfile,unittest,pathlib,app
os.environ.setdefault("BUGYTHON_KEY_PASS","test-pass")
M=dict(av="N",ac="L",pr="N",ui="N",s="U",c="H",i="H",a="H")
class F(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.mkdtemp(); app.KEY_PATH=self.d+"/k"
        s=self.s=app.STORE=app.Store(self.d+"/db")
        for e,r in (("s@x","sponsor"),("h@x","hunter")): s.create_user(e,"pw123456",r)
        self.sp,self.h=(dict(s.db.execute("SELECT * FROM users WHERE email=?",(e,)).fetchone()) for e in ("s@x","h@x"))
    def flow(self):
        s=self.s; s.create_challenge(self.sp,"A","t","Web","lab.test",100); s.approve("A"); s.join(self.h,"A")
        s.submit(self.h,"A","x","XSS","/q","lab.test",M); s.triage({"id":9,"role":"admin","tenant":""},1,"validated",5)
        return s.export("s@x")["events"]
    def ok(self,ev,full): return app.verify_events(ev,None,len(full),full[-1]["sha256"])
    def test_f01_f02_complete_history(self):
        ev=self.flow()
        self.assertEqual([e["payload"]["type"] for e in ev],["authorization","enrollment","submission","decision"])
        self.assertTrue(self.ok(ev,ev))
        for i in range(4): self.assertFalse(self.ok(ev[:i]+ev[i+1:],ev))
    def test_f04_revoked_between_processes(self):
        import threading
        app.public_hex(); done=[]
        with app.keys.locked(app.KEY_PATH):
            t=threading.Thread(target=lambda:done.append(app.rotate_key())); t.start(); t.join(.3); self.assertEqual(done,[])
        t.join(); self.assertEqual(len(done),1)
    def test_f05_stale_lock_file(self):
        app.public_hex(); pathlib.Path(app.KEY_PATH+".lock.db").touch(); app.rotate_key()
    def test_f06_f07_version_and_kid(self):
        kid,key=app.keys.active(app.KEY_PATH)
        for p in ({"v":99,"kid":kid},{"v":2}):
            raw=app.canonical(p).encode()
            self.assertFalse(app.verify_receipt({"payload":p,"sha256":app.hashlib.sha256(raw).hexdigest(),"signature":key.sign(raw).hex()}))
    def test_f08_create_is_atomic(self):
        self.s.db.execute("DROP TABLE audit"); self.s.db.commit()
        with self.assertRaises(Exception): self.s.create_challenge(self.sp,"A","t","Web","lab.test",100)
        self.assertEqual(self.s.db.execute("SELECT COUNT(*) FROM challenges").fetchone()[0],0)
    def test_f09_strict_pool(self):
        for bad in (-1,1.5,True,"10"):
            with self.assertRaises(ValueError): self.s.create_challenge(self.sp,"A","t","Web","lab.test",bad)
