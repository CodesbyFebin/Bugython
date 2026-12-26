import os
os.environ.setdefault("BUGYTHON_KEY_PASS","test-pass")
import json,os,tempfile,unittest,app
M=dict(av="N",ac="L",pr="N",ui="N",s="U",c="H",i="H",a="H")
class T(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.mkdtemp(); app.KEY_PATH=self.d+"/k"
        s=self.s=app.STORE=app.Store(self.d+"/db")
        u=lambda e,r,t=None:s.create_user(e,"pw123456",r,t) and dict(s.db.execute("SELECT * FROM users WHERE email=?",(e,)).fetchone())
        self.a,self.b,self.h=u("a@x","sponsor"),u("b@x","sponsor"),u("h@x","hunter")
        for c,sp in (("A",self.a),("B",self.b)): s.create_challenge(sp,c,"t","Web","lab.test",100); s.approve(c); s.join(self.h,c)
    def sub(self,c,n="x"): return self.s.submit(self.h,c,n,"XSS","/"+n,"lab.test",M)["receipt"]
    def test_b10_tenant_chain(self):
        a1=self.sub("A"); self.sub("B"); self.assertEqual(self.sub("A","y")["payload"]["prev_hash"],a1["sha256"])
    def test_b14_closed_challenge(self):
        self.s.db.execute("UPDATE challenges SET status='closed'"); self.s.db.commit()
        with self.assertRaises(ValueError): self.sub("A")
    def test_c10_judge_needs_sponsor(self):
        with self.assertRaises(ValueError): self.s.create_user("j@x","pw123456","judge","nobody@x")
    def test_c07_jcs_vectors(self):
        self.assertEqual(app.canonical([10.0,1e30,4.5,2e-3,1e-7,1e21,-0.0,333333333.33333329]),
            "[10,1e+30,4.5,0.002,1e-7,1e+21,0,333333333.3333333]")
        self.assertEqual(app.canonical({"\ufb33":1,"\U0001f600":2}),'{"\U0001f600":2,"\ufb33":1}')
    def test_c04_rotate_revoke(self):
        old=self.sub("A"); k=old["payload"]["kid"]; app.rotate_key(); new=self.sub("A","y")
        self.assertNotEqual(new["payload"]["kid"],k)
        self.assertTrue(app.verify_receipt(old) and app.verify_receipt(new))
        app.revoke_key(k); self.assertFalse(app.verify_receipt(old))
    def test_c03_encrypted_key(self):
        from unittest.mock import patch; x=patch.dict(os.environ,{"BUGYTHON_KEY_PASS":"s3cret"}); x.start(); self.addCleanup(x.stop)
        app.KEY_PATH=self.d+"/enc"; self.s.approve("A"); self.sub("A")
        self.assertIn("ENCRYPTED",__import__("pathlib").Path(app.KEY_PATH+".ring").read_text())
    def test_c11_one_key_under_race(self):
        from concurrent.futures import ThreadPoolExecutor as P
        app.KEY_PATH=self.d+"/race"
        with P(8) as p: self.assertEqual(len(set(p.map(lambda _:app.public_hex(),range(16)))),1)
    def test_c12_chain_and_head(self):
        c=[self.sub("A",n) for n in "abc"]; self.assertTrue(app.verify_chain(c,head=c[-1]["sha256"]))
        self.assertFalse(app.verify_chain([c[0],c[2]])); self.assertFalse(app.verify_chain(c[:2],head=c[-1]["sha256"]))
    def test_b20_migration_and_fk(self):
        self.assertEqual(self.s.db.execute("PRAGMA user_version").fetchone()[0],3)
        with self.assertRaises(Exception): self.s.db.execute("INSERT INTO ledger(submission_id,amount_inr) VALUES(999,1)")
