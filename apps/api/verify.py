#!/usr/bin/env python3
"""Offline tenant receipt and checkpoint verification; no network or keyring required.

Historical CLI:
  verify.py RECEIPT.json PUBKEYS
  verify.py EXPORT.json PUBKEYS COUNT HEAD
Signed checkpoint CLI:
  verify.py checkpoint EXPORT.json CHECKPOINT.json KEYSET.json TENANT

KEYSET.json is an independently trusted /pubkey-format file. Obtain the keys
and signed checkpoint separately from the export; embedded keys are not trust.
"""
import argparse
import json
import re
import sys

from app import verify_receipt, verify_events
from checkpoints import merkle_root, anchor_metadata_valid

HEX64 = re.compile(r"[0-9a-f]{64}\Z")
MAX_JSON = 64 * 1024 * 1024


def _unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON member")
        obj[key] = value
    return obj


def _invalid_constant(_):
    raise ValueError("non-finite JSON constant")


def read_json(path):
    with open(path, "rb") as stream:
        raw = stream.read(MAX_JSON + 1)
    if len(raw) > MAX_JSON:
        raise ValueError("JSON exceeds verifier size limit")
    return json.loads(raw, object_pairs_hook=_unique, parse_constant=_invalid_constant)


def _pins(pubs):
    if not pubs or any(not isinstance(p, str) or not HEX64.fullmatch(p) for p in pubs):
        raise ValueError("nonempty, explicit Ed25519 public key pins required")
    if len(set(pubs)) != len(pubs):
        raise ValueError("duplicate public key")
    return ",".join(pubs)


def key_pins(keyset):
    """Accept an explicitly trusted public keyset, excluding revoked keys."""
    if not isinstance(keyset, dict) or not isinstance(keyset.get("keys"), list):
        raise ValueError("invalid public keyset")
    seen, pins = set(), []
    for record in keyset["keys"]:
        pub, revoked = record["pub"], record["revoked"]
        if not isinstance(pub, str) or not HEX64.fullmatch(pub) or type(revoked) is not bool or pub in seen:
            raise ValueError("invalid or duplicate keyset entry")
        seen.add(pub)
        if not revoked:
            pins.append(pub)
    return _pins(pins)


def verify_checkpoint_bundle(bundle, checkpoint, keyset, tenant):
    """Verify an exact historical snapshot against a separately pinned checkpoint.

    The timestamp is a signer claim, not a trusted timestamp. A valid result
    says nothing about runtime truth, independent custody or a later suffix.
    """
    try:
        pins = key_pins(keyset)
        if not isinstance(tenant, str) or not tenant:
            return False
        receipt = checkpoint.get("receipt", checkpoint)
        if not verify_receipt(receipt, pins):
            return False
        p = receipt["payload"]
        count, head = p["count"], p["head"]
        if p.get("type") != "checkpoint" or p.get("tenant") != tenant or type(count) is not int or count < 0:
            return False
        if "receipt" in checkpoint and (type(checkpoint.get("count")) is not int
                                        or any(checkpoint.get(k) != p[k] for k in ("tenant", "count", "head"))):
            return False
        events = bundle["events"]
        if not isinstance(events, list) or len(events) != count:
            return False
        if not anchor_metadata_valid(p):
            return False
        if "merkle_root" in p and merkle_root([r["sha256"] for r in events]) != p["merkle_root"]:
            return False
        if count == 0:
            return head == "GENESIS"
        return (isinstance(head, str) and HEX64.fullmatch(head) is not None
                and all(r["payload"]["tenant"] == tenant for r in events)
                and verify_events(events, pins, count, head))
    except (ValueError, TypeError, KeyError, AttributeError):
        return False


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        if argv and argv[0] == "checkpoint":
            parser = argparse.ArgumentParser(prog="verify.py checkpoint")
            parser.add_argument("export")
            parser.add_argument("checkpoint")
            parser.add_argument("public_keyset")
            parser.add_argument("tenant")
            args = parser.parse_args(argv[1:])
            ok = verify_checkpoint_bundle(read_json(args.export), read_json(args.checkpoint),
                                          read_json(args.public_keyset), args.tenant)
        else:
            parser = argparse.ArgumentParser(prog="verify.py")
            parser.add_argument("receipt_or_export")
            parser.add_argument("public_keys")
            parser.add_argument("count", type=int, nargs="?")
            parser.add_argument("head", nargs="?")
            args = parser.parse_args(argv)
            obj = read_json(args.receipt_or_export)
            pins = _pins(args.public_keys.split(","))
            if "events" not in obj:
                ok = args.count is None and args.head is None and verify_receipt(obj, pins)
            else:
                ok = args.count is not None and args.head is not None and verify_events(obj["events"], pins, args.count, args.head)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        ok = False
    print("VALID" if ok else "INVALID")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
