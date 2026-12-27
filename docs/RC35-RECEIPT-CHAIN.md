# RC35 — ReceiptChain integrity and portable checkpoints

Review-only continuation of draft PR #5 at baseline
`c705be0fc382b4d72829884ecb802b3b62a18d88f11e8a6262c9103eabb723d5`.
This is an additive defensive increment for blueprint Prompts 1–2, not a
new receipt format, autonomous agent capability, or release qualification.

## Remediation

- The PostgreSQL event append now obtains a tenant-derived transaction advisory
  lock before reading the last sequence. Last-row locking alone cannot serialize
  the first append (no row) and can allow waiters to read a stale head. SQLite
  retains the existing write transaction. Caller-owned transactions remain
  required; rollback releases the lock. Lock-key collisions only serialize
  unrelated tenants; the stored tenant identity and primary key are unchanged.
- Checkpoint creation and verification read one ordered tenant snapshot, check
  SQL row metadata against signed receipts, verify every signature and link, and
  reject invalid chains rather than only comparing the signed head. Malformed
  checkpoints and wrong signed event types fail closed.
- Backup verification also binds row tenant, sequence and digest to the receipt.
- List and streaming event verifiers share one implementation. Preserve existing
  signed payloads, Ed25519 key IDs and historical receipt compatibility.
  `agentgit_merge` was already emitted by the optional local Git workflow but
  rejected by the previous chain verifier; recognize the existing event type,
  without enabling Git or changing its review requirements. Explicit unknown
  signing algorithm labels are rejected; historical absent labels remain valid.
- The existing offline `apps/api/verify.py` tool now supports an exact signed
  checkpoint export, separate public keyset and explicitly expected tenant.
  Empty or wrong pins, unknown algorithm, duplicate JSON members, malformed
  files, mismatched wrappers and truncated exports fail closed. No local
  keyring, secrets, network or server required. The legacy CLI remains supported.

## Offline verification

Retain the checkpoint and trusted public keys independently from the exported
events. The public keyset is the existing `/pubkey` format, including historical
non-revoked public keys. Its custody and authenticity must be established by the
operator; a same-export key does not establish independent trust. Run:

```sh
python3 apps/api/verify.py checkpoint export.json checkpoint.json trusted-public-keys.json tenant@example.test
```

The tool accepts the API checkpoint wrapper or its signed receipt and verifies an
**exact** snapshot, not a later suffix. An empty signed checkpoint explicitly
requires GENESIS. A valid result establishes integrity relative to the provided
trust anchors and does not prove an independently timestamped event or runtime
outcome. Nonzero exit indicates invalid input/signature/chain. Revoked keys are
not accepted by this current-trust verifier; historical backup verification
retains its pre-existing separate recovery policy.

## Evidence and qualification limits

- New regressions exercise 1,000 concurrent SQLite appends from eight separate
  connections, rollback, tenant separation, key rotation, existing AgentGit
  receipt compatibility, checkpoint tampering at a non-head position, mismatched
  database metadata, malformed checkpoint, wrong signed type, backup metadata
  integrity, and independent offline verification.
- Six targeted regressions failed against the unchanged baseline (five failures
  and one JSON parse error); fixed cases pass locally. The new concurrency test
  is collected by the existing real PostgreSQL suite as well. Local PostgreSQL
  binaries and pgserver are unavailable here; do not report a PostgreSQL pass
  until fresh hosted CI completes.
- The 62 module inventory and reference reconciliation checks passed unchanged.
  The source tree retains its existing route and module declarations; no API or
  database schema change is needed for these improvements.
- The blueprint's distinct receipt v1 envelope and event vocabulary, daily
  Merkle transparency anchor, independently held keys and checkpoints, trusted
  timestamping and complete functional/runtime qualification remain outstanding.
  No new public trust authority, execution enablement, offensive automation,
  merge, deployment or release was performed.
