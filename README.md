# Bugython Ultimate 3.1 MAX PRO

The Verifiable Cybersecurity OS · AGENT · ATTACK · DEFEND · SECURE · Proof over Promises

This is an integration build: one backend, one frontend, one command to start.
Read `docs/STATUS.md` for what works and what does not — it is written to be
believed, not to flatter.

## Run it

```bash
export BUGYTHON_KEY_PASS='choose-a-passphrase'   # encrypts the signing key
pip install -r requirements.txt                        # cryptography, cffi, pycparser, psycopg
bash scripts/build_web.sh                              # builds apps/web -> apps/web/dist
python3 apps/api/server.py                             # http://127.0.0.1:8787
```

PostgreSQL instead of SQLite: set `BUGYTHON_DB=postgresql://user:pass@host:5432/db`
(see `docs/POSTGRES.md`; the schema is created on start).

Or one command after the first build: `bash scripts/start.sh`.

Provision the roles the browser cannot create:

```bash
python3 apps/api/server.py add-sponsor sponsor@x.io
python3 apps/api/server.py add-judge judge@x.io sponsor@x.io
python3 apps/api/server.py approve CHALLENGE_ID        # challenge becomes live
```

Hunters register from the login screen. Judges and sponsors are provisioned on the
server CLI on purpose — there is no self-service escalation path.

## HackaSandbox source integration

The tested RC6D source is included at `integrations/hackasandbox/source`, pinned to
upstream `5719add`. CyberLab displays the actual source integrity check. The imported
service is independent and not granted Bugython credentials, network access or task
execution. See [integration boundaries](integrations/hackasandbox/README.md).

## What is wired

All 40 modules have a real server-side workflow (40 wired, 0 partial). See
`docs/MODULE-MATRIX.md` for the full 40-row matrix.

Second slice: TeamSpace, ComplianceCenter, DisclosureCenter, DisputeCourt,
ProofVault, ReplayLab, TrustGraph, Hackbot AI (deterministic rule baseline, no
LLM), AI Security Arena, ModelBench.

Third slice: AgentGovernance, CyberAcademy, CyberLab, CampusLeague, TalentHub,
SponsorHub, ProgramMarketplace, ResearcherContracts, FundingCenter,
DevSecOps Connect.

Fourth slice: SecurityKnowledgeGraph, ThreatIntelligence, BenchmarkHub,
FederationHub.

The signed lifecycle works end to end:
challenge → operator approval → hunter join → submission → judge decision →
sponsor fix → judge retest → credential → receipt verification.

## Tests

```bash
bash scripts/verify_all.sh
```

| Suite | Result in this build |
| --- | --- |
| `apps/api` (138 tests) | pass |
| `packages/osrp` (15 tests) | pass |
| `apps/verifier` (15 tests) | pass |
| `tests/integration_smoke.py` (72 checks) | pass |
| `tests/sdk_smoke.py` (generated SDK, 17 checks) | pass |
| `tests/crash_recovery.py` (15 checks) | pass |
| `tests/e2e_spa.py` (Chromium) | pass |
| `tests/pg_suite.py` (same 138 tests on PostgreSQL 16) | pass |
| `tests/a11y_audit.py` (axe-core, 207 page audits) | 0 violations |
| `tests/backup_restore.py` (SQLite + PostgreSQL) | 51 checks pass |

SDK: `packages/sdk/python/bugython_sdk.py` and `packages/sdk/typescript/index.ts`,
generated from `docs/openapi.json` by `scripts/gen_sdk.py` (82 methods each;
`apps/api/test_sdk.py` fails if they drift). SBOM: `docs/sbom.cdx.json`
(CycloneDX 1.6, 124 components, validated). Policy: `SECURITY.md`.
Crash-recovery drill: `tests/crash_recovery.py` — kills real processes and
checks the store, the chain, the backup and the server come back.

CI: `.github/workflows/ci.yml` (api-sqlite · postgres · web). API reference:
`docs/openapi.json` (OpenAPI 3.1, 101 paths, 109 operations). Backup/restore: `docs/BACKUP.md`.

## Layout

```
apps/api        Python stdlib API server + SQLite store (the strongest backend)
apps/web        React + TypeScript + Vite SPA, wired to apps/api
apps/verifier   OSRP Verifier v1.2 (independent, offline)
packages/osrp   OSRP protocol package (RFC 8785, Ed25519, trust store)
hunter          Hunter CLI (preserved; demo client, not API-wired)
legacy          Original React source and assets (preserved, not wired)
tests           Integration smoke test and Chromium browser test
docs            Source reconciliation, module matrix, status, POSTGRES.md, ACCESSIBILITY.md,
                openapi.json, sbom.cdx.json, BACKUP.md, CI.md
packages/sdk    Generated Python and TypeScript clients (from docs/openapi.json)
scripts         build_web.sh, start.sh, verify_all.sh
```

## Verify the ZIP

```bash
unzip Bugython-Ultimate-3.1-MAX-PRO-FINAL.zip -d fresh && cd fresh/Bugython-Ultimate-3.1-MAX-PRO-FINAL
bash scripts/verify_all.sh
```

## Honest scope

- PostgreSQL is supported and tested (74/74 on PostgreSQL 16); SQLite stays the default.
- No AI inference, no labs, no money movement. Hackbot AI is a deterministic rule
  baseline that reports `llm: false`; ModelBench's 20-case set is synthetic.
- Browser tests are Chromium only.
- No MFA, OIDC, email verification or password recovery.
- Self-assessed at 60/100 on the 100-point rubric; not independently assessed.
- The independent verifier, the protocol package and the legacy sources are kept
  as they were — they were not rewritten.

Sources and provenance: `docs/SOURCE-RECONCILIATION.md`.
