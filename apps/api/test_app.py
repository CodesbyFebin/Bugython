import os
os.environ.setdefault("BUGYTHON_KEY_PASS","test-pass")
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(__file__))
import app
from app import Store, cvss31, verify_receipt
M=dict(av="N",ac="L",pr="N",ui="N",s="U",c="H",i="H",a="H")
class T(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.NamedTemporaryFile(delete=False); self.tmp.close()
        app.KEY_PATH=self.tmp.name+".key"   # per-test keyring (was the repo default path)
        self.s=Store(self.tmp.name)
        self.sponsor={"id":self.s.create_user("sponsor@x.io","pw123456","sponsor"),"email":"sponsor@x.io","role":"sponsor","tenant":"sponsor@x.io"}
        self.hunter={"id":self.s.create_user("hunter@x.io","pw123456","hunter"),"email":"hunter@x.io","role":"hunter","tenant":"hunter@x.io"}
        self.judge={"id":self.s.create_user("judge@x.io","pw123456","judge","sponsor@x.io"),"email":"judge@x.io","role":"judge","tenant":"sponsor@x.io"}
        self.s.create_challenge(self.sponsor,"BB-1","Test Hunt","Web","sandbox.example",500000); self.s.approve("BB-1")
    def test_cvss_official_vectors(self):
        self.assertEqual(cvss31(**M),9.8)
        self.assertEqual(cvss31(av="N",ac="L",pr="N",ui="R",s="C",c="L",i="L",a="N"),6.1)
        self.assertEqual(cvss31(av="N",ac="L",pr="L",ui="N",s="U",c="H",i="N",a="N"),6.5)
    def test_scope_and_join_enforced(self):
        with self.assertRaises(PermissionError):
            self.s.submit(self.hunter,"BB-1","IDOR","IDOR","/api/orders/1","sandbox.example",M)
        self.s.join(self.hunter,"BB-1")
        with self.assertRaises(PermissionError):
            self.s.submit(self.hunter,"BB-1","IDOR","IDOR","/api/orders/1","evil.example",M)
    def test_receipt_triage_ledger(self):
        self.s.join(self.hunter,"BB-1")
        out=self.s.submit(self.hunter,"BB-1","IDOR on orders","IDOR","/api/orders/{id}","api.sandbox.example",M)
        self.assertTrue(verify_receipt(out["receipt"]))
        bad=dict(out["receipt"]); bad["payload"]=dict(bad["payload"],title="tampered")
        self.assertFalse(verify_receipt(bad))
        with self.assertRaises(PermissionError): self.s.triage(self.hunter,out["id"],"validated",1000)
        res=self.s.triage(self.judge,out["id"],"validated",50000)
        self.assertEqual(res["points"],980)
        with self.assertRaises(ValueError): self.s.triage(self.judge,out["id"],"validated",50000)
        board=[r for r in self.s.leaderboard() if r["email"]=="hunter@x.io"][0]
        self.assertEqual((board["points"],board["earned"]),(980,50000))
    def test_duplicate_candidate(self):
        self.s.join(self.hunter,"BB-1")
        self.s.submit(self.hunter,"BB-1","IDOR on orders","IDOR","/api/orders/{id}","sandbox.example",M)
        out=self.s.submit(self.hunter,"BB-1","IDOR on orders endpoint","IDOR","/api/orders/{id}","sandbox.example",M)
        self.assertTrue(out["possible_duplicate"])
    def test_login(self):
        self.assertTrue(self.s.login("hunter@x.io","pw123456"))
        self.assertIsNone(self.s.login("hunter@x.io","wrong"))
if __name__=="__main__": unittest.main()
