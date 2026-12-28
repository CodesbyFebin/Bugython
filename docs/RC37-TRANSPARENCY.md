# RC37 — Human-action receipt metadata and timestamp verification

Review increment on consolidated RC36 main. No receipt is rewritten or
re-signed. All original modules, routes, database tables and the fail-closed
execution boundary are retained.

## ReceiptChain
Opt-in `BUGYTHON_RECEIPT_EVENTS_V1=1` extends the existing signed platform v2
wire envelope for program creation, report submission and human triage. It
binds a unique receipt ID, human actor, empty delegation chain, subject digest,
scope authorization digest (where present), evidence references, policy
decision, server timestamp and hash algorithm. The existing previous-event
digest and Ed25519 signature remain authoritative. The intake and decision
subject digests are recomputed by both server and independent verifier; the
decision's scope reference must match its linked submission. Legacy program
receipts without expanded metadata still verify, and receipt IDs cannot be
reused in the same chain. Program creation is explicitly pending scope review.
No autonomous actor identity or execution permission is conferred.

New checkpoint receipts sign the UTC anchor day, explicit Merkle algorithm,
count and head. Old root-only and rootless receipts remain verifiable. An
anchor day is a local signer claim, not a trusted timestamp and not evidence
that a daily external checkpoint was actually retained.

## Independently retained timestamp
Retain the **exact serialized** signed checkpoint bytes independently.
An external custody operator may obtain an RFC 3161 timestamp response for
their SHA-256 digest through their chosen legitimate trust service and retain
the response separately. Never upload a private key or raw sensitive report
data. Supply the TSA CA bundle from a separately verified channel and pin
the SHA-256 of that file:

```sh
python3 scripts/verify_checkpoint_timestamp.py checkpoint.json response.tsr tsa-ca.pem --ca-sha256 TRUSTED_CA_SHA256
```

The verifier uses OpenSSL with the explicitly pinned CA bundle, isolated CA
path and no network request. It verifies the signed timestamp response and
exact data imprint and prints the TSA time and hashes. It does not prove
independent custody of the caller's CA pin or platform signing identity;
run the existing independent checkpoint verifier as a separate check.
A real disposable root and TSA certificate fixture tests the verification
path, pin rejection and tamper rejection; it is not an external attestation.
External daily retention, external key custody, certificate revocation policy,
and production timestamp qualification remain operator-controlled gates.

## Qualification
The existing 200-case deterministic baseline is not real-model inference.
HackaSandbox's two pinned GGUF model benchmark remains dependent on verified
model/runtime artifacts and hosted infrastructure. Local browser and human
accessibility assessment, PostgreSQL hosted concurrency, runtime image SBOM
and signed provenance require actual observed evidence; no production release
or score is claimed.
