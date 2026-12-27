"""Real loopback API, issuer DB and independent Node evidence verification.
Neither verification nor replay grants execution or a runtime credential.
"""
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps/api"))
import app
import execution_authorization as ea
import workloads
from test_execution_authorization import Authorization


def main():
    case = Authorization("test_signed_request_and_review_gate_no_execution")
    case.setUp()
    try:
        request, approval = case.issued()
        workload = workloads.workload("idor-invoice")
        bundle = {"request": request["request_receipt"], "approval": approval["receipt"],
                  "catalog": workloads.reviewed_catalog(),
                  "files": [{"path": f["path"], "base64": base64.b64encode(
                      (workloads.FIXTURE_ROOT / workload["id"] / f["path"]).read_bytes()).decode()}
                            for f in workload["files"]]}
        trust = {"tenant": "sp@x.io", "project": "bugython-education",
                 "catalog_sha256": workloads.CATALOG_DIGEST, "runtime_commit": ea.UPSTREAM_COMMIT,
                 "runtime_public_key_sha256": hashlib.sha256(case.pem.read_bytes()).hexdigest(),
                 "bugython_public_keys": [app.public_hex()]}
        verifier = Path(os.environ["HACKASANDBOX_PREFLIGHT_CHECKOUT"]).resolve() / "sovereign/qualification/bugython-preflight.mjs"
        js = """import {readFileSync} from 'node:fs';
import {verifyPreflightEvidence} from './sovereign/qualification/bugython-preflight.mjs';
const {bundle,trust,now}=JSON.parse(readFileSync(0,'utf8'));
try { console.log(JSON.stringify(verifyPreflightEvidence(bundle,trust,now))); }
catch (err) { console.error(err.message); process.exitCode=2; }"""
        now = approval["receipt"]["payload"]["approved_at"]

        def check(label, b=bundle, t=trust, at=now, accepted=True):
            result = subprocess.run(["node", "--input-type=module", "-e", js],
                                    cwd=verifier.parents[2],
                                    input=json.dumps({"bundle": b, "trust": t, "now": at}),
                                    text=True, capture_output=True, timeout=10)
            if accepted:
                assert result.returncode == 0, (label, result.stderr)
                data = json.loads(result.stdout)
                assert data["signatureVerified"] and data["sourceBytesVerified"] and data["policyBindingVerified"]
                assert data["approvalSha256"] == approval["receipt"]["sha256"]
                assert data["currentAuthorizationVerified"] is data["executionEnabled"] is data["admissionEnabled"] is False
            else:
                assert result.returncode == 2, (label, result.stderr)
            print("PASS", label)

        check("actual Python-issued Ed25519 pair and immutable source bytes")
        for label, field, value in [("wrong tenant", "tenant", "different"),
                                    ("wrong catalog pin", "catalog_sha256", "0"*64),
                                    ("wrong runtime commit", "runtime_commit", "0"*40),
                                    ("wrong runtime key", "runtime_public_key_sha256", "0"*64),
                                    ("wrong signer", "bugython_public_keys", ["0"*64])]:
            check(label, t={**trust, field: value}, accepted=False)
        bad = copy.deepcopy(bundle)
        bad["files"][0]["base64"] = base64.b64encode(b"tampered").decode()
        check("altered source bytes", b=bad, accepted=False)
        bad = copy.deepcopy(bundle)
        bad["approval"]["payload"]["executionEnabled"] = True
        check("altered signed approval", b=bad, accepted=False)
        check("expired evidence", at=approval["receipt"]["payload"]["expires_at"], accepted=False)
        assert case.q("/execution-authorization/revoke", {"id": approval["id"]}, case.j)[0] == 200
        assert case.validate(approval)[0] == 403
        check("historical evidence after live revocation grants no current authority")
        check("repeated offline inspection grants no current authority")
    finally:
        case.tearDown()
        case.doCleanups()


if __name__ == "__main__":
    main()
