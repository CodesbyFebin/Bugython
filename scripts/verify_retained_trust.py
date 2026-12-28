#!/usr/bin/env python3
"""Verify a retained checkpoint, complete event export and timestamp as one unit.

Inputs and pins must be obtained through a trusted independent channel.
A valid result proves cryptographic consistency and freshness relative to the
supplied policy; it cannot establish independent custody or release approval.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import subprocess
import tempfile

from verify_checkpoint_timestamp import verify as verify_timestamp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps" / "verifier"))
from osrp.platform_chain import load_json, verify_export

HEX = re.compile(r"[a-f0-9]{64}\Z")


def bounded(path, limit):
    with Path(path).open("rb") as f:
        data = f.read(limit + 1)
    if not data or len(data) > limit:
        raise ValueError("empty or oversized trust input")
    return data


def pinned(data, expected, name):
    if not isinstance(expected, str) or not HEX.fullmatch(expected) or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(name + " pin mismatch")


def tsa_epoch(value):
    # OpenSSL prints English UTC timestamps. Do not infer local time.
    for fmt in ("%b %d %H:%M:%S %Y GMT", "%b %d %H:%M:%S.%f %Y GMT"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc).timestamp()
        except ValueError:
            continue
    raise ValueError("unsupported TSA time format")


def verify_retained(export, checkpoint, keys, response, ca, *, tenant,
                    checkpoint_sha256, keys_sha256, ca_sha256,
                    minimum_count, as_of, max_age_seconds, max_anchor_delay_seconds=300):
    # Explicit assessment time and minimum independently retained sequence are
    # mandatory. A caller must never derive them from untrusted archive data.
    if (type(minimum_count) is not int or minimum_count < 0 or
        type(as_of) is not int or as_of <= 0 or
        type(max_age_seconds) is not int or max_age_seconds <= 0 or
        type(max_anchor_delay_seconds) is not int or not 0 <= max_anchor_delay_seconds <= 86400):
        raise ValueError("invalid freshness policy")
    checkpoint_bytes = bounded(checkpoint, 1024 * 1024)
    key_bytes = bounded(keys, 32 * 1024)
    pinned(checkpoint_bytes, checkpoint_sha256, "checkpoint")
    pinned(key_bytes, keys_sha256, "public keys")
    # Freeze the pinned checkpoint/key bytes before parsing or timestamp verification.
    with tempfile.TemporaryDirectory() as directory:
        d = Path(directory)
        cpath, kpath = d / "checkpoint", d / "keys"
        cpath.write_bytes(checkpoint_bytes)
        kpath.write_bytes(key_bytes)
        cp = load_json(cpath, 1024 * 1024)
        chain = verify_export(load_json(export), cp, load_json(kpath, 32 * 1024), tenant)
        if not chain["valid"]:
            raise ValueError("chain verification failed: " + chain["reason"])
        claims = cp["payload"]
        if not chain["merkle_bound"] or not claims.get("anchor_day") or not claims.get("merkle_alg"):
            raise ValueError("current signed Merkle anchor required; use historical verifier for legacy checkpoints")
        if chain["count"] < minimum_count:
            raise ValueError("checkpoint below independently retained count")
        stamped = verify_timestamp(cpath, response, ca, ca_sha256)
        if stamped["checkpoint_sha256"] != checkpoint_sha256:
            raise ValueError("timestamp checkpoint identity mismatch")
    stamp = tsa_epoch(stamped["tsa_timestamp"])
    created = claims["created"]
    if not math.isfinite(stamp) or not created <= stamp <= created + max_anchor_delay_seconds:
        raise ValueError("timestamp outside signed checkpoint creation window")
    if not 0 <= as_of - stamp <= max_age_seconds:
        raise ValueError("timestamp outside assessment freshness window")
    return {"valid": True, "tenant": tenant, "count": chain["count"], "head": chain["head"],
            "checkpoint_sha256": checkpoint_sha256, "keys_sha256": keys_sha256,
            "tsa_ca_sha256": ca_sha256, "timestamp_response_sha256": stamped["timestamp_response_sha256"],
            "tsa_timestamp": stamped["tsa_timestamp"], "as_of": as_of,
            "minimum_count": minimum_count, "max_age_seconds": max_age_seconds,
            "max_anchor_delay_seconds": max_anchor_delay_seconds,
            "trust": "caller-pinned cryptographic consistency and freshness",
            "independent_custody_verified": False, "production_release_authorized": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("export", "checkpoint", "keys", "response", "ca"):
        p.add_argument(name, type=Path)
    for name in ("tenant", "checkpoint-sha256", "keys-sha256", "ca-sha256"):
        p.add_argument("--" + name, required=True)
    for name in ("minimum-count", "as-of", "max-age-seconds"):
        p.add_argument("--" + name, required=True, type=int)
    p.add_argument("--max-anchor-delay-seconds", type=int, default=300)
    a = p.parse_args()
    try:
        result = verify_retained(**vars(a))
    except (ValueError, OSError, TypeError, KeyError, RecursionError, AttributeError, OverflowError, subprocess.SubprocessError) as exc:
        result = {"valid": False, "reason": str(exc), "independent_custody_verified": False,
                  "production_release_authorized": False}
    print(json.dumps(result, sort_keys=True))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
