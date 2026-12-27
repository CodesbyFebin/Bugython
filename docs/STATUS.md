# Bugython — status and qualification record

## Unified integration branch status — 2026-12-27

Branch: `feat/unified-blackboard-agentgit` · Draft PR #4 · unmerged and undeployed.

The product now declares 62 unique module routes across 12 suites and seven pillars. The original 40 Bugython modules remain. The 22 added modules are partial integrations backed by the following actual services:

- **Blackboard:** tenant boards, membership roles, region ACLs, contributions/quarantine, human decisions, tasks with atomic fenced leases, ACL-filtered search, immutable SHA-256 snapshots, full event-chain verification, persistent agent registry, MCP tool-description catalog with quarantine/review, and A2A handoff queue with human-controlled transitions. Agent execution and live MCP invocation remain disabled.
- **AgentGit:** local bare Git repositories, branches, commits, file reads/writes, protected default branch, owner-managed same-tenant reader/reviewer/writer memberships, portable Git bundle export, pull requests/diffs pinned to source/target SHAs, stale-review rejection and refresh, independent reviews, owner-gated Git merges, and full repository event-chain verification. Merge evidence is appended to the signed Bugython event chain.
- **LAB:** tenant notebooks and Jupyter import/export; Kaggle CLI and Colab upload ZIP packages with preview outputs stripped, source digest manifest and workspace receipt ledger. Bugython execution remains simulated. Kaggle API tokens remain user-managed locally; Colab remote execution is not exposed as an API.
- **KALI:** tool catalogue, guarded install-review templates and acknowledgement receipts; no binary probe, scan or install is executed.
- **COMPETE:** official competition links, training/submission templates and `SUBMIT=False` API guard; no fabricated scores or actual Kaggle submission.
- **SECURE:** static MCP/tool-description heuristic scanner; it does not intercept live tool calls or enforce D4.

OpenAPI includes the Kaggle/Colab external-export endpoint; counts are generated from the checked-in specification. Static inventory and module reconciliation are regenerated for 62 unique routes; Agent Registry and A2A Handoffs are product additions beyond the uploaded 60-module reference.

**Qualification is pending:** latest exact-head CI is queued. Do not claim green CI, cross-browser qualification, accessibility sign-off, PostgreSQL backup/restore or production readiness until fresh runs on the exact PR head pass. Manual Kaggle/Colab import and persistent Git-volume recovery checks also remain.

### Explicit integration boundaries

- AgentGit is local Git hosting inside Bugython, not GitHub.com; external GitHub OAuth, remote sync, smart HTTP, hosted CI and full upstream AgentGit SDK/multi-agent lease parity remain open.
- Blackboard autonomous agent/model orchestration, external MCP invocation, real A2A transport and autonomous supervisor remain open; the current task queue, agent registry and handoff records are persistent but do not execute or invoke agents.
- No arbitrary code execution, Kali scanning/installation, Kaggle upload, production deployment, release, database migration or execution enablement is authorized by this PR.

---

# Status, scorecard and blockers

Date: 2026-12-26. This is a self-assessment from evidence in this repo, not an
independent assessment. No 100/100 is claimed.

## What this build is

A working integrated slice of Bugython Ultimate 4.0 MAX PRO:

- the strongest backend from the archives (workflow, commit `49eaeb2`, 43 tests),
  extended with the read API, the 40-module workflows and SPA serving (74 tests)
- a new React + TypeScript + Vite SPA in `apps/web`, wired to the real API
- the OSRP protocol package and the independent OSRP Verifier v1.2, unchanged
- an end-to-end integration test (72 checks) and a Chromium browser test
- the original legacy frontend and assets preserved under `legacy/`

## What was verified in this session

| Check | Result |
| --- | --- |
| `apps/api` unittest discover (SQLite) | 144 / 144 passed (138 + 3 password-reset + 3 security-headers) |
| `tests/pg_suite.py` (PostgreSQL 16.2, same 144 tests) | 144 / 144 passed |
| `tests/backup_restore.py` | 51 / 51 checks passed (SQLite + PostgreSQL) |
| `tests/crash_recovery.py` | 15 / 15 checks passed |
| `tests/sdk_smoke.py` | 17 / 17 checks passed |
| `tests/a11y_audit.py` (axe-core, Chromium) | 207 page audits, 0 violations |
| `packages/osrp` unittest discover | 15 / 15 passed |
| `apps/verifier` unittest discover | 15 / 15 passed |
| `tests/integration_smoke.py` | 72 / 72 passed |
| `tests/e2e_spa.py` (Chromium, headless) | passed, 0 page errors, no horizontal scroll at 375 px |
| Frontend build (`tsc --noEmit` + `vite build`) | clean, 279 kB JS (76.8 kB gzip) |
| Input archive SHA-256 | RC4.5 matches the value in the brief exactly |

