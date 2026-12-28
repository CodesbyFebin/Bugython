# RC38 — retained trust and source-tree qualification

**Candidate only. Production release remains NO-GO until independent trust and hosted runtime gates are observed.** No execution admission or authorization behavior changes.

## Combined offline checkpoint verification

RC37's signed chain and timestamp verifiers remain available for historical receipts.
For a current Merkle checkpoint, the RC38 verifier requires all of the following
from independently authenticated operator records: exact checkpoint SHA-256,
public-key-list SHA-256, TSA CA SHA-256, expected tenant, minimum retained event
count, assessment time (UTC Unix seconds), maximum timestamp age and allowed
creation-to-timestamp delay. Export only the existing complete signed event
snapshot; keep the exact serialized checkpoint bytes and timestamp response
outside the application database.

```sh
python3 scripts/verify_retained_trust.py export.json checkpoint.json public-keys.json response.tsr tsa-ca.pem \
  --tenant TENANT --checkpoint-sha256 CHECKPOINT_PIN --keys-sha256 KEY_LIST_PIN \
  --ca-sha256 CA_PIN --minimum-count RETAINED_COUNT --as-of UTC_EPOCH \
  --max-age-seconds 86400 --max-anchor-delay-seconds 300
```

The public-key file is a JSON array of authorized 64-character Ed25519 public
keys, including independently retained historical keys as warranted by custody
policy. Pin the exact file bytes independently. The checkpoint is the signed
receipt envelope itself, not an API wrapper. The timestamp must bind exactly
those retained bytes. The output explicitly does not certify custody or release
authority. Do not send private keys, credentials or sensitive exports to an
external timestamp service. Only submit a digest through an authorized channel.

The verifier rejects missing/incorrect pins, inconsistent signatures, incomplete
or wrong-tenant chains, a count below the separately retained floor, and
timestamps outside the signed creation and assessment windows. A test creates
a real disposable local TSA; this is functional cryptographic evidence only,
not independent timestamp or certificate-revocation policy qualification.

## Offline runtime source identity

In addition to independently obtaining the archive checksum and exact commit,
obtain the Git tree hash from a trusted source. For Bugython (SHA-256 Git)
or HackaSandbox (SHA-1 Git) separately:

```sh
python3 scripts/verify_runtime_source_tree.py CANDIDATE.zip --kind bugython \
  --commit EXPECTED_COMMIT --archive-sha256 EXPECTED_ARCHIVE_SHA256 --tree EXPECTED_GIT_TREE
```

This first verifies every archived file and checksum, then reconstructs the
Git blob/tree hashes (including executable modes) from the source bytes. The
documented generated runtime payload directories are not source Git files,
but their checksums remain mandatory. Source-tree equality does not certify
runtime dependency provenance. The exact-commit runtime workflow now invokes
this verification before offline startup and GitHub build attestation.

## Operator-controlled gates

Separately retained production checkpoints and trust pins, external timestamp
authority custody, key rotation/revocation policy, independent human security
and accessibility review, real pinned-model defensive evaluation, complete
PostgreSQL/recovery and hosted browser/image/attestation CI remain required.
Neither local credentials nor self-signed fixture evidence substitutes for those
gates. Preserve prior evidence and keep integrated execution disabled.
