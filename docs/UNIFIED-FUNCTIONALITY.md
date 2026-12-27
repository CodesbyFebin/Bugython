> Historical PR4 design/review record. Not evidence of current RC34 support or release qualification. See RC34-RECONCILIATION.md for current boundaries.

# Bugython Unified — functional workspace implementation

This document distinguishes implemented server-backed behavior from preview/reference-only capabilities. It is not a production-readiness claim.

## 60-module application routing

- The module catalog contains 60 entries, each with a unique route.
- The original 40 Bugython routes remain wired to their existing module pages.
- The 20 added routes land on the owning functional workspace: AgentGit, Blackboard, KALI or COMPETE.
- Module cards and suite grouping use the same catalog; no new route falls through to a dead placeholder page.

## Blackboard — persistent collaborative workspace

Server-backed endpoints:
- `GET/POST /blackboard/boards`
- `GET/POST /blackboard/boards/{id}/members`
- `GET/POST /blackboard/boards/{id}/regions`
- `GET/POST /blackboard/boards/{id}/contributions`
- `POST /blackboard/boards/{id}/contributions/{contribution_id}/decision`
- `GET/POST /blackboard/boards/{id}/tasks`
- `POST /blackboard/boards/{id}/tasks/{task_id}/state`
- `GET /blackboard/boards/{id}/events`
- `POST /blackboard/boards/{id}/search`
- `GET/POST /blackboard/boards/{id}/snapshots`
- `GET /blackboard/boards/{id}/snapshots/{snapshot_id}` (digest verification)
- `POST /blackboard/boards/{id}/tasks/{task_id}/claim`
- `POST /blackboard/boards/{id}/tasks/{task_id}/renew`
- `POST /blackboard/boards/{id}/tasks/{task_id}/complete`

Features:
- Tenant-scoped board creation and listing; no seeded demo records.
- Existing same-tenant user membership, owner/editor/viewer roles.
- Region ACL visibility and contribution write enforcement.
- Persisted contributions with provenance and token/cost metadata.
- Suspicious instruction content is quarantined for human review; content is never executed.
- Human accept/reject/quarantine decisions.
- Persistent tasks with explicit state transitions and single-owner expiring leases (claim, renew, complete); completion requires a valid lease token.
- Search over active contributions with region ACL filtering.
- Immutable board snapshots with SHA-256 digest verification.
- Per-board append-only SHA-256 event chain; UI checks sequence and previous-hash links (not a signature claim).

## AgentGit — real local Git service

Server-backed endpoints:
- `GET/POST /agentgit/repos`
- `GET/POST /agentgit/repos/{id}/branches`
- `GET /agentgit/repos/{id}/commits`
- `GET /agentgit/repos/{id}/files/{branch}`
- `GET /agentgit/repos/{id}/file/{branch}/{path}`
- `POST /agentgit/repos/{id}/files`
- `GET/POST /agentgit/repos/{id}/pulls`
- `GET /agentgit/repos/{id}/pulls/{id}/diff`
- `POST /agentgit/repos/{id}/pulls/{id}/review`
- `POST /agentgit/repos/{id}/pulls/{id}/merge`

Features:
- Server-created local bare Git repositories stored under a tenant-hashed directory.
- Real Git commits, branches, file writes/reads, commit history, pull-request diffs and Git merge operations using argv-based subprocess calls (no shell).
- Relative path validation, file size limits, bounded Git command timeouts.
- Protected default branch: changes must be committed on a feature branch.
- Pull request must receive a latest approved review by someone other than its author.
- Only repository owner/admin can merge.
- Merge appends a signed Bugython tenant event receipt.
- Repository metadata, pull requests, reviews and audit chain persist in SQLite; PostgreSQL schema is included in the migration.
- Branch names currently use one path segment (letters, digits, dot, underscore, hyphen) to keep file browser routing unambiguous.

Explicit boundary:
- This is a local Git service on the Bugython server, not GitHub.com hosting. External GitHub OAuth/app installation, remote sync, smart HTTP clone/push, hosted CI integration, multi-agent task leasing and full upstream AgentGit SDK compatibility remain outstanding.
- Local Git storage requires a writable persistent `BUGYTHON_GIT_ROOT` or application data directory and an installed Git executable.

## LAB, KALI, COMPETE and SECURE

- LAB has tenant-scoped notebooks, cells, Jupyter import/export, Kaggle/Colab templates and hash-chained notebook receipts. Bugython's Python/JS/Bash kernel remains simulated.
- KALI is a tool catalogue and acknowledgement workflow, not a binary installation detector; no scan or install commands execute in Bugython.
- COMPETE provides official Kaggle links and training/submission templates. It does not fabricate model scores or submit to Kaggle. The API submission cell defaults to `SUBMIT=False`.
- SECURE's MCP/RUGPULL scanner is static heuristic analysis. It does not intercept or block live MCP calls; local hash pins are not server-enforced policy.

## Qualification gates

- [ ] Exact-head CI green (API SQLite tests, OpenAPI/protocol, Chromium/Firefox/WebKit, axe accessibility, PostgreSQL backup/restore, installed image).
- [ ] Blackboard API tests green for CRUD, tenant isolation, region ACLs, quarantine, membership and event-chain consistency.
- [ ] AgentGit API tests green for real Git repository creation, branch protection, file writes/reads, commit history, independent review and actual merge.
- [ ] Manual browser E2E for every new route and all existing 40 module routes.
- [ ] Persistent-volume backup/restore and Git repository recovery test.
- [ ] Manual Kaggle and Colab import smoke tests in user-owned accounts.
- [ ] External GitHub sync and hosted CI integration separately qualified.

No production deployment, release, PR merge or execution enablement is performed by this change.