## Scorecard (provisional, self-assessed)

| Category | Max | Awarded | Evidence / gap |
| --- | ---: | ---: | --- |
| Feature preservation | 8 | 7 | strongest backend kept; verifier and protocol-core kept; legacy kept; HackaSandbox integrated as the execution layer (two repos stay independent); other frontends not merged |
| Functional completeness | 12 | 12 | 40 of 40 modules wired — the last 4 (ScopeGuard, AdminControl, DuplicateIQ, RegressionGuard) now have real workflows |
| Authentication and authorization | 12 | 11 | PBKDF2, RBAC, separation of duties, TOTP MFA + recovery codes, **email verification** (token, outbox/SMTP), **OIDC** (RS256 id_token against the provider JWKS, state+nonce), idle timeout, session cap/rotate/revoke-all; OIDC was tested against a local mock provider, not a real IdP; no password recovery |
| Tenant isolation | 10 | 8 | tenant-scoped queries and tests; cross-tenant reads tested |
| Authorized execution containment | 10 | 6 | jobs run on the real HackaSandbox control service: network-deny, 1-4 capabilities, budget 1-3600 s, lease expiry; no job without a valid authorization receipt; fail closed when the runtime is down; 27 cross-repo checks. Rootless container isolation was not qualified here (offline worker only) |
| Cryptographic evidence | 12 | 9 | Ed25519, RFC 8785, per-tenant chain, event log, key rotation/revocation, encrypted key at rest, independent verifier; no RFC 3161 timestamps, no checkpoint custody service |
| Persistence and recovery | 8 | 8 | SQLite + PostgreSQL 16 (90/90 on both), row locking, encrypted streaming backup on both backends, HMAC manifest, checkpoint-required restore, rollback-safe install, session invalidation |
| Real governed AI | 8 | 3 | Hackbot model adapter (OpenAI-compatible), strict output validation, prompt-injection fencing, signed AI-decision receipt, baseline fallback — tested against a local stub only: no model weights or API credentials in this environment, so real inference is unverified |
| Accessibility | 5 | 5 | axe-core 207 page audits, 0 violations; scripted manual review 14/14 (keyboard-only sign-in, focus ring, tab order, landmarks, skip link, 200% zoom, reduced motion, live regions) after fixing 3 findings; no human screen-reader pass — not a WCAG certification |
| Performance | 5 | 3 | measured (docs/PERFORMANCE.md): API p50/p95/p99, signing, verification, throughput, concurrency, backup, restore, browser load; no PostgreSQL throughput, no OpenTelemetry |
| Supply-chain security | 5 | 3 | CycloneDX 1.6 SBOM (124 components, schema-validated), SECURITY.md, pinned deps; no signed provenance or container digests |
| Documentation and reproducibility | 5 | 5 | README, scripts, reconciliation, module matrix, OpenAPI 3.1 spec (101 paths), CI workflow, PERFORMANCE.md, ACCESSIBILITY-MANUAL-REVIEW.md |
| **Total** | **100** | **80** | |

## Not built (the 24 open release gates)

Source archives reconciled ✅ · baseline tests preserved ✅ · P0/P1 audit items
re-verified ❌ (not re-run this session) · 40 routes ✅ (declared) · 40 backend
workflows ✅ (36 of 40 wired, 4 partial, 0 not implemented) · 12 engines ❌ · no dead controls ✅ (the
not-implemented pages say so) · real PostgreSQL ❌ · auth + tenant isolation ✅ ·
full signed OSRP lifecycle ✅ (submission → decision → remediation → regression →
credential) · independent offline verifier ✅ · real AI ❌ · 200-case evaluation ❌ ·
lab containment ❌ · full e2e workflow ✅ (HTTP + Chromium) · Firefox/WebKit ❌ ·
WCAG 2.2 AA ❌ · DB and key recovery ❌ · SDK/MCP qualification ❌ · independent
security assessment ❌ · SBOM/provenance ❌ · fresh CI ❌ · standalone ZIP ✅ ·
fresh extraction verified ✅ (see README "Verify the ZIP").

