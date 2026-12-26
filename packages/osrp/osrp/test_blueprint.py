import os, sys, json, subprocess, unittest
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,ROOT)
from osrp.jcs import canonicalize
from osrp.receipt import make_receipt, verify_receipt, keygen
from osrp.trust import TrustStore, rotation_receipt, make_checkpoint, verify_checkpoint_chain, merkle_root
from osrp.cvss4 import parse_cvss4, cvss4_score
class T(unittest.TestCase):
    def test_jcs(self):
        self.assertEqual(canonicalize({"b":1,"a":[True,None,4.5]}),b'{"a":[true,null,4.5],"b":1}')
        self.assertEqual(canonicalize({"n":1e30}),b'{"n":1e+30}')
        self.assertEqual(canonicalize({"n":0.002}),b'{"n":0.002}')
        self.assertEqual(canonicalize({"s":"a\nb"}),b'{"s":"a\\nb"}')
    def test_vectors(self):
        v=json.load(open(os.path.join(ROOT,"protocol","test-vectors.json")))
        self.assertTrue(verify_receipt(v["positive"][0]["receipt"])[0])
        self.assertFalse(verify_receipt(v["negative"][0]["receipt"])[0])
    def test_trust_unknown_revoked_rotation(self):
        k1=keygen(); k2=keygen(); store=TrustStore()
        r=make_receipt("vulnerability",k1["seed_hex"],{"x":1},issued_at=1000)
        self.assertFalse(store.verify_trusted(r)["trusted"])
        kid=store.trust(k1["public_key_hex"])
        self.assertTrue(store.verify_trusted(r)["trusted"])
        rot=rotation_receipt(k1["seed_hex"],k2["public_key_hex"],issued_at=2000)
        ok,info=store.apply_rotation(rot); self.assertTrue(ok)
        r2=make_receipt("vulnerability",k2["seed_hex"],{"x":2},issued_at=3000)
        self.assertTrue(store.verify_trusted(r2)["trusted"])
        store.revoke(info[0],2500)
        self.assertFalse(store.verify_trusted(r2)["trusted"])
    def test_checkpoint_chain_and_rollback(self):
        k=keygen()
        c1=make_checkpoint(k["seed_hex"],["a"*64,"b"*64],1,issued_at=1000)
        c2=make_checkpoint(k["seed_hex"],["c"*64],2,c1["receipt_hash"],issued_at=2000)
        self.assertTrue(verify_checkpoint_chain([c1,c2])[0])
        self.assertFalse(verify_checkpoint_chain([c2,c1])[0])
        self.assertEqual(len(merkle_root(["a"*64])),64)
    def test_cvss4_parser(self):
        m=parse_cvss4("CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N")
        self.assertEqual(m["AV"],"N")
        with self.assertRaises(ValueError): parse_cvss4("CVSS:4.0/AV:X")
        with self.assertRaises(NotImplementedError): cvss4_score("CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N")
    def test_manifest_counts(self):
        for name,count in [("modules",40),("engines",12),("domains",16),("gaps",20)]:
            data=json.load(open(os.path.join(ROOT,"manifests",name+".json")))
            self.assertEqual(data["count"],count)
    def test_sbom_and_openapi(self):
        sbom=json.load(open(os.path.join(ROOT,"release","sbom.cdx.json")))
        self.assertEqual(sbom["bomFormat"],"CycloneDX")
        api=json.load(open(os.path.join(ROOT,"docs","openapi.json")))
        self.assertEqual(api["openapi"],"3.1.0"); self.assertIn("/submit",api["paths"])
    def test_mcp(self):
        req="\n".join([json.dumps({"jsonrpc":"2.0","id":1,"method":"tools/list"}),
          json.dumps({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{
            "name":"evidence_gate","arguments":{"report":{"title":"x"}}}})])
        out=subprocess.run([sys.executable,os.path.join(ROOT,"mcp","server.py")],
            input=req,capture_output=True,text=True)
        lines=[json.loads(x) for x in out.stdout.strip().splitlines()]
        self.assertEqual(len(lines[0]["result"]["tools"]),3)
        self.assertIn("accepted_for_triage",lines[1]["result"]["content"][0]["text"])
if __name__=="__main__": unittest.main()
