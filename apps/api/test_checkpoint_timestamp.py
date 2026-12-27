"""Actual RFC3161 verification with a disposable local test TSA (not external trust)."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from verify_checkpoint_timestamp import verify


class Timestamp(unittest.TestCase):
    def test_real_signed_timestamp_and_tamper(self):
        # CI runner requires openssl; do not silently mark unavailable as qualified.
        self.assertIsNotNone(shutil.which("openssl"))
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            def run(*args):
                result=subprocess.run(["openssl",*args],cwd=d,capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                return result
            run("req","-x509","-newkey","rsa:2048","-nodes","-days","2","-subj","/CN=Disposable test root",
                "-keyout","root.key","-out","root.pem",
                "-addext","basicConstraints=critical,CA:TRUE",
                "-addext","keyUsage=critical,keyCertSign,cRLSign")
            run("req","-new","-newkey","rsa:2048","-nodes","-subj","/CN=Disposable test TSA",
                "-keyout","tsa.key","-out","tsa.csr")
            (d/"extensions").write_text("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=critical,timeStamping\n")
            run("x509","-req","-in","tsa.csr","-CA","root.pem","-CAkey","root.key","-CAcreateserial",
                "-days","1","-sha256","-extfile","extensions","-out","tsa.pem")
            (d/"checkpoint").write_text('{"test":"harmless checkpoint bytes"}')
            (d/"serial").write_text("01\n")
            (d/"tsa.cnf").write_text("""[tsa]
default_tsa=tsa_config
[tsa_config]
serial=serial
signer_cert=tsa.pem
signer_key=tsa.key
signer_digest=sha256
default_policy=1.2.3.4.1
digests=sha256
accuracy=secs:1
ordering=no
tsa_name=yes
ess_cert_id_chain=no
""")
            run("ts","-query","-data","checkpoint","-sha256","-cert","-out","request.tsq")
            run("ts","-reply","-config","tsa.cnf","-queryfile","request.tsq","-out","response.tsr")
            pin=hashlib.sha256((d/"root.pem").read_bytes()).hexdigest()
            result=verify(d/"checkpoint",d/"response.tsr",d/"root.pem",pin)
            self.assertTrue(result["valid"])
            self.assertFalse(result["independent_custody_verified"])
            with self.assertRaisesRegex(ValueError,"pin mismatch"):
                verify(d/"checkpoint",d/"response.tsr",d/"root.pem","0"*64)
            (d/"checkpoint").write_text("tampered")
            with self.assertRaisesRegex(ValueError,"imprint"):
                verify(d/"checkpoint",d/"response.tsr",d/"root.pem",pin)