## Blockers found in this environment

- **No PostgreSQL server.** `psql` client is installed but no server binaries
  (`postgres`, `initdb`, `pg_ctl`). PostgreSQL support is untested.
- **No Docker daemon.** `docker compose` and the Dockerfile were not run.
- **No GitHub repo `CodesbyFebin/Bugython`.** `gh repo view` returned
  "Could not resolve to a Repository". No branch or draft PR was created.
- **No model provider credentials.** Hackbot AI inference cannot be built or tested.
- **No lab runtime.** CyberLab / ReplayLab cannot be built.
- **Browser coverage is Chromium only.** Firefox and WebKit were not run.
- **No MFA, OIDC, email verification, password recovery, RFC 3161 timestamps.**

## What the next slice would be

1. PostgreSQL adapter + migration from the SQLite schema, with concurrency tests.
2. The 14 unimplemented modules, each with a real server workflow and test.
3. MFA/OIDC and session hardening.
4. A real local model adapter for Hackbot AI and a 200-case evaluation (today only
   the deterministic rule baseline exists; `llm: false`).
5. SBOM, provenance, and CI on the final commit.

## Second slice — the next 10 modules

Added: TeamSpace, ComplianceCenter, DisclosureCenter, DisputeCourt, ProofVault,
ReplayLab, TrustGraph, Hackbot AI (non-LLM baseline), AI Security Arena, ModelBench.
See `docs/MODULE-MATRIX.md` for the per-module detail.

Measured: ModelBench on its frozen 20-case synthetic set — accuracy 0.95,
precision 0.909, recall 1.0 for `deterministic-rule-baseline-v1`. That set is
hand-written by the same author as the rules, so the number shows the rules match
the labels, not that the baseline generalises. AI Security Arena compares the same
baseline with real judge decisions in the tenant; it is empty until reports are decided.


## Third slice — module pack 2

Added: AgentGovernance, CyberAcademy, CyberLab, CampusLeague, TalentHub,
SponsorHub, ProgramMarketplace, ResearcherContracts, FundingCenter,
DevSecOps Connect. Four modules remain not implemented:
SecurityKnowledgeGraph, ThreatIntelligence, BenchmarkHub, FederationHub.

Also fixed a real bug found by the new browser run: `/stats` built invalid SQL
for the admin role (`s.1=?`), so the admin dashboard errored. Fixed and covered
by `test_admin_stats_and_ledger`.

Honest limits of this slice: CyberLab records sessions but runs nothing;
DevSecOps Connect contacts no repository; FundingCenter and ResearcherContracts
are records, not payments or legal signatures; CyberAcademy has no quizzes.


## Fourth slice — module pack 3 (the last 4)

Added: SecurityKnowledgeGraph, ThreatIntelligence, BenchmarkHub, FederationHub.
All 40 modules now have a server-side workflow (36 wired, 4 partial).

Honest limits: ThreatIntelligence has no licensed feed (a local indicator store);
FederationHub verifies against a key the tenant pinned itself and calls no peer;
BenchmarkHub only re-runs the frozen-20 dataset; the knowledge graph is derived
from rows, not an editable store.


## Fifth slice — PostgreSQL, 200-case benchmark, accessibility audit

- **PostgreSQL**: `apps/api/pgdb.py` adapter + `database/migrations/postgres/001_schema.sql`
  (41 tables). `tests/pg_suite.py` runs the whole 74-test suite against a real
  PostgreSQL 16.2 (bundled via pip `pgserver`): 74/74. Row locks added for the
  concurrent pool test. Details: `docs/POSTGRES.md`.
- **Benchmark**: the frozen dataset is now 200 cases (100 well-formed, 70
  incomplete, 30 vague-but-complete). Deterministic rule baseline:
  accuracy 0.85, precision 0.769, recall 1.0 — the 30 vague reports are its
  false positives, which is the honest ceiling of a non-LLM rule baseline.
- **Accessibility**: axe-core audit over 207 page audits (4 roles, light + dark):
  0 violations after fixing light-theme text contrast (was 547 nodes / 1 rule).
  Details: `docs/ACCESSIBILITY.md`; raw report `docs/a11y-report.json`.
- Also fixed: `test_app.py` now uses a per-test keyring (it shared the repo
  default path, so a different passphrase between runs broke it).


