# RC38 — Retained checkpoint extension and hosted database qualification

The RC37 standalone timestamp verifier and historical receipt tools remain
supported. The stricter composite verifier consumes the exact checkpoint
receipt objects and RFC3161 tokens retained by a separate operator. It
requires a pinned predecessor checkpoint SHA-256, a separately authenticated
public-key list file SHA-256, and a separately authenticated TSA CA SHA-256.
It validates the complete current snapshot and the retained prefix, both
signed Merkle roots, timestamps over the exact checkpoint bytes, and
nondecreasing anchor chronology. Stale/replayed or truncated evidence,
signature/key mismatch, altered prefixes and mismatched timestamps fail.

From a trusted checkout, run:
```sh
python3 scripts/verify_anchored_history.py current-export.json \
  previous-checkpoint.json previous.tsr current-checkpoint.json current.tsr \
  authenticated-public-keys.json trusted-tsa-ca.pem --tenant TENANT \
  --previous-sha256 RETAINED_CHECKPOINT_SHA256 \
  --keys-sha256 RETAINED_KEY_LIST_SHA256 --ca-sha256 TRUSTED_TSA_CA_SHA256
```
Previous and current checkpoint receipts must include RC37 anchor metadata.
The public key list may include separately authenticated rotated keys. The
existing legacy verifiers remain available for older rootless receipts.
The input files are copied into a disposable directory before verification,
so the same bytes are parsed and timestamp-verified.

Passing this tool does not prove the operator's custody, the timestamp
provider's production assurance, certificate revocation policy, or freshness
relative to a later checkpoint the verifier has not received. It does not
authenticate an external operator or grant authorization to execute. The
fixture uses disposable test keys and a local TSA, not an external attestation.
External custody and a human assessment still require actual participants.

The existing explicit 1,000-event/eight-connection concurrency drill is now
required for both hosted SQLite and PostgreSQL jobs. The drill uses new
versioned harmless program receipts, not executable workloads. The hosted
PostgreSQL job still requires real pgserver and backup/restore tests. Do not
treat queued or skipped jobs as success.
