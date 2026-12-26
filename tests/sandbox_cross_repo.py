"""Real loopback HTTP and signing contract against a pinned HackaSandbox checkout.

The recorded receipt is deliberately seeded test evidence; no claim of
container execution or rootless qualification is made by this test.
"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps/api"))
import sandbox_bridge as bridge

class Integration(unittest.TestCase):
    def test_contract(self):
        source = Path(os.environ["HACKASANDBOX_CHECKOUT"]).resolve()
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            # Real persisted Control state and Ed25519 receipt. Test-only worker input.
            js = """import {Control} from './sovereign/core.mjs';
import {writeFileSync} from 'node:fs';
import {sign,createHash} from 'node:crypto';
import {canonical,digest} from './sovereign/core.mjs';
const c=new Control(process.env.DIR);
const spec={project:'bugython-test',repository:'fixture/education',commit:'a'.repeat(40),module:'coding',prompt:'Synthetic contract test',capabilities:['read','test'],network:'deny',budgetSeconds:30};
const t=c.create(spec);
// Signed historical fixture inserted directly. No worker claim or container execution.
const content='test data', artifacts=[{name:'fixture.txt',bytes:Buffer.byteLength(content),sha256:createHash('sha256').update(content).digest('hex')}];
const manifest={schema:'hackasandbox.evidence.v1',taskId:t.id,taskDigest:digest(spec),commit:spec.commit,outcome:'succeeded',artifacts,recordedAt:Date.now(),assurance:'worker-reported; content hashes verified by control plane',zkProof:{status:'not_generated'}};
const receipt={manifest,manifestDigest:digest(manifest),signature:sign(null,Buffer.from(canonical(manifest)),c.key).toString('base64'),keyId:c.keyId};
c.db.prepare('INSERT INTO artifacts(task,name,content) VALUES(?,?,?)').run(t.id,'fixture.txt',c.sealArtifact(t.id,'fixture.txt',content));
c.db.prepare('UPDATE tasks SET receipt=?,state=? WHERE id=?').run(canonical(receipt),'awaiting_approval',t.id);
c.create({...spec,project:'unrelated'});
writeFileSync(process.env.PEM,c.publicKey);c.close();"""
            subprocess.run(["node", "--input-type=module", "-e", js], cwd=source,
                           env={**os.environ, "DIR": str(directory/"state"), "PEM":str(directory/"pin.pem")}, check=True)
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            token = "i"*40
            config = {
                "SOVEREIGN_OPERATOR_TOKEN":"o"*40, "SOVEREIGN_WORKER_TOKEN":"w"*40,
                "SOVEREIGN_DATA":str(directory/"state"), "SOVEREIGN_PORT":str(port),
                "SOVEREIGN_BUGYTHON_TOKEN":token, "SOVEREIGN_BUGYTHON_PROJECT":"bugython-test",
                "BUGYTHON_SANDBOX_TENANT":"staff@example.test",
                "BUGYTHON_SANDBOX_PROJECT":"bugython-test", "BUGYTHON_SANDBOX_TOKEN":token,
                "BUGYTHON_SANDBOX_ORIGIN":f"http://127.0.0.1:{port}",
                "BUGYTHON_SANDBOX_PUBLIC_KEY":str(directory/"pin.pem"),
            }
            process = subprocess.Popen(["node","sovereign/server.mjs"],cwd=source, env={**os.environ,**config},
                                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                for _ in range(100):
                    try:
                        with socket.create_connection(("127.0.0.1",port),timeout=.1):
                            break
                    except OSError: time.sleep(.05)
                else: self.fail("runtime did not start")
                with patch.dict(os.environ,config):
                    user={"role":"sponsor","tenant":"staff@example.test"}
                    status,data=bridge.get(None,user,"/execution-center")
                    self.assertEqual(status,200,data)
                    self.assertEqual(data["status"],"connected")
                    self.assertIs(data["executionEnabled"],False)
                    self.assertEqual(len(data["tasks"]),1)
                    self.assertEqual(data["tasks"][0]["receiptStatus"],"artifact_verified")
                    self.assertEqual(data["tasks"][0]["outcome"],"succeeded")
                    with self.assertRaises(PermissionError):
                        bridge.get(None,{**user,"tenant":"other"},"/execution-center")
                    # Valid but unrelated key must not establish trust.
                    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
                    from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
                    (directory/"pin.pem").write_bytes(Ed25519PrivateKey.generate().public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo))
                    status,data=bridge.get(None,user,"/execution-center")
                    self.assertEqual(status,200)
                    self.assertEqual(data["tasks"][0]["receiptStatus"],"unverified")
                    self.assertIsNone(data["tasks"][0]["outcome"])
                    with patch.dict(os.environ,{"BUGYTHON_SANDBOX_TOKEN":"x"*40}):
                        status,data=bridge.get(None,user,"/execution-center")
                        self.assertEqual(status,503)
            finally:
                process.terminate()
                process.wait(timeout=10)

if __name__=="__main__":
    unittest.main(verbosity=2)
