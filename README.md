# Bugython Ultimate 4.0 MAX PRO

**The Verifiable Agentic Cybersecurity OS — AGENT · ATTACK · DEFEND · SECURE**

One React/TypeScript SPA and Python API, with SQLite by default and PostgreSQL support. The signed OSRP lifecycle, independent verifier and existing 40 product modules are preserved. HackaSandbox remains an independent repository and execution service.

> Proof over promises. See [STATUS.md](docs/STATUS.md) for the evidence-backed capability and release status.

## Run locally

Requirements: Python 3.12, Node.js 24 and npm.

```bash
export BUGYTHON_KEY_PASS='choose-a-strong-local-passphrase'
python3 -m pip install --require-hashes -r requirements.txt
bash scripts/build_web.sh
python3 apps/api/server.py
```

Open http://127.0.0.1:8787. The API and built SPA share one origin. For a local start after the frontend build, use `bash scripts/start.sh`.

PostgreSQL is optional. Set `BUGYTHON_DB=postgresql://USER:PASSWORD@HOST:5432/DB` and follow [POSTGRES.md](docs/POSTGRES.md). Do not commit credentials or production signing keys.

Provision elevated roles through the server CLI; public registration cannot self-escalate:

```bash
python3 apps/api/server.py add-sponsor sponsor@example.invalid
python3 apps/api/server.py add-judge judge@example.invalid sponsor@example.invalid
```

## Product workspaces

The production React application declares **40 product modules in 8 suites** across the AGENT / ATTACK / DEFEND / SECURE pillars. The 60-module HTML5 file is a separate design/interaction reference; its additional entries are not silently counted as production modules.

The source reference is retained as [HTML5 Reference Adoption](docs/HTML5-REFERENCE-ADOPTION.md). Its browser-local `localStorage` records, simulated Hunt engine, simulated Python/Bash notebook kernels, visual boot telemetry and local Git-like store are not production services. The React application keeps authenticated server APIs, tenant boundaries and signed evidence as the production source of truth.

## Core lifecycle

`challenge → operator approval → authorized hunter join → submission → judge decision → remediation → regression → credential → verifiable receipt`

The OSRP protocol package and independent offline verifier are retained. Read [SOURCE-RECONCILIATION.md](docs/SOURCE-RECONCILIATION.md), [MODULE-MATRIX.md](docs/MODULE-MATRIX.md), and [openapi.json](docs/openapi.json) for implementation detail.

## Verification

Run the repository's local qualification entry point:

```bash
bash scripts/verify_all.sh
```

The CI workflow includes SQLite/API tests, PostgreSQL 16 and backup/restore, Chromium/Firefox/WebKit E2E and accessibility checks. The installed-image workflow and offline runtime candidate are separate gates. A source declaration or queued workflow is not a passing result.

## Runtime candidate

The exact-commit Linux x86_64 candidate is built by `.github/workflows/runtime-candidate.yml`. It performs two clean builds, byte-compares archives, verifies SHA-256, extracts into a fresh directory, starts the app offline, checks the SPA/PWA and protected API boundaries, and verifies GitHub build provenance.

No runtime archive is described as final until that workflow has completed successfully and its artifact, checksum and attestation have been independently inspected. See [RUNTIME-CANDIDATE.md](docs/RUNTIME-CANDIDATE.md).

## Security and honest limits

- Authorized lab activity only; execution remains governed by policy, authorization and the isolated HackaSandbox service.
- The defensive AI benchmark is not a substitute for independent human security assessment.
- Deterministic baselines are not real model inference. Model accuracy is claimed only from retained, independently recomputed model-run evidence.
- Browser-local prototypes and generated example telemetry are not production records.
- PostgreSQL, installed images, external provider integrations and runtime artifacts must be qualified on the exact commit before release.
- Human screen-reader assessment and independent signer/checkpoint custody are separate release gates.
- No production deployment, public release or automatic merge is implied by this repository.

## RC30.6 source state

Bugython PR #3 is the active unmerged draft integration branch. Current head and workflow status are recorded in the PR and [Actions](https://github.com/CodesbyFebin/Bugython/actions). Keep it open for review until all exact-head gates pass.

### RC31 controlled reconciliation

See [RC31 reconciliation](docs/RC31-RECONCILIATION.md) for the additive Blackboard, source-only notebook export and default-disabled local Git review workspace, safeguards and open qualification gates.

## RC34 integration review (draft only)

See [RC34 reconciliation](docs/RC34-RECONCILIATION.md). This branch preserves the PR3 security baseline and adopts 22 partial catalog routes from PR4. It is not approved for release.
