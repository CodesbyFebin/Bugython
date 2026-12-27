# RC35 — proof-core compatibility and defensive governance

Review branch only. Reconciled on concurrent PR5 head ab85e512 (which added SQL metadata checks, backup integrity, legacy agentgit_merge support and checkpoint CLI). Both offline tools support new Merkle checkpoints; existing CLI/keyset format is retained. RC34 integration was the baseline; all 62 module IDs, 78 resolved
hash routes, 178 OpenAPI paths, all historical receipts and the original PRs are
preserved. This increment does not enable integrated execution, external targeting,
autonomous actions, payments, deployment or release.

## Receipt protocol and historical compatibility

The platform v2 envelope (`payload`, `sha256`, `signature`) and OSRP/v1 envelope
(`payload`, `receipt_hash`, `signature_hex`) are separate wire formats. They must
not be confused. Prior receipt bytes are not migrated or re-signed.

- Core event validation now shares one implementation between list and iterator
  callers. Legacy types remain supported. The additive signed event extension
  `event_schema: bugython.event.v1` recognizes `program_created` only, including
  actor ID, challenge ID and SHA-256 digest of program metadata. It is **off by
  default**; set `BUGYTHON_RECEIPT_EVENTS_V1=1` only once all consumers have the
  upgraded verifier. Existing submission and decision events keep their formats.
- PostgreSQL appends acquire a tenant-specific transaction-scoped advisory lock,
  including when the chain is empty. This needs real PostgreSQL qualification.
  SQLite writes continue to use the existing transaction.
- New checkpoints verify the event chain before sealing count/head and also sign
  a Merkle root. Verification checks the complete live chain and the checkpointed
  prefix; historical checkpoints without roots are still supported.
- OSRP reference Ed25519 verification validates canonical points and prime-order
  subgroup membership and rejects unsupported issuer algorithms. It remains a
  reference verifier, not a constant-time production signer. Key rotation no
  longer allows stale/revoked key history to silently regain trust.
- The read-only scope evaluator rejects malformed request/policy metadata. It
  does not confer authority to execute. Existing execution authorization and
  admission controls remain separate and default deny.

## Standalone offline platform verifier

From a trusted checkout (no server connection or private key):
```sh
python3 apps/verifier/osrp/cli.py verify-platform-export \
  export.json checkpoint-receipt.json pinned-public-keys.json --tenant TENANT
```

Export JSON includes `events`. Store the checkpoint API response's `receipt`
object and the exact snapshot independently, not next to a mutable database
backup. Pinned public keys are a JSON array of separately authenticated
64-character lowercase Ed25519 public-key hex strings (including historical
rotated keys as appropriate); the CLI does not obtain pins from the bundle. An
empty snapshot needs a signed GENESIS checkpoint. A later export needs its own
checkpoint. Do not confuse passing pinned signature verification with external
signer custody, timestamps or actual truth of a claim. Revocation-effective
timestamps and external retention are not established by this tool. Its JSON
output explicitly states that independent custody was not verified. CLI input
size is bounded and duplicate JSON members are rejected.

## Catalogue and model controls

- Blackboard descriptions retain the existing digest format. Catalogue approval
  now recomputes the digest from stored metadata; a mismatched description
  cannot be approved. The UI renders the integrity status and disables approval
  for unknown/invalid integrity. The API always marks catalogue records
  `execution_allowed:false`. This is an integrity check, not a signed independent
  tool identity or a runtime gateway.
- Hackbot is loopback-first. Previously supported remote HTTPS inference remains
  available only with explicit operator `BUGYTHON_LLM_ALLOW_REMOTE=1`. Environment
  proxies and redirects are disabled, and response size and timeout are bounded.
  Invalid/unavailable configuration visibly falls back to the existing
  deterministic rule baseline. Recommendations cannot authorize execution and
  must be signed before persistence. Report text is untrusted input; a local
  provider must be independently reviewed and operators must exclude sensitive
  data before model processing. No claim of complete secret detection or
  prompt-injection immunity. Transport fixture tests are not model benchmarks.

## Qualification ledger for the uploaded build prompts

| Prompt | RC35 disposition |
| --- | --- |
| 1 Receipt core | Incremental compatibility, optional program receipt, Merkle checkpoints, concurrency drill; complete every-action schema, externally retained daily anchor and real PostgreSQL pending. |
| 2 Offline verifier | Pinned-key platform snapshot CLI with history linkage, tamper and parsing regression tests; trusted timestamp/key custody remain open. |
| 3 Identity / delegation | Existing identities, governance, board registry retained; full short-lived delegated workload identity not qualified. |
| 4 ScopeGuard | Existing policy and fail-closed admission retained; read-only malformed-input checks strengthened. No integrated execution. |
| 5 MCP gateway | Catalogue digest recheck and visible integrity state; no external tool invocation or independent custody claimed. |
| 6 Sandbox / Guardian | Preserve existing standalone safety controls; no new integrated runtime or autonomous offensive functionality. |
| 7 Finding import and triage | Existing intake, triage, duplicate and evidence controls retained; no new external connectors verified. |
| 8 Fix and retest | Existing supervised AgentGit and regression records retained; integrated retest execution and financial settlement not qualified. |
| 9 AI evaluation | Hardened model transport, signed recommendations and human governance; real multi-model held-out evaluation remains unqualified. |
| 10 Compliance | Existing ComplianceCenter and evidence exports retained; no legal assurance or external conformity evaluation claimed. |
| 11 Commerce | Existing ledger and market catalogue retained; real escrow, payment rails, tax and licensing qualification remain open. |
| 12 Credentials / federation | Existing credential and federation surfaces retained; independently trusted portable credentials still open. |
| 13 Sovereign packaging | Existing offline runtime packaging and pinned dependency inputs retained; exact-head CI, installed environments and full recovery gates remain outstanding. |
| 14 Public benchmark / launch | Existing benchmark history preserved; no fabricated public results, customer acquisition, pricing validation or launch. |
| 15 Defensive regression | New receipt, checkpoint, trust, scope and catalogue tests; independent assessment remains open. |

Reproduce the harmless receipt drill:
```sh
python3 tests/receipt_concurrency.py --events 1000 --workers 8
python3 tests/receipt_concurrency.py --events 1000 --workers 8 --postgres
```
The PostgreSQL mode requires pgserver and starts its own disposable local database.
Tests do not authorize application activity. No credentials, live model output,
production keys, runtime databases or external attestations are bundled.

Release decision stays **NO-GO** until exact-head CI and all mandatory external
and runtime gates have independently verified evidence.
