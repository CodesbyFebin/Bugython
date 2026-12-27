#!/usr/bin/env python3
"""Verify two independently pinned runtime candidates without executing either.

Pins must come from authenticated, separately trusted evidence. This tool
checks integrity and distinct source identities; it does not attest a signer,
approve any execution, or prove that the two runtimes were integrated.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

from runtime_bundle import verify

PRODUCTS = (
    ("bugython", "CodesbyFebin/Bugython", "sha256", 64),
    ("hackasandbox", "CodesbyFebin/HackAsandboX", "sha1", 40),
)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def verify_pair(bugython, hackasandbox, expected_pair=None):
    result = []
    for (kind, repository, algorithm, length), (archive, commit, digest) in zip(
            PRODUCTS, (bugython, hackasandbox)):
        if not re.fullmatch(r"[a-f0-9]{%d}" % length, commit):
            raise ValueError("invalid full %s commit for %s" % (algorithm, repository))
        if not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ValueError("invalid separately pinned archive SHA-256")
        m = verify(Path(archive), expected=digest, commit=commit)
        if m["kind"] != kind or m["archive_sha256"] != digest or m["commit"] != commit:
            raise ValueError("product identity or archive digest mismatch")
        result.append({"repository": repository, "git_object_format": algorithm,
                       "source_commit": commit, "archive_sha256": digest,
                       "verified_payload_files": m["files"]})
    body = {"schema": "bugython.runtime-pair-integrity.v1", "products": result,
            "trust": "caller-pinned integrity only; signer custody and runtime linkage not verified",
            "integrated_execution_authorized": False}
    pair_digest = hashlib.sha256(canonical(body)).hexdigest()
    if expected_pair is not None and expected_pair != pair_digest:
        raise ValueError("pair digest mismatch")
    return {"record": body, "pair_sha256": pair_digest}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for kind, *_ in PRODUCTS:
        p.add_argument("--" + kind + "-archive", required=True, type=Path)
        p.add_argument("--" + kind + "-commit", required=True)
        p.add_argument("--" + kind + "-sha256", required=True)
    p.add_argument("--expected-pair-sha256")
    a = p.parse_args()
    try:
        print(json.dumps(verify_pair(
            (a.bugython_archive, a.bugython_commit, a.bugython_sha256),
            (a.hackasandbox_archive, a.hackasandbox_commit, a.hackasandbox_sha256),
            a.expected_pair_sha256), sort_keys=True, indent=2))
    except (ValueError, OSError, KeyError, TypeError) as err:
        p.exit(1, f"verification failed: {err}\n")


if __name__ == "__main__":
    main()