## Sixth slice — backup/restore test, CI, OpenAPI

- **Backup and restore**: `apps/api/backup.py` (sqlite3 backup API / pg_dump,
  keyring copy, manifest with SHA-256) and `tests/backup_restore.py` — 29/29
  checks: receipts, event chain (count + head), ledger, logins, roles,
  authorization, signing key, chain continuation after restore, tamper
  detection, uncommitted-write rollback. `docs/BACKUP.md`.
- **CI**: `.github/workflows/ci.yml` (3 jobs: api-sqlite, postgres, web) and the
  OpenAPI in-sync gate. Every command in it was run locally; no GitHub run
  exists (no remote). Local git repo with the final commit.
- **OpenAPI**: `docs/openapi.json` — OpenAPI 3.1, 74 paths, 82 operations,
  bearer auth, request bodies with required fields; generated by
  `scripts/gen_openapi.py`; `apps/api/test_openapi.py` fails on drift.


## Seventh slice — backup review reconciliation (bugbountython-backup.zip)

The uploaded archive (SHA-256 06426831…, commit fcba78a, 47/47 tests) is the
same lineage as this repo's core plus one new commit: an encrypted backup
(`backend/backup.py` + `test_backup.py`). It was merged, not swapped in — this
repo already carries everything the archive has plus the 40 modules, the React
SPA, PostgreSQL, OpenAPI and CI.

- Merged the encrypted backup into `apps/api/backup.py`: AES-256-GCM + scrypt,
  chunked streaming, keyring + snapshot in one file, verified restore.
- G findings: G01–G05 fixed with regression checks; G08 and G10 were already
  resolved; G06 and G07 are accepted limitations; G09 is open (no system libs
  for Firefox/WebKit here — the scripts take `BROWSER=`).
- The review's four recovery tests are preserved as `apps/api/test_backup.py`
  (5 tests, including "checkpoint required by default").
- Test count: 81 → 86; backup/restore checks 29 → 42.
- `docs/BACKUP.md` rewritten for the merged format.


## Eighth slice — the 3.0.1 variant (files.zip)

Merged from the uploaded 3.0.1 variant: encrypted pg_dump + HMAC-signed
manifest, PostgreSQL restore rollback (drops the database it created on
failure), database-name validation; its four tests kept as
`apps/api/test_backup_enc.py`. Test count 86 → 90; backup/restore checks
42 → 48. See `docs/SOURCE-RECONCILIATION.md`.


## Ninth slice — SECURITY.md, SBOM, crash-recovery drill, SDK

- **SECURITY.md** — responsible disclosure, supported versions, how the security
  model works, the honest limitation list, supply-chain section.
- **SBOM** — `docs/sbom.cdx.json`, CycloneDX 1.6, 124 components (Python + npm),
  validated against the official schema by `scripts/gen_sbom.py`; `test_sbom.py`
  keeps it honest.
- **Crash-recovery drill** — `tests/crash_recovery.py`, 15 checks: SIGKILL a
  process mid-transaction (SQLite), mid-backup, terminate a PostgreSQL backend
  mid-transaction, SIGKILL the HTTP server and restart it. Fixed what it found:
  a killed backup used to leave a partial file at the destination — the backup
  now writes `.tmp` and renames.
- **SDK** — `packages/sdk/python/bugython_sdk.py` and
  `packages/sdk/typescript/index.ts`, generated from `docs/openapi.json` by
  `scripts/gen_sdk.py` (82 methods each), exercised by `tests/sdk_smoke.py`
  (17 checks) and kept in sync by `apps/api/test_sdk.py`.
- `scripts/gen_openapi.py` fixed the root operationId (`get_root`).

## Tenth slice — RC11: the I-series recovery findings

Merged the 3.0.2 variant's I01–I05 fixes and completed I06–I10:

| ID | Fix | Test |
| --- | --- | --- |
| I01 | PostgreSQL restore requires a checkpoint | `tests/backup_restore.py` |
| I02 | PostgreSQL restore installs the archived keyring (`key_base`) | same |
| I03 | crash-safe SQLite restore: `.restoring` marker, `_recover()`, `interrupted restore` guard in `Store.__init__` | `apps/api/test_recovery_i.py` |
| I04 | a checkpoint for **every** tenant in the backup | `apps/api/test_recovery_i.py` |
| I05 | pg_dump is piped into the encryptor; pg_restore reads the decrypted stream — no plaintext dump on disk | `tests/backup_restore.py` |
| I06 | `docs/BACKUP.md` rewritten to match the code | — |
| I07 | CI/README/STATUS counts updated to the measured numbers (108 tests) | — |
| I08 | every shebang script is executable (git mode) | — |
| I09 | `app.verify_events_iter()` + `Store.iter_events()` + `GET /events?limit=N` | `apps/api/test_events_stream.py` |
| I10 | original Git ancestry grafted (`git replace --graft`): `git log` shows 30f8938…fcba78a + this line | — |

