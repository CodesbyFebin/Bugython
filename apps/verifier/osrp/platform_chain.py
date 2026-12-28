"""Offline verification of Bugython platform v2 event exports.

Trust inputs are deliberately external to the export. No network, private
keys, server connection, implicit keyring lookup, or authorization side effect.
An independently retained checkpoint anchors only the exported prefix it names.
"""
import hashlib
import json
import re
from datetime import datetime, timezone
from .receipt import canonical, ed25519_verify
from .trust import merkle_root

HEX = re.compile(r"[0-9a-f]{64}\Z")
LEGACY = frozenset(("authorization", "enrollment", "submission", "decision",
                    "remediation", "regression", "credential_issued", "agentgit_merge"))

def _digest(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None

def _keys(keys):
    if not isinstance(keys, list) or not keys or len(keys) > 256:
        raise ValueError("a separately supplied list of pinned public keys is required")
    if not all(_digest(k) for k in keys) or len(set(keys)) != len(keys):
        raise ValueError("invalid or duplicate pinned key")
    return {k[:16]: k for k in keys} if len({k[:16] for k in keys}) == len(keys) else None

def verify_platform_receipt(receipt, trusted_keys):
    """Platform v2 signatures are distinct from OSRP/v1 envelopes."""
    try:
        p = receipt["payload"]
        if type(p.get("v")) is not int or p["v"] != 2:
            return False
        if receipt.get("signing", "Ed25519") != "Ed25519":
            return False
        pub = trusted_keys.get(p["kid"])
        if pub is None or not _digest(receipt.get("sha256")):
            return False
        raw = canonical(p)
        return (hashlib.sha256(raw).hexdigest() == receipt["sha256"]
                and ed25519_verify(bytes.fromhex(pub), raw, bytes.fromhex(receipt["signature"])))
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return False

def _event_type(payload):
    """Versioned extension: legacy signed bytes retain their exact semantics."""
    schema = payload.get("event_schema")
    kind = payload.get("type")
    if schema is None:
        return kind in LEGACY
    digest = lambda x: isinstance(x,str) and re.fullmatch(r"[0-9a-f]{64}",x) is not None
    if (schema != "bugython.event.v1" or type(payload.get("actor_id")) is not int
        or payload["actor_id"] <= 0 or not digest(payload.get("subject_sha256"))):
        return False
    # RC35 program_created receipts remain valid without the expanded metadata.
    if kind == "program_created" and "receipt_id" not in payload:
        return isinstance(payload.get("challenge"),str) and bool(payload["challenge"])
    if (not isinstance(payload.get("receipt_id"),str) or re.fullmatch(r"[0-9a-f]{32}",payload["receipt_id"]) is None
        or payload.get("actor_type") != "human" or payload.get("delegation_chain") != []
        or type(payload.get("timestamp")) is not int or payload["timestamp"] <= 0
        or payload.get("hash_alg") != "sha256" or not isinstance(payload.get("evidence_refs"),list)):
        return False
    if kind == "program_created":
        return (isinstance(payload.get("challenge"),str) and bool(payload["challenge"])
                and payload.get("scope_token_hash") is None and payload["evidence_refs"] == []
                and payload.get("policy_decision") == "pending_scope_review")
    if kind == "submission":
        fields=("challenge","hunter_id","title","endpoint","target","cvss","vector","authorization_sha256")
        if any(k not in payload for k in fields): return False
        subject={k:payload[k] for k in fields}
        return (payload["actor_id"] == payload["hunter_id"] and digest(payload["authorization_sha256"])
                and payload.get("scope_token_hash") == payload["authorization_sha256"]
                and payload["evidence_refs"] == [payload["authorization_sha256"]]
                and payload.get("policy_decision") == "authorized_report_intake"
                and payload["subject_sha256"] == hashlib.sha256(canonical(subject)).hexdigest())
    if kind == "decision":
        fields=("submission_id","submission_sha256","decision","amount_inr","judge_id")
        if any(k not in payload for k in fields): return False
        subject={k:payload[k] for k in fields}
        return (payload["actor_id"] == payload["judge_id"] and digest(payload["submission_sha256"])
                and (payload.get("scope_token_hash") is None or digest(payload["scope_token_hash"]))
                and payload["evidence_refs"] == [payload["submission_sha256"]]
                and payload.get("policy_decision") == "human_"+payload["decision"]
                and payload["decision"] in ("validated","duplicate","rejected","informative")
                and payload["subject_sha256"] == hashlib.sha256(canonical(subject)).hexdigest())
    return False

def anchor_metadata_valid(payload):
    """Root-only historical checkpoints remain valid; new anchors bind UTC day and algorithm."""
    if not any(k in payload for k in ("anchor_day","merkle_alg")):
        return True
    try:
        return (type(payload.get("created")) is int and payload["created"] >= 0
                and payload["anchor_day"] == datetime.fromtimestamp(payload["created"], timezone.utc).date().isoformat()
                and payload["merkle_alg"] == "sha256-pair-duplicate-last-v1"
                and isinstance(payload.get("merkle_root"),str) and len(payload["merkle_root"]) == 64)
    except (KeyError, ValueError, TypeError, OverflowError, OSError):
        return False


def verify_export(export, checkpoint, public_keys, tenant):
    """Verify the full snapshot against independently retained checkpoint bytes.

    A later/larger snapshot needs its own checkpoint. Historical signatures can
    be checked with separately pinned rotated public keys; this does not model
    revocation times or prove the custody/timestamp of those pins.
    """
    def result(valid, reason, **details):
        return {"valid": valid, "reason": reason, "trust": "caller-supplied-pins",
                "independent_custody_verified": False, **details}
    try:
        keys = _keys(public_keys)
        if keys is None or not isinstance(tenant, str) or not tenant:
            return result(False, "invalid trust inputs")
        if not verify_platform_receipt(checkpoint, keys):
            return result(False, "checkpoint signature invalid or untrusted")
        cp = checkpoint["payload"]
        count, head = cp["count"], cp["head"]
        if (cp.get("type") != "checkpoint" or cp.get("tenant") != tenant
            or type(count) is not int or count < 0
            or (head != "GENESIS" if count == 0 else not _digest(head))):
            return result(False, "checkpoint claims invalid")
        events = export["events"]
        if not isinstance(events, list) or len(events) != count:
            return result(False, "snapshot count differs from checkpoint")
        seen = {"authorization": set(), "submission": set()}
        prev = "GENESIS"
        receipt_ids, submissions = set(), {}
        for n, r in enumerate(events, 1):
            if not verify_platform_receipt(r, keys):
                return result(False, "event signature invalid or untrusted", sequence=n)
            p = r["payload"]
            if (not _event_type(p) or type(p.get("seq")) is not int or p["seq"] != n
                or p.get("tenant") != tenant or p.get("prev_event") != prev):
                return result(False, "event type, tenant or chain link invalid", sequence=n)
            kind = p["type"]
            if p.get("event_schema") == "bugython.event.v1" and "receipt_id" in p:
                if p["receipt_id"] in receipt_ids:
                    return result(False, "duplicate receipt id", sequence=n)
                receipt_ids.add(p["receipt_id"])
                if kind == "decision" and not p.get("before_event_log") and p["scope_token_hash"] != submissions.get(p["submission_sha256"]):
                    return result(False, "decision scope binding differs from submission", sequence=n)
            if kind == "submission":
                submissions[r["sha256"]] = p.get("authorization_sha256")
            if kind == "submission" and p.get("authorization_sha256") not in seen["authorization"]:
                return result(False, "missing authorization link", sequence=n)
            if kind == "decision" and not p.get("before_event_log") and p.get("submission_sha256") not in seen["submission"]:
                return result(False, "missing submission link", sequence=n)
            for field, parent in (("decision_sha256", "decision"), ("remediation_sha256", "remediation")):
                if field in p and p[field] not in seen.get(parent, ()):
                    return result(False, "missing evidence link", sequence=n)
            prev = r["sha256"]
            seen.setdefault(kind, set()).add(prev)
        if prev != head:
            return result(False, "snapshot head differs from checkpoint")
        if not anchor_metadata_valid(cp):
            return result(False, "invalid signed anchor day or algorithm")
        merkle_bound = "merkle_root" in cp
        if merkle_bound and (not _digest(cp["merkle_root"]) or merkle_root([r["sha256"] for r in events]) != cp["merkle_root"]):
            return result(False, "snapshot Merkle root differs from checkpoint")
        return result(True, "complete snapshot matches signed pinned checkpoint", count=count, head=head,
                      tenant=tenant, merkle_bound=merkle_bound)
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        return result(False, "malformed export or trust inputs")

def load_json(path, limit=64 * 1024 * 1024):
    """Bound input size and reject duplicate JSON members and nonfinite values."""
    def pairs(values):
        obj = {}
        for k, v in values:
            if k in obj:
                raise ValueError("duplicate JSON member")
            obj[k] = v
        return obj
    def invalid_constant(_):
        raise ValueError("nonfinite JSON value")
    with open(path, "rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("input exceeds byte limit")
    return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid_constant)
