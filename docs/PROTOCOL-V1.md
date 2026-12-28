# Bugython receipt protocol v1 — blueprint prompts 1-15 status

Module `apps/api/protocol.py` (new tables only; receipts append to the existing per-tenant
`events` chain through `app.Store.emit()`). OpenAPI: 194 paths / 217 operations; SDK regenerated.

| Prompt | Status | Endpoints / files |
| --- | --- | --- |
| 1 ReceiptChain | done | `GET /receipts`, `/receipts/{id}`, `/receipts/types`, `/receipts/export`, `/receipts/anchors`; `POST /receipts/verify`, `/receipts/anchor` — `receipt_index`, `receipt_anchors` |
| 2 Offline verifier | done | `POST /receipts/verify` + `osrp bundle <file> [--anchor]` in `apps/verifier/osrp/cli.py` (JCS → sha256 → Ed25519, prev_event links, Merkle anchor) |
| 3 Identity | done | `POST/GET /identity/agents`, `/{id}`, `/{id}/delegate`, `/{id}/revoke` — `agent_identities` |
| 4 ScopeGuard | done (rate limit stored, not yet enforced) | `POST/GET /scope/tokens`, `POST /scope/authorize` — `scope_tokens` |
| 5 MCP gateway | gateway done; sandbox egress + secrets broker not built | `POST /mcp/servers`, `GET /mcp/tools`, `POST /mcp/tools/{id}/check` — `mcp_servers`, `mcp_tools` |
| 6 BLACKBOARD | guardian kill switch done; model routing by config not built | `POST /guardian/kill` (revokes the identity and every delegate, `agent.killed` receipt) |
| 7 Finding lifecycle | SARIF import done; duplicate detection already existed | `POST /imports/sarif` — `import_findings` |
| 8 Remediation + retest | retest records and payout gating done | `POST/GET /retests` — `retest_records` |
| 9 ASI pack | pack + per-test score done; ModelBench already existed | `GET /asi/pack`, `POST /asi/evaluate` — `asi_results` |
| 10 Compliance packs | done for DPDP, CERT-In, EU AI Act | `GET /compliance/pack?framework=…` |
| 11 Commerce / escrow | escrow funded and released only on its condition receipt | `POST/GET /escrows`, `POST /escrows/{id}/release` — `escrows` |
| 12 Credentials | signed credential issue/verify/revoke (SkillPassport) | `POST /credentials`, `GET /credentials/{id}`, `POST /credentials/{id}/verify`, `/revoke` — `credentials` |
| 13 Sovereign deployment | not changed here — see `Dockerfile`, `docker-compose.yml`, `scripts/start.sh` |
| 14 Public benchmark | not built here — `BenchmarkHub` / `benchmarkhub` module is the placeholder |
| 15 Adversarial review | see below |

## Prompt 15 — hostile review of this slice

| Attack | Finding | Fix in this slice |
| --- | --- | --- |
| Hunter records a retest for their own submission and releases an escrow | `record_retest` was open to any signed-in user | staff-only guard (`sponsor`/`judge`/`admin`) |
| Any user kills an agent identity | `guardian_kill` had no role check | staff-only guard |
| Any user mints a SkillPassport credential | `issue_credential` had no role check | staff-only guard |
| Double release of an escrow under a race | read-then-write on `state` | `UPDATE … WHERE id=? AND state='funded'` and a 400 when it changed nothing |
| Cross-tenant access to identities, tokens, MCP tools, escrows, credentials | each lookup checks the tenant (admin bypass) | tenant check on every `_identity`, `_token`, `_tool`, `_escrow`, `_credential` |
| Forged receipt in a bundle | `verify_bundle` and `osrp bundle` verify the Ed25519 signature and the sha256 of the JCS payload | test `test_export_bundle_verifies_and_tampering_is_caught`, `test_offline_cli_verifies_an_exported_bundle` |
| Out-of-scope or destructive tool call | `authorize_call` default deny, destructive verb list, target wildcard match | test `test_scope_authorize_allows_in_scope_and_denies_the_rest` |
| Escrow release without proof | release requires a `receipt_index` row of the escrow's condition for its subject | test `test_retest_and_escrow_release_requires_the_condition` |

**Still open (documented, not fixed here):**
- `rate_limit` on a scope token is stored but not enforced; `spent` is read-modify-write, so
  concurrent authorised calls can exceed `budget_cap`; `cost` is caller-supplied.
- Scope tokens are not bound to an agent identity, and the identity credential is returned once
  but there is no bearer flow that accepts it yet.
- MCP pinning compares description text only: a server that keeps its description and changes
  behaviour is not detectable from the registry alone.
- Sandbox egress allowlist and the secrets broker (prompt 5) are not implemented.

## RC36 blockers addressed in this commit

| ID | Fix |
| --- | --- |
| P6-01 | every protocol lookup (`_identity`, `_token`, `_tool`, `_escrow`, `_credential`, retest) is tenant-bound for all roles — the admin bypass is gone; regression test `test_other_tenant_admin_cannot_read_protocol_records` |
| P6-02 | the twelve protocol tables are in `database/migrations/postgres/001_schema.sql` (SERIAL keys); the full suite runs on SQLite and PostgreSQL (340 tests, 0 failures each) |
| P6-03 | exact tool-class match (or `class.*` wildcard), rate limit per token per minute counted from `receipt_index`, kill conditions revoke the token on match, finite non-negative cost, atomic budget accounting (`UPDATE … WHERE spent+? <= budget_cap`) |
| P6-04 | a child identity cannot hold tools its parent lacks, inherits the parent's grants when it names none, and delegation fails when any ancestor is revoked or expired (`_ancestors_valid`) |
| P6-05 | `POST /receipts/verify` accepts `expected: {count, head}` and rejects a bundle whose length or head does not match that checkpoint; the branch CLI change was dropped in favour of `apps/verifier/osrp/platform_chain.py::verify_export` |
| P6-06 | every protocol write is one transaction (`with store.db:`); the receipt index row and the `events` append happen together |

## Added after the RC36 fixes (prompts 5, 6, 14)

| Prompt | What shipped | Endpoints |
| --- | --- | --- |
| 5 sandbox egress | the egress allowlist is the scope token's targets; a sandbox host is reachable only when it matches, and every check is receipted (`egress.allowed` / `egress.denied`) | `GET /sandbox/egress?token_id=`, `POST /sandbox/egress` |
| 6 model routing | a task is routed to a model by configuration only (provider `frontier`, `open` or `local`); staff-only, receipted as `model.routed` | `GET /models/routing`, `POST /models/routing` |
| 14 BenchmarkLab | a **public** page (no account) lists published benchmark reports: validated findings, false-positive rate, accuracy, digest and the publication receipt; a staff account publishes a report from BenchmarkHub | `GET /benchmarklab` (public), `POST /benchmarklab/publish`; the BenchmarkHub SPA page renders the list and a "Publish to BenchmarkLab" button |

Still not built: the secrets broker (prompt 5) and prompt 13 sovereign packaging (the
Dockerfile, compose file and `scripts/start.sh` exist; India-region config and a
single-command installer do not).
