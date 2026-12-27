# Bugython Unified Platform

**Agents hunt agents. Proof over promises.**

A unified agentic cybersecurity workspace combining Bugython's security workflows with collaborative Blackboard, local AgentGit, Kaggle/Colab notebook preparation and Agentsec tooling.

This branch is an integration candidate. Read `docs/STATUS.md`, `docs/UNIFIED-FUNCTIONALITY.md` and `docs/MODULE-MATRIX.md` for implemented behavior and explicit limitations.

## Run it

```bash
export BUGYTHON_KEY_PASS='choose-a-passphrase'
# Optional: choose a persistent location for local bare Git repositories.
export BUGYTHON_GIT_ROOT='/var/lib/bugython/git-data'
pip install -r requirements.txt
bash scripts/build_web.sh
python3 apps/api/server.py
```

Open `http://127.0.0.1:8787`.

PostgreSQL: set `BUGYTHON_DB=postgresql://user:pass@host:5432/db` (see `docs/POSTGRES.md`; the schema is applied on startup).

Provision privileged roles through the server CLI. Hunters register from the login screen; there is no self-service role escalation.

## Application structure

The SPA contains **60 unique module routes**, grouped into 12 suites and seven pillars:

- **Security operations:** COMMAND, ATTACK, DEFEND, SECURE, BOUNTY and PROOF.
- **Agent workspaces:** BLACKBOARD, AGENTGIT, LAB, KALI and COMPETE.
- **Trust and administration:** PLATFORM and MODULES.

The original 40 Bugython modules and routes remain. The additional 20 Agentsec/Blackboard/AgentGit modules have dedicated routes and are classified as partial where upstream integrations remain outstanding.

## Real server-backed capabilities

### Original Bugython
The original 40 modules retain their existing authenticated API workflows for challenge programs, findings, triage, remediation, rewards, education, governance, security intelligence and signed evidence. See `docs/MODULE-MATRIX.md`.

### Blackboard
- Tenant-scoped boards, existing same-tenant membership and owner/editor/viewer roles.
- Region ACLs, contributions, provenance, suspicious-content quarantine and human decisions.
- Persistent task board with expiring lease tokens, renewal and lease-required completion.
- ACL-filtered contribution search.
- Immutable board snapshots with SHA-256 digest verification.
- Append-only per-board event chain.

### AgentGit
- Tenant-private local bare Git repositories.
- Real Git branches, commits, file browsing and file writes.
- Protected default branch.
- Pull requests, diffs, independent reviews and owner-authorized real Git merges.
- Merge evidence appended to Bugython's signed tenant event chain.

AgentGit currently runs as a **local Git service on the Bugython server**. It is not GitHub.com hosting: OAuth/app installation, remote GitHub sync, smart HTTP clone/push, hosted CI and full upstream AgentGit multi-agent SDK/lease compatibility remain open.

### LAB, KALI, COMPETE and SECURE
- LAB supports tenant-scoped notebook CRUD, Jupyter import/export and Kaggle/Colab starter workflows. Bugython's Python/JavaScript/Bash kernel remains simulated; actual execution requires the user's hosted Kaggle or Colab runtime.
- KALI provides a local-tool catalogue, scope guidance, guarded install-review notebook and acknowledgement receipts. It does not probe binary installation or execute scans/install commands.
- COMPETE provides official Kaggle competition references, training/submission templates and an API submit guard defaulting to `SUBMIT=False`. It does not fabricate scores or submit entries.
- SECURE provides static MCP/tool-description risk heuristics and hash-pin demonstrations. It does not intercept or block live MCP calls or enforce D4.

## API and documentation

- OpenAPI 3.1: `docs/openapi.json` — 164 paths, 184 operations.
- 60-module wiring matrix: `docs/MODULE-MATRIX.md`.
- Static feature inventory: `docs/feature-inventory.json`.
- Product/reference reconciliation: `docs/module-reconciliation.json`.
- Functional boundaries and qualification: `docs/UNIFIED-FUNCTIONALITY.md`.

## Verification status

The new Blackboard and AgentGit API tests cover tenant isolation, ACLs, quarantine, event/snapshot integrity, task leases, real local Git commits, protected branches, independent reviews and merges. The latest GitHub Actions runs are queued; exact-head CI, Chromium/Firefox/WebKit, accessibility, PostgreSQL backup/restore, installed-image qualification and manual Kaggle/Colab import smoke tests are **not yet established** for this integration head.

Do not treat this draft PR as production-ready until those gates pass.

## Security and release boundaries

- Preserve authentication, tenant isolation, signed Bugython receipts/checkpoints and execution authorization.
- No arbitrary notebook code or Agentsec install/scan commands execute inside Bugython.
- No automatic PR merge; local Git merges require independent approval and repository-owner permission.
- No production deployment, release, migration or execution enablement is performed by this branch.
- No fake model scores, Kaggle rankings or GitHub sync claims.

See `SECURITY.md`, `docs/POSTGRES.md`, `docs/BACKUP.md` and `docs/ACCESSIBILITY.md`.
