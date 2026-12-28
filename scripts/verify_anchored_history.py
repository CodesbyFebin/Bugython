#!/usr/bin/env python3
"""Verify an append-only checkpoint extension and two RFC3161 timestamp receipts.

All trust pins must be obtained through a separate authenticated channel.
This evidence verifier never contacts a service, holds keys or authorizes work.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from verify_checkpoint_timestamp import verify as verify_timestamp
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "verifier"))
from osrp.platform_chain import load_json, verify_export

LIMIT = 64 * 1024 * 1024


def _stage(source, dest, limit, pin=None):
    with Path(source).open("rb") as f:
        data = f.read(limit + 1)
    if not data or len(data) > limit:
        raise ValueError("invalid evidence size")
    digest = hashlib.sha256(data).hexdigest()
    if pin is not None and (not re.fullmatch(r"[a-f0-9]{64}", pin) or digest != pin):
        raise ValueError("separately retained evidence pin mismatch")
    dest.write_bytes(data)
    return digest


def _tsa_time(value):
    # OpenSSL prints UTC in C locale. Fractional seconds are optional.
    for fmt in ("%b %d %H:%M:%S %Y GMT", "%b %d %H:%M:%S.%f %Y GMT"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc).timestamp()
        except ValueError:
            pass
    raise ValueError("unsupported verified TSA time format")


def verify_history(export, previous, previous_token, current, current_token, keys, ca,
                   *, tenant, previous_sha256, keys_sha256, ca_sha256):
    if not all(isinstance(pin, str) and re.fullmatch(r"[a-f0-9]{64}", pin)
               for pin in (previous_sha256, keys_sha256, ca_sha256)):
        raise ValueError("all separately retained SHA-256 pins are required")
    with tempfile.TemporaryDirectory(prefix="anchor-history-") as tmp:
        d = Path(tmp)
        digests = {}
        for name, source, limit, pin in (
            ("export", export, LIMIT, None),
            ("previous", previous, 1024*1024, previous_sha256),
            ("current", current, 1024*1024, None),
            ("keys", keys, 32*1024, keys_sha256),
            ("ca", ca, 8*1024*1024, ca_sha256),
            ("previous-token", previous_token, 8*1024*1024, None),
            ("current-token", current_token, 8*1024*1024, None),
        ):
            digests[name] = _stage(source, d/name, limit, pin)
        snapshot = load_json(d/"export")
        old, new, pins = [load_json(d/name) for name in ("previous", "current", "keys")]
        latest = verify_export(snapshot, new, pins, tenant)
        if not latest["valid"] or not latest.get("merkle_bound"):
            raise ValueError("latest signed Merkle snapshot invalid: " + latest["reason"])
        old_count = old["payload"]["count"]
        if type(old_count) is not int or not 0 <= old_count <= latest["count"]:
            raise ValueError("rollback: retained count is larger than current count or invalid")
        prior = verify_export({"events": snapshot["events"][:old_count]}, old, pins, tenant)
        if not prior["valid"] or not prior.get("merkle_bound"):
            raise ValueError("retained signed Merkle prefix invalid: " + prior["reason"])
        a, b = old["payload"], new["payload"]
        if ("anchor_day" not in a or "anchor_day" not in b
                or type(a.get("created")) is not int or type(b.get("created")) is not int
                or b["created"] < a["created"]
                or (latest["count"] == old_count and b["created"] <= a["created"])
                or old["sha256"] == new["sha256"]):
            raise ValueError("retained checkpoint replay or nonmonotonic anchor")
        t1 = verify_timestamp(d/"previous", d/"previous-token", d/"ca", ca_sha256)
        t2 = verify_timestamp(d/"current", d/"current-token", d/"ca", ca_sha256)
        first, last = _tsa_time(t1["tsa_timestamp"]), _tsa_time(t2["tsa_timestamp"])
        if last < first or a["created"] > first or b["created"] > last:
            raise ValueError("timestamp chronology inconsistent with signed checkpoint")
        return {"valid": True, "schema": "bugython.anchored-history.v1", "tenant": tenant,
                "previous_count": old_count, "current_count": latest["count"],
                "previous_head": prior["head"], "current_head": latest["head"],
                "previous_timestamp": t1["tsa_timestamp"], "current_timestamp": t2["tsa_timestamp"],
                "evidence_sha256": digests, "independent_custody_verified": False,
                "trust": "caller-pinned prior checkpoint, Ed25519 keys and TSA CA; no freshness or external custody assertion",
                "execution_authorized": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("export", "previous", "previous_token", "current", "current_token", "keys", "ca"):
        p.add_argument(name)
    for name in ("tenant", "previous-sha256", "keys-sha256", "ca-sha256"):
        p.add_argument("--"+name, required=True)
    a = p.parse_args()
    try:
        print(json.dumps(verify_history(**vars(a)), sort_keys=True))
    except (ValueError, OSError, KeyError, TypeError, AttributeError, RecursionError, OverflowError,
            subprocess.SubprocessError) as exc:
        print(json.dumps({"valid": False, "reason": str(exc), "independent_custody_verified": False}))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