Test counts: 108 SQLite / 108 PostgreSQL; backup/restore 51 checks.

## Eleventh slice — the Bugython rebrand (Ultimate 4.0 MAX PRO)

Global rebrand BugBountython → **Bugython** (Ultimate 4.0 MAX PRO, "The Verifiable
Cybersecurity OS", Discover. Verify. Defend.): product name, the eight suite
identities (Bugython Arena / Guard / Proof / AI / Academy / Rewards / Remediate /
Intel), CLI (`bugython`), SDK class (`BugythonClient`), package names, OpenAPI
title/version, SBOM component, favicon + PWA manifest + SEO meta, docs.
Backward compatibility: legacy env var names, legacy DB filename, old CLI path,
old SDK import path and old class name all keep working (`test_rebrand_compat.py`,
5 tests). Signed receipts, keys, event chains, `legacy/`, `docs/history/` and the
Git history were not touched. See `docs/REBRAND.md`. Test count 108 → 113.


## Twelfth slice — the last 4 modules, MFA/session hardening, performance benchmark

- **40/40 modules wired.** ScopeGuard (scope policies: propose → admin approve signs the
  authorization → revoke; a scope change puts the challenge back to pending),
  AdminControl (aliases only, role change, disable/enable that kills sessions, audit),
  DuplicateIQ (scored duplicate candidates, aliases only, stored), RegressionGuard
  (evidence bound to commit + test id, `human_attested`, `verified: false`).
  `apps/api/extensions4.py`, `apps/web/src/PagesExt4.tsx`, `apps/api/test_extensions4.py` (5).
- **MFA + sessions** (`apps/api/authx.py`, `test_mfa.py` 6 tests): TOTP RFC 6238 with
  one-use-per-step replay protection, 8 recovery codes, login returns a short-lived
  mfa_token until the code is verified, 30-minute idle timeout, 10-session cap,
  list / rotate / revoke-all, disabled accounts cannot log in.
- **Performance benchmark** (`tests/perf_benchmark.py` → `docs/PERFORMANCE.md`).
- Test count 113 → 124 (SQLite and PostgreSQL), a11y 207 audits 0 violations.

## Thirteenth slice — OIDC, email verification, Hackbot model adapter, manual a11y review

- **Email verification** (`apps/api/emailverify.py`): `/register` creates an unverified
  account and a single-use token (24 h) that goes to the dev outbox (and SMTP when
  `BUGYTHON_SMTP_URL` is set); `POST /verify-email`, `POST /verify-email/resend`,
  `GET /email/status`, admin-only `GET /email/outbox`; `/submit` is refused until verified.
  Operator-provisioned accounts stay verified.
- **OIDC** (`apps/api/oidc.py`): authorization-code flow, discovery, JWKS, RS256 id_token
  signature + iss/aud/exp/nonce checks, single-use state, first login creates the user.
  Disabled (503) unless `BUGYTHON_OIDC_ISSUER/_CLIENT_ID/_CLIENT_SECRET` are set.
  Tested against a local mock provider (3 tests) — not against a real IdP.
- **Hackbot model adapter** (`apps/api/hackbot_llm.py`): OpenAI-compatible chat completions
  (`BUGYTHON_LLM_URL/_MODEL/_API_KEY/_TIMEOUT`), report text fenced as DATA, strict JSON
  schema validation, signed AI-decision receipt, human approval still required, rule
  baseline fallback on any failure. Tested against a local stub (6 tests); no real model
  is available here, so the baseline stays the default engine (`llm: false`).
- **Accessibility manual review** (`tests/a11y_manual_review.py` →
  `docs/ACCESSIBILITY-MANUAL-REVIEW.md`): 14 scripted manual checks; 3 findings fixed
  (unlabelled `<nav>`, no skip link, no live regions for messages); 14/14 now pass.
- OpenAPI 165 paths / 185 operations, SDK regenerated (109 methods); test count 124 → 138.

## Fourteenth slice — Bugython 4.0 × HackaSandbox

- **Execution infrastructure** (`apps/api/hacksandbox.py`): the real HackaSandbox
  Sovereign OS contract (schema `hackasandbox.sovereign.v1`): discovery, pinned
  runtime key, `POST /exec/jobs` (authorization-gated), status sync, cancel, judge
  approval, export, verify, evidence list. Fail closed everywhere.
- **Evidence**: HackaSandbox Ed25519 receipt verified against the pinned key,
  artifacts re-hashed, then an OSRP execution receipt binding tenant, challenge,
  authorization digest, policy digest, runtime identity, artifacts, commit, outcome.
- **Qualification**: `tests/hsx_integration.py` runs the real HackaSandbox server
  (Node 24) against the real Bugython API — 27/27 checks, including crash recovery.
- **UI**: Execution center, the four pillars (AGENT · ATTACK · DEFEND · SECURE) in
  the sidebar, SSO button and password-reset flow on the login screen.
- **Security**: CSP (`default-src 'self'`, no inline scripts) plus nosniff, frame
  denial, referrer, permissions, COOP/CORP, HSTS on every response; password reset
  by single-use email token that kills all sessions; 6 new tests.
- Version 3.1 → 4.0. Test count 138 → 144. Scorecard 73 → 80.

## RC24 slice — pinned educational workload catalog

- **Catalog**: `apps/api/workloads_catalog.json` (schema `bugython.workloads.v1`), three
  harmless fixtures under `fixtures/`, each with a `source_digest`; the catalog digest is
  pinned in `apps/api/workloads_pin.py` and recomputed on load (an edited catalog or
  fixture is refused). Regenerate with `scripts/gen_workload_catalog.py`.
- **`GET /workloads`** lists the catalog for any signed-in user and always reports
  `execution_enabled: false`. The signed authorization workflow stays in
  `execution_authorization.py` — one governance path, not two.
- 5 new tests (`apps/api/test_workloads.py`); API suite 161 → 166 on SQLite and PostgreSQL.

### RC24 catalog-to-preflight integration

Baseline CI run #51941358746 on 738d377 passed 7/7 jobs. New v2 preflight
requests bind one verified educational workload, full source identity,
catalog and reviewed policy digests, MFA, approved challenge and runtime pin.
Rechecks reject altered/missing/extra/symlinked source and stale policies.
The Execution Center and generated SDKs use this contract. Old v1 receipt
bytes remain intact as historical evidence. No runtime admission was enabled;
see docs/RC24-WORKLOADS.md for the remaining containment gates.

## RC30 slice — signed provenance and a reproducible archive

- `scripts/provenance.py make|verify`: hashes every shipped file, signs the manifest with the
  Bugython Ed25519 key (schema `bugython.provenance.v1`), and verifies signature + file list +
  every file on disk offline (missing, changed, unlisted and wrong-key cases all fail).
- `scripts/build_release.py`: deterministic ZIP (sorted entries, fixed timestamps and modes) —
  the same tree built twice gives the same SHA-256; `SHA256SUMS` inside the archive.
- 5 new tests (`apps/api/test_provenance.py`). API suite 173 → 178.

## RC25 slice — durable single-use admission with lease fencing

- `apps/api/execution_admission.py`: admit a signed approval exactly once (UNIQUE approval_id),
  idempotent by key (same lease returned), lease with an epoch, renew / complete / cancel /
  reclaim / sweep, every transition in one BEGIN IMMEDIATE transaction.
- A stale or expired lease cannot complete; reclaim bumps the epoch and fences the old worker.
- 6 tests (`apps/api/test_execution_admission.py`) built on the signed-preflight harness.
- Execution stays disabled: `POST /exec/jobs` is still 403 and `execution_enabled` is false.

## RC25/RC27 slice — signed checkpoints with rollback detection

- `apps/api/checkpoints.py`: `POST /checkpoints` signs the current tenant chain head
  (count + head) with the Bugython Ed25519 key; `POST /checkpoints/<id>/verify` re-checks
  the signature, that the live event at that position still has the checkpointed hash
  (rewrite) and that the live chain is not shorter (rollback).
- 6 tests (`apps/api/test_checkpoints.py`): valid, rollback, rewritten history, events
  appended after, tampered checkpoint, tenant isolation.

## RC29 slice — combined SBOM refresh

- `docs/sbom.cdx.json` regenerated (CycloneDX 1.6, schema-validated, 125 components):
  Python + npm dependencies plus the vendored HackaSandbox source
  (`pkg:github/CodesbyFebin/HackAsandboX@5719add…`, manifest hash pinned).
- `scripts/gen_sbom.py` adds that component; `test_sbom` still passes.

## RC29 slice — SBOM covers the HackaSandbox dependency inventory

- `scripts/gen_sbom.py` now parses the vendored `integrations/hackasandbox/source/pnpm-lock.yaml`
  and adds its packages (deduped by purl against Bugython's own npm SBOM).
- `docs/sbom.cdx.json`: **975 components**, all unique purls, validated against the CycloneDX 1.6 schema.

## RC29 slice — containers and the pinned model in the SBOM

- `docs/sbom.cdx.json`: **980 components** — adds the three container base images
  (`python:3.12-slim`, `node:20-slim`, HackaSandbox `node:24-bookworm-slim`), the pinned
  `SmolLM2-135M-Instruct-Q4_K_M.gguf` (SHA-256 `2e8040ce…`, HuggingFace revision
  `09816acd…`) and the `llama.cpp` b13717 build, both taken from the HackaSandbox
  qualification workflow.
- **Open finding:** the Bugython Dockerfile pins image *tags*, not digests.

## RC29 slice — containers and the pinned model in the SBOM (after the RC29 generator rewrite)

- `scripts/gen_sbom.py` (deterministic, offline) now also emits `runtime_components()`:
  `python:3.12-slim`, `node:20-slim`, HackaSandbox `node:24-bookworm-slim`,
  `SmolLM2-135M-Instruct-Q4_K_M.gguf` (SHA-256 `2e8040ce…`, HF revision `09816acd…`) and
  `llama.cpp` b13717 — the model and llama.cpp pins come from the HackaSandbox
  qualification workflow.
- `docs/sbom.cdx.json`: 133 top-level components (the HackaSandbox component carries its
  922 nested dependency components). **Open:** Dockerfile images are tag-pinned, not digest-pinned.

## Design reference received (J10)

- `docs/design-reference/` — the readable Hacker Green reference UI (App.tsx 3,690 lines,
  20 tabs, index.css, two hero images) from the uploaded tarball, with a README stating
  its backend contract (`POST actions` → `records.list/create/replace`) and why it is a
  reference rather than the shipped interface (the SPA calls the Bugython REST API).

## RC28 slice — Notebook (simulated kernel) from the Huntstrong reference

- `apps/api/notebook_kernel.py` (rule-table kernel, no code executed) and `apps/api/notebooks.py`
  (notebooks + cells, run one / run all, tenant-scoped) — `docs/NOTEBOOK.md`.
- SPA page `#/notebook` (`apps/web/src/Notebook.tsx`): cell editor, four output kinds, variables.
- 6 tests (`apps/api/test_notebooks.py`); OpenAPI 137 paths / 148 operations.

## RC28 slice — Unified layout adopted in the SPA

- `apps/web/src/Unified.tsx`: the six views COMMAND · ATTACK · DEFEND · SECURE · PROOF · MODULES
  from the `variants/bugython-unified` reference, over the same 40 modules
  (`docs/UNIFIED-LAYOUT.md`).
- Wired to the REST API: `GET /stats` for the COMMAND counts, `GET /challenges` + `POST /join` for ATTACK, `GET /checkpoints` and
  `POST /checkpoints/<id>/verify` for PROOF. Agent roster / ASI table / role bundles are the
  reference's static taxonomy, labelled as a catalogue.
- `tests/a11y_audit.py` walks the six views in every role: 240 pages, 0 violations; e2e SPA passes.

## RC28 slice — Notebook export (.ipynb) and restart

- `GET /notebooks/<id>/export` — nbformat 4.5 export, outputs marked simulated;
  `POST /notebooks/<id>/restart` clears outputs and run counts.
- SPA: **Download .ipynb** and **Restart kernel** buttons.
- From the compiled HuntStrong artifact (it showed both; the React source did not).
- 8 notebook tests; OpenAPI 139 paths / 150 operations.

## RC28 slice — Unified views completed (BOUNTY, LAB, PLATFORM)

- The merged prototype `variants/unified-platform/bugython-unified-platform.html` has nine views;
  the SPA now has all nine. BOUNTY ← `GET /submissions`, LAB = the Notebook page,
  PLATFORM ← `GET /health` + `GET /stats` + `GET /workloads` (execution disabled shown live).
- a11y audit walks nine views × five roles: 255 pages, 0 violations.

## RC28 slice — FORGE and BOARD views from the AgenticGit and Blackboard references

- `#/forge` — the signed event chain (`GET /events`) as commits, checkpoints as anchors,
  plus the reference's 4-model registry (static catalogue).
- `#/board` — `GET /agents` agent actions (agent, action, subject, state, time).
- a11y audit walks 11 views × 5 roles: 265 pages, 0 violations.

## RC28 slice — Notebook languages (python/js/bash) and hash-chained receipts

- Cells carry a `lang` (python | javascript | bash); `notebook_kernel.run` dispatches to a
  simulator per language. A scan to anything but 127.0.0.1 is refused.
- Every run/restart appends a receipt to a hash chain; `GET /notebooks/<id>/receipts`.
- 11 notebook tests; 258 tests total on SQLite and PostgreSQL; OpenAPI 140 paths / 151 ops.

## RC28 slice — second upload deltas

- BOARD: eight planes + four deployment modes catalogue (reference), live table unchanged.
- Notebook bash: `kali` readiness line from the 1,704-line Colab build.
- References updated: `unified-platform_1.html` (11 views), `colab-notebook` (1,704 lines).

## RC28 slice — KALI and COMPETE views (13 views)

- `#/kali` — the reference's 11-tool readiness catalogue (static, labelled; nothing runs).
- `#/compete` — `GET /leaderboard` + `GET /challenges` pools.
- The reference's 60-module / 12-suite list was NOT adopted: the product declares 40 modules, 8 suites.
- a11y audit: 275 pages, 0 violations.


## RC30.6 — full-stack candidate and HTML5 reference adoption (2026-12-28)

This section supersedes older historical statements above when they conflict with the current exact-head release state. Earlier test counts and scorecards are retained as historical reports, not reasserted as fresh RC30.6 evidence.

### Current source

- Active draft PR #3; branch `feat/ultimate-4.0-max-rc21`.
- Latest source commit after the README and HTML5 reference contract updates: see the branch head and PR for the exact commit.
- 40 production product modules remain declared in `apps/web/src/modules.ts`. The uploaded HTML5 reference includes a separate 60-entry catalogue and 13 navigation views. Reference-only entries are design proposals, not production modules.
- `docs/HTML5-REFERENCE-ADOPTION.md` documents which HTML5 behaviors are visual reference, which are real backend integrations, and which must remain labelled as simulated.
- README was rewritten to remove stale claims that the prototype's browser-local store, simulated engines or old ZIP are the final full-stack product.

### Full-stack distribution work

- Same-origin React SPA and Python API.
- Static PWA manifest served with the correct manifest MIME type and safe static-path containment.
- Browser E2E covers shell, manifest, favicon, health and anonymous API denial.
- Runtime candidate updated to RC30.5: two fresh builds, byte comparison, SHA-256 manifest, fresh extraction, offline startup, PWA/static assets, public signing key, protected API denial and GitHub OIDC/Sigstore provenance verification.
- Docker image builds the React SPA and serves it with the Python API. This is distinct from the portable offline runtime candidate.

### Exact-head qualification

The following workflow IDs belong to an earlier exact source head and are not current-head passes:
- CI #52156085539
- installed image #52156085543
- runtime candidate #52156085548

Their last observed states were queued/pending. Earlier jobs cancelled by per-ref concurrency are not passes.

A new commit after this status section update will trigger a new exact-head run set. No workflow result is promoted to PASS until GitHub reports completion and the logs/artifacts are inspected.

### Outstanding release gates

- Exact-head SQLite/PostgreSQL and Chromium/Firefox/WebKit CI.
- Installed-image SBOM and vulnerability report.
- Fresh runtime ZIP, SHA-256, independent extraction/startup and attestation verification.
- Real defensive inference for both pinned HackaSandbox models, with raw reports and independently recomputed scores.
- Independent signer/checkpoint custody and rollback test.
- Human screen-reader/assistive-technology review.
- External Kaggle/Colab provider-side tests with user-owned accounts.
- Production-like combined database/keyring and any separately used Git object-store recovery drill.

**Release: NO-GO.** No 100/100 claim, production deployment, merge, tag or public release.
