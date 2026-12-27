import os, sys, unittest, copy
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from osrp.receipt import *
POLICY={"policy_id":"p1","allowed_domains":["sandbox.example"],"allowed_path_prefixes":["/api/"],
 "allowed_methods":["GET","POST"],"prohibited_actions":["dos"],"not_before":100,"not_after":2000000000}
class T(unittest.TestCase):
    def setUp(self): self.k=keygen()
    def receipt(self):
        return make_receipt("vulnerability",self.k["seed_hex"],{
          "authorization":{"policy_digest":scope_digest(POLICY)},
          "target":{"identity":"api.sandbox.example"},"evidence":{"artifact_sha256":"b"*64},
          "researcher":pseudonym("hunter1","salt"),
          "severity":{"cvss_vector":"CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H","score":9.8}},issued_at=1700000000)
    def test_ed25519_rfc8032_vector(self):
        seed=bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
        self.assertEqual(ed25519_public_key(seed).hex(),
          "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
        sig=ed25519_sign(seed,b"")
        self.assertEqual(sig.hex(),
          "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
          "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
        self.assertTrue(ed25519_verify(ed25519_public_key(seed),b"",sig))
    def test_receipt_verify_and_tamper(self):
        r=self.receipt(); self.assertEqual(verify_receipt(r),(True,[]))
        bad=copy.deepcopy(r); bad["payload"]["severity"]["score"]=1.0
        self.assertFalse(verify_receipt(bad)[0])
        bad2=copy.deepcopy(r); bad2["signature_hex"]="00"*64
        self.assertFalse(verify_receipt(bad2)[0])
    def test_scope_fail_closed(self):
        self.assertTrue(evaluate_scope(POLICY,"https://api.sandbox.example/api/x","GET",now=1000)["allowed"])
        for target,method,action,now in [
          ("https://evil.example/api/x","GET","test",1000),
          ("https://api.sandbox.example/admin","GET","test",1000),
          ("https://api.sandbox.example/api/x","DELETE","test",1000),
          ("https://api.sandbox.example/api/x","GET","dos",1000),
          ("https://api.sandbox.example/api/x","GET","test",50)]:
            self.assertFalse(evaluate_scope(POLICY,target,method,action,now=now)["allowed"],target)
        self.assertFalse(evaluate_scope(None,"https://api.sandbox.example/api/x")["allowed"])
    def test_evidence_gate_rejects_ai_slop(self):
        weak={"title":"Critical bug found by AI","target":"x"}
        self.assertFalse(evidence_gate(weak)["accepted_for_triage"])
        strong={"title":"IDOR","target":"api.sandbox.example","steps":["login as A","request order of B"],
          "expected":"403","actual":"200 with B data","evidence_sha256":"c"*64,
          "environment":"sandbox v1","impact":"data exposure",
          "cvss_vector":"CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N","human_verified":True}
        self.assertEqual(evidence_gate(strong)["score"],100)
        self.assertTrue(evidence_gate(strong)["accepted_for_triage"])
    def test_adjudication_appeal_remediation_chain(self):
        r=self.receipt()
        adj=adjudication_receipt(self.k["seed_hex"],r["receipt_hash"],"validated","judge:1","replayed in sandbox",r["receipt_hash"])
        self.assertTrue(verify_receipt(adj)[0])
        appeal=make_receipt("appeal",self.k["seed_hex"],{"original_receipt_hash":r["receipt_hash"],
          "adjudication_hash":adj["receipt_hash"],"grounds":"severity dispute"},adj["receipt_hash"])
        self.assertTrue(verify_receipt(appeal)[0])
        fix=remediation_receipt(self.k["seed_hex"],r["receipt_hash"],"abc1234def","passed",adj["receipt_hash"])
        self.assertTrue(verify_receipt(fix)[0])
        with self.assertRaises(ValueError):
            remediation_receipt(self.k["seed_hex"],r["receipt_hash"],"not-a-sha","passed")
    def test_replay_package_tamper(self):
        pkg=make_replay_package("d"*64,{"image":"sandbox:1","seed":42},
            [{"step":"request","method":"GET","path":"/api/orders/1"}],"e"*64)
        self.assertTrue(verify_replay_package(pkg))
        pkg["steps"][0]["path"]="/admin"; self.assertFalse(verify_replay_package(pkg))
    def test_ai_decision_and_credential_receipts(self):
        ai=make_receipt("ai_decision",self.k["seed_hex"],{"model":"local-model","prompt_sha256":"f"*64,
          "output_sha256":"1"*64,"human_approver":"judge:1"})
        cred=make_receipt("credential",self.k["seed_hex"],{"researcher":pseudonym("hunter1","salt"),
          "achievement":"validated critical","evidence_receipt_hash":"2"*64})
        self.assertTrue(verify_receipt(ai)[0]); self.assertTrue(verify_receipt(cred)[0])
if __name__=="__main__": unittest.main()
