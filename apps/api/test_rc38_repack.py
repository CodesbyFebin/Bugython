"""Real disposable TSA regression tests. No external trust claim."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from rc38_repack import repack, sha

class Repacker(unittest.TestCase):
    def test_real_tsa_and_rejections(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            def run(*args):
                subprocess.run(["openssl", *args], cwd=d, check=True, capture_output=True)
            def root(name):
                run("req","-x509","-newkey","rsa:2048","-nodes","-days","2",
                    "-subj","/CN="+name,"-keyout",name+".key","-out",name+".pem",
                    "-addext","basicConstraints=critical,CA:TRUE",
                    "-addext","keyUsage=critical,keyCertSign,cRLSign")
            root("root"); root("other")
            run("req","-new","-newkey","rsa:2048","-nodes","-subj","/CN=Local TSA",
                "-keyout","tsa.key","-out","tsa.csr")
            (d/"extensions").write_text("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=critical,timeStamping\n")
            run("x509","-req","-in","tsa.csr","-CA","root.pem","-CAkey","root.key","-CAcreateserial",
                "-days","1","-sha256","-extfile","extensions","-out","tsa.pem")
            b=d/"bundle"; b.mkdir()
            for name, content in {"README.md":"fixture", "signed-events.json":"[]",
                 "checkpoint-receipt.json":"{}", "authorized-ed25519-keys.json":"[]"}.items():
                (b/name).write_text(content)
            (d/"serial").write_text("01\n")
            (d/"tsa.cnf").write_text("[tsa]\ndefault_tsa=tsa_config\n[tsa_config]\nserial=serial\nsigner_cert=tsa.pem\nsigner_key=tsa.key\nsigner_digest=sha256\ndefault_policy=1.2.3.4.1\ndigests=sha256\naccuracy=secs:1\nordering=no\ntsa_name=yes\ness_cert_id_chain=no\n")
            run("ts","-query","-data","bundle/checkpoint-receipt.json","-sha256","-cert","-out","bundle/checkpoint.tsq")
            run("ts","-reply","-config","tsa.cnf","-queryfile","bundle/checkpoint.tsq","-out","reply.tsr")
            policy={"checkpoint_sha256":sha(b/"checkpoint-receipt.json"),
                    "public_key_list_sha256":sha(b/"authorized-ed25519-keys.json"),
                    "artifact_sha256":{"signed-events.json":sha(b/"signed-events.json")},
                    "maximum_permitted_timestamp_age_seconds":86400}
            (b/"policy.json").write_text(json.dumps(policy))
            out=d/"result.zip"; ca=d/"root.pem"; reply=d/"reply.tsr"
            original={p.name:sha(p) for p in b.iterdir()}
            repack(b,reply,ca,out,sha(ca))
            self.assertEqual(original,{p.name:sha(p) for p in b.iterdir()})
            self.assertTrue(reply.exists()); self.assertTrue(ca.exists())
            with zipfile.ZipFile(out) as z:
                m=json.loads(z.read("MANIFEST.json"))["files"]
                self.assertEqual(set(m),set(z.namelist())-{"MANIFEST.json"})
                for n,v in m.items():
                    self.assertEqual(v["sha256"],hashlib.sha256(z.read(n)).hexdigest())
                    self.assertEqual(v["bytes"],len(z.read(n)))
                p=json.loads(z.read("policy.json"))
                self.assertIsNone(p["external_tsa"]["obtained_outside_the_signing_host"])
                self.assertFalse(p["independent_custody_verified"])
                self.assertIn(b"Verification: OK",z.read("verification.log"))
                self.assertIn(b"openssl_exit_code: 0",z.read("verification.log"))
            output_hash=sha(out)
            for supplied in (None,"0"*64):
                with self.subTest(pin=supplied), self.assertRaises(ValueError):
                    repack(b,reply,ca,out,supplied)
            # Even with the actual root installed as a default, a wrong pinned
            # root must be rejected; token certificates cannot become anchors.
            with patch.dict(os.environ,{"SSL_CERT_FILE":str(ca),"SSL_CERT_DIR":str(d)}):
                with self.assertRaisesRegex(ValueError,"openssl ts failed"):
                    repack(b,reply,d/"other.pem",out,sha(d/"other.pem"))
            self.assertEqual(output_hash,sha(out))
            (b/"signed-events.json").write_text("[1]")
            with self.assertRaisesRegex(ValueError,"signed-events"):
                repack(b,reply,ca,out,sha(ca))

if __name__=="__main__":
    unittest.main()
