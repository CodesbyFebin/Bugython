#!/usr/bin/env python3
"""Verify an RFC3161 response over exact retained checkpoint bytes, offline.

The caller supplies a separately authenticated TSA CA bundle SHA-256 pin.
No requests are sent, no certificate is acquired, and verification does not
establish independent custody of the provided trust anchor.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

MAX = 8 * 1024 * 1024


def read(path):
    with Path(path).open("rb") as src:
        content = src.read(MAX + 1)
    if not content or len(content) > MAX:
        raise ValueError("invalid input size")
    return content


def verify(checkpoint, response, ca, ca_sha256):
    anchor, token, certs = (read(p) for p in (checkpoint, response, ca))
    if not re.fullmatch(r"[0-9a-f]{64}", ca_sha256) or hashlib.sha256(certs).hexdigest() != ca_sha256:
        raise ValueError("TSA CA pin mismatch")
    # Use immutable local copies and only the caller's trust roots; never the
    # host default trust store or network. No private key is used.
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for name, data in (("checkpoint", anchor), ("response", token), ("ca.pem", certs)):
            (root / name).write_bytes(data)
        (root / "empty-ca-dir").mkdir()
        cmd = ["openssl", "ts", "-verify", "-in", str(root / "response"),
               "-data", str(root / "checkpoint"), "-CAfile", str(root / "ca.pem"),
               "-CApath", str(root / "empty-ca-dir"), "-CAstore", (root / "ca.pem").as_uri()]
        environment = dict(os.environ, LC_ALL="C", SSL_CERT_FILE=str(root / "ca.pem"), SSL_CERT_DIR=str(root / "empty-ca-dir"))
        run = subprocess.run(cmd, capture_output=True, text=True, timeout=30, env=environment)
        if run.returncode:
            raise ValueError("RFC3161 imprint or certificate verification failed")
        details = subprocess.run(["openssl", "ts", "-reply", "-in", str(root / "response"), "-text"],
                                 capture_output=True, text=True, timeout=10, check=True, env=environment).stdout
        timestamp = next((line.partition(":")[2].strip() for line in details.splitlines()
                          if line.startswith("Time stamp:")), None)
        if not timestamp:
            raise ValueError("verified time response has no readable time")
    return {"valid": True, "checkpoint_sha256": hashlib.sha256(anchor).hexdigest(),
            "timestamp_response_sha256": hashlib.sha256(token).hexdigest(), "tsa_ca_sha256": ca_sha256,
            "tsa_timestamp": timestamp, "trust": "caller-pinned TSA CA",
            "independent_custody_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint")
    parser.add_argument("timestamp_response")
    parser.add_argument("tsa_ca")
    parser.add_argument("--ca-sha256", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.checkpoint, args.timestamp_response, args.tsa_ca, args.ca_sha256), sort_keys=True))
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({"valid": False, "reason": str(exc)}, sort_keys=True))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
