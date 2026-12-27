import os,json,tempfile,unittest,app
os.environ.setdefault("BUGYTHON_KEY_PASS","test-pass")
M=dict(av="N",ac="L",pr="N",ui="N",s="U",c="H",i="H",a="H")
class E(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.mkdtemp(); app.KEY_PATH=self.d+"/k"
        s=self.s=app.STORE=app.Store(self.d+"/db")
        for e,r in (("s@x","sponsor"),("h@x","hunter")): s.create_user(e,"pw123456",r)
        self.sp,self.h=(dict(s.db.execute("SELECT * FROM users WHERE email=?",(e,)).fetchone()) for e in ("s@x","h@x"))
        s.create_challenge(self.sp,"A","t","Web","lab.test",100)
    def status(self): return self.s.db.execute("SELECT status FROM challenges").fetchone()[0]
    def sub(self,n="x"): return self.s.submit(self.h,"A",n,"XSS","/"+n,"lab.test",M)["receipt"]
    def ready(self): self.s.approve("A"); self.s.join(self.h,"A")
    def test_e01_core_creates_pending(self): self.assertEqual(self.status(),"pending")
    def test_e02_live_without_authorization_denied(self):
        self.s.db.execute("UPDATE challenges SET status='live'"); self.s.db.execute("INSERT OR IGNORE INTO joins VALUES(?,'A')",(self.h["id"],)); self.s.db.commit()
        with self.assertRaises(PermissionError): self.sub()
    def test_e02_altered_scope_denied(self):
        self.ready(); self.s.db.execute("UPDATE challenges SET scope='other.test'"); self.s.db.commit()
        with self.assertRaises(PermissionError): self.sub()
    def test_e04_upgrade_requalifies(self):
        self.s.db.execute("UPDATE challenges SET status='live'"); self.s.db.execute("PRAGMA user_version=1")
        self.s.db.execute("DROP TABLE IF EXISTS meta"); self.s.db.commit()
        app.Store(self.d+"/db"); self.assertEqual(self.status(),"pending")
    def test_e05_passphrase_required(self):
        from unittest.mock import patch
        app.KEY_PATH=self.d+"/n"
        with patch.dict(os.environ,{},clear=True), self.assertRaises(ValueError): app.public_hex()
    def test_e07_e08_genesis_and_empty(self):
        self.ready(); c=[self.sub("a"),self.sub("b")]
        self.assertFalse(app.verify_chain(c[1:])); self.assertFalse(app.verify_chain([]))
    def test_e10_key_id_bound(self):
        self.ready(); r=self.sub(); p=dict(r["payload"],kid="0"*16)
        raw=app.canonical(p).encode(); key=app.keys.active(app.KEY_PATH)[1]
        self.assertFalse(app.verify_receipt({"payload":p,"sha256":app.hashlib.sha256(raw).hexdigest(),"signature":key.sign(raw).hex()}))
    def test_e09_bundle_has_decisions(self):
        self.ready(); self.sub(); self.s.triage({"id":99,"role":"admin","tenant":""},1,"validated",5)
        b=self.s.export("s@x"); self.assertEqual(len(b["decisions"]),1); self.assertTrue(app.verify_bundle(b))
        b["submissions"]=[]; self.assertFalse(app.verify_bundle(b))
    def test_e14_alias_survives_rotation(self):
        a=self.s.alias(self.h["id"]); app.rotate_key(); self.assertEqual(a,self.s.alias(self.h["id"]))
