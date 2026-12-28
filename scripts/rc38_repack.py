#!/usr/bin/env python3
"""Repack RFC 3161 evidence using only explicitly supplied trust anchors."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import zipfile

FILES = ("signed-events.json", "checkpoint-receipt.json", "authorized-ed25519-keys.json",
         "checkpoint.tsr", "tsa-ca-bundle.pem", "checkpoint.tsq")

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def openssl(args, env=None):
    r = subprocess.run(["openssl", *map(str, args)], capture_output=True, text=True,
                       env={**os.environ, "LC_ALL": "C", **(env or {})}, timeout=30)
    if r.returncode != 0:
        raise ValueError("openssl " + str(args[0]) + " failed: " + r.stdout + r.stderr)
    return r

def field(text, prefix):
    return next((s.split(":", 1)[1].strip() for s in text.splitlines()
                 if s.strip().startswith(prefix)), "")

def imprint(text):
    lines = iter(text.splitlines())
    for line in lines:
        if line.strip() == "Message data:":
            result = []
            for line in lines:
                m = re.match(r"^\s+[0-9a-f]{4} - ([0-9a-f \-]+?)\s{2,}", line)
                if not m:
                    break
                result.append(m[1].replace("-", "").replace(" ", ""))
            return "".join(result)
    return ""

def pin(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-fA-F]{64}", value):
        raise ValueError("missing or malformed SHA-256 pin")
    return value.lower()

def dump(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")

def repack(bundle, tsr, ca, out, expected_ca=None, source=""):
    bundle, tsr, ca, out = map(Path, (bundle, tsr, ca, out))
    if out.resolve() in {tsr.resolve(), ca.resolve()} or out.resolve().is_relative_to(bundle.resolve()):
        raise ValueError("output must be separate from the inputs")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        empty = work / "empty-trust"
        empty.mkdir()
        # Copy inputs, never mutate or consume evidence files.
        for name in ("README.md", "policy.json", *FILES[:3], "checkpoint.tsq"):
            shutil.copyfile(bundle / name, work / name)
        shutil.copyfile(tsr, work / "checkpoint.tsr")
        shutil.copyfile(ca, work / "tsa-ca-bundle.pem")
        policy = json.loads((work / "policy.json").read_text())
        digest = sha(work / FILES[1])
        for name, key in ((FILES[1], "checkpoint_sha256"), (FILES[2], "public_key_list_sha256")):
            if sha(work / name) != pin(policy[key]):
                raise ValueError(name + " differs from retained pin")
        if sha(work / FILES[0]) != pin(policy["artifact_sha256"][FILES[0]]):
            raise ValueError("signed-events.json differs from retained pin")
        policy_ca = (policy.get("custodian") or {}).get("ca_bundle_sha256")
        pins = [pin(x) for x in (expected_ca, policy_ca) if x is not None]
        ca_path = work / "tsa-ca-bundle.pem"
        ca_digest = sha(ca_path)
        if any(x != ca_digest for x in pins):
            raise ValueError("CA bundle sha256 differs from supplied pin")
        if not pins:
            raise ValueError("explicit CA SHA-256 pin required (local fixture pins do not establish independence)")
        cert_info = openssl(["crl2pkcs7", "-nocrl", "-certfile", ca_path, "-outform", "PEM"]).stdout
        if "BEGIN PKCS7" not in cert_info or b"BEGIN CERTIFICATE" not in ca_path.read_bytes():
            raise ValueError("empty or invalid CA bundle")
        qpath, rpath = work / "checkpoint.tsq", work / "checkpoint.tsr"
        q = openssl(["ts", "-query", "-in", qpath, "-text"]).stdout
        r = openssl(["ts", "-reply", "-in", rpath, "-text"]).stdout
        if imprint(q) != digest or imprint(r) != digest:
            raise ValueError("request or response imprint differs from checkpoint SHA-256")
        if "Status: Granted." not in r and "Status: Granted with modifications." not in r:
            raise ValueError("timestamp not granted")
        if field(q, "Hash Algorithm:") != "sha256" or field(r, "Hash Algorithm:") != "sha256":
            raise ValueError("timestamp digest algorithm must be SHA-256")
        token = work / "token.p7s"
        openssl(["ts", "-reply", "-in", rpath, "-token_out", "-out", token])
        chain = openssl(["pkcs7", "-in", token, "-inform", "DER", "-print_certs"]).stdout
        if "BEGIN CERTIFICATE" not in chain:
            raise ValueError("no certificates in timestamp token")
        (work / "tsa-chain.pem").write_text(chain)
        # Explicit CAfile + empty CApath, and override OpenSSL environment defaults.
        # Token certificates are untrusted intermediates, never promoted to roots.
        env = {"SSL_CERT_FILE": str(ca_path), "SSL_CERT_DIR": str(empty)}
        verify = openssl(["ts", "-verify", "-in", rpath, "-queryfile", qpath,
                          "-CAfile", ca_path, "-CApath", empty,
                          "-untrusted", work / "tsa-chain.pem"], env)
        if "Verification: OK" not in verify.stdout + verify.stderr:
            raise ValueError("verification success marker missing")
        gen = field(r, "Time stamp:")
        try:
            stamp = dt.datetime.strptime(gen, "%b %d %H:%M:%S %Y GMT")
        except ValueError:
            stamp = dt.datetime.strptime(gen, "%b %d %H:%M:%S.%f %Y GMT")
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
        now = time.time()
        age = now - stamp.timestamp()
        max_age = policy["maximum_permitted_timestamp_age_seconds"]
        if type(max_age) is not int or max_age <= 0 or age < -300 or age > max_age:
            raise ValueError("timestamp outside freshness policy")
        authority = field(r, "TSA:") or "unknown"
        ca_pkcs7 = work / "roots.p7b"
        ca_pkcs7.write_text(cert_info)
        cert_details = openssl(["pkcs7", "-in", ca_pkcs7, "-print_certs", "-text"]).stdout
        log = (f"RC38 verification log\nverified_at_utc: {dt.datetime.fromtimestamp(now, dt.timezone.utc).isoformat()}\n"
               f"checkpoint_sha256: {digest}\nca_bundle_sha256: {ca_digest}\n"
               f"supplied_ca_pin: {pins[0]}\nverified_with: supplied pinned CA only; no fallback\n"
               f"openssl_exit_code: {verify.returncode}\nage_seconds: {age:.3f}\n"
               f"tsa_url_claimed: {source!r}\n\n--- openssl ts -verify ---\n"
               + verify.stdout + verify.stderr + "\n--- openssl ts -reply -text ---\n" + r
               + "\n--- pinned CA certificates ---\n" + cert_details)
        (work / "verification.log").write_text(log)
        hashes = {name: sha(work / name) for name in FILES}
        policy.update({"tsa_gen_time": gen, "recorded_at": int(now), "ca_bundle_sha256": ca_digest,
                       "artifact_sha256": hashes, "artifacts": hashes,
                       "independent_custody_verified": False,
                       "external_tsa": {"gen_time": gen, "tsa_authority": authority,
                           "tsa_url": source, "tsa_url_is_a_claim": True,
                           "message_imprint": digest, "verified_with": "supplied pinned CA only",
                           "age_seconds_at_repack": int(age), "obtained_outside_the_signing_host": None,
                           "external_trust_independently_verified": False,
                           "evidence_files": ["verification.log", "tsa-chain.pem"]}})
        dump(work / "policy.json", policy)
        names = sorted(["README.md", "policy.json", "verification.log", "tsa-chain.pem", *FILES])
        dump(work / "MANIFEST.json", {"schema": "bugython.public-artifact-manifest.v1",
               "files": {n: {"sha256": sha(work / n), "bytes": (work / n).stat().st_size} for n in names}})
        out.parent.mkdir(parents=True, exist_ok=True)
        # Atomic output publication; manifest excludes itself.
        fd, pending = tempfile.mkstemp(dir=out.parent, suffix=".zip")
        os.close(fd)
        try:
            with zipfile.ZipFile(pending, "w", zipfile.ZIP_DEFLATED) as z:
                for n in sorted([*names, "MANIFEST.json"]):
                    info = zipfile.ZipInfo(n, (1980, 1, 1, 0, 0, 0))
                    info.external_attr = 0o100644 << 16
                    z.writestr(info, (work / n).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
            os.replace(pending, out)
        finally:
            Path(pending).unlink(missing_ok=True)
    return {"zip_sha256": sha(out), "checkpoint_sha256": digest, "tsa_gen_time": gen,
            "external_trust_independently_verified": False}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle")
    p.add_argument("tsr")
    p.add_argument("ca")
    p.add_argument("out", nargs="?", default="bugython-rc38-public-artifacts.zip")
    p.add_argument("--expected-ca-sha256")
    p.add_argument("--tsa", default="")
    a = p.parse_args()
    try:
        print(json.dumps(repack(a.bundle, a.tsr, a.ca, a.out, a.expected_ca_sha256, a.tsa), indent=2))
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as e:
        p.exit(1, "FAIL: " + str(e) + "\n")

if __name__ == "__main__":
    main()
