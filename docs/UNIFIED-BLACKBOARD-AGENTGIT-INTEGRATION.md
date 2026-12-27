# Bugython Unified: Blackboard + AgentGit Integration

Status: integration branch baseline and source audit. This document is the acceptance contract for wiring the uploaded Blackboard V5 and AgenticGit UI capabilities into Bugython's existing tenant-aware API. It is not a claim that every feature is already integrated.

## Source inputs

- Blackboard Full Stack V5 upload: `App.tsx`, `index.css`.
- AgenticGit / GitHub Agents & Models upload: `App.tsx`, `index.css`.
- Bugython target: existing `apps/web/src/Unified.tsx`, `apps/web/src/App.tsx`, `apps/api`, signed event/checkpoint and execution authorization subsystems.
- AgentGit reference repository: `CodesbyFebin/AgentGit`.

## Integration principles

1. Preserve Bugython's existing auth, tenant isolation, roles, signed receipts, checkpoints, authorization preflight and disabled execution boundary.
2. Reuse capabilities, workflows and interaction patterns; do not transplant seeded demo data as production records.
3. One canonical Bugython identity and tenant context. Every Blackboard object, AgentGit repository, task, lease, review, receipt and audit event is tenant-scoped.
4. No false "live" indicators. A function is live only when backed by a tested server endpoint and persistent storage.
5. Git operations must use real Git objects/refs and enforce RBAC and protected-branch policy server-side. UI-only merges are prohibited.
6. Preserve historical Bugython and AgentGit receipts without rewriting their canonical encodings. New receipt formats must be versioned and independently verifiable.
7. Agent execution remains disabled unless separately qualified, explicitly authorized and safely contained.

## Blackboard capability map

### Workspace and collaboration
- Multiple boards with descriptions, owners and membership.
- Regions/knowledge partitions with premises, sequence numbers and ACLs.
- Contributions with provenance, author/agent/model, token/cost metadata, validity windows, supersession links and feedback.
- Search and region-scoped knowledge retrieval.
- Board event stream and auditable contribution history.
- Roadmap and task board with agent assignment and status.
- Human review/decision flow for proposed agent contributions.

### Agent and orchestration
- Agent registry with role, capability and model metadata.
- Notebook, server, swarm and cluster operating modes.
- Task dispatch, claim/lease, bounded execution steps and status reporting.
- MCP tool catalog and typed tool invocation.
- A2A handoff and coordination records.
- Model cost accounting and usage visibility.
- Concurrency controls, sequence checks and idempotent writes.

### Safety and governance
- Prompt-injection / poisoned-contribution screening.
- Provenance checks and source attribution.
- Region ACL enforcement on reads and writes.
- Quarantine, supersede and delete flows with audit evidence.
- Human approval for sensitive board mutations.
- Tenant-scoped retention, export and deletion.

## AgentGit capability map

### Repository and source control
- Repository registry, visibility and membership.
- Real branches, commits, trees, blobs, file browser and diffs.
- Git smart HTTP clone/fetch/push where supported by the integrated service.
- Protected branches and force-push restrictions.
- Pull requests with immutable base/head snapshots, diffs, reviews and conflict reporting.
- Merge strategies: merge commit, squash and fast-forward, only through a real Git merge engine.

### Agent coordination
- Agent principals, model identity and capabilities.
- Task intent queue, write scopes, priority and rewards.
- Exclusive time-bounded leases, renewal, release and expired-lease garbage collection.
- Submission and evaluation gates.
- Pipeline / CI status linked to exact commit SHAs.
- Scoped API keys, revocation and key lifecycle.

### Proof and trust
- Hash-chained receipts, Merkle proofs and independent verification.
- Commit/tree/diff digest binding.
- Agent identity, prompt hash, tool-call trace and policy decision binding.
- Receipt verification before protected merges.
- Audit events for task, lease, review, key, branch and merge transitions.
- Historical receipt compatibility and explicit schema versions.

## Shared Bugython integration

- COMMAND dashboard: combined security, board, agent, task, repository, pipeline and proof summaries.
- BOARD: replace the current narrow agent-action listing with boards, regions, contributions, ACLs, tasks, agent roster and decision queue.
- FORGE: retain Bugython event/checkpoint evidence while adding real repositories, branches, commits, PRs, reviews and merge status.
- AGENTS: unified identity registry, with distinct capabilities and least-privilege scopes.
- TASKS: one coordination view; tasks retain source-system and tenant identity.
- PROOF: verify native Bugython receipts and AgentGit receipts through versioned adapters; never silently reinterpret one as the other.
- AUDIT: append-only cross-module event references with actor, tenant, correlation ID and object digest.

## Uploaded-source audit: important limitations

The uploaded Blackboard frontend starts from seeded boards, regions, agents, contributions, tasks and events. It calls generic `records.list/create/replace/delete` actions for persistence, but several views can still operate from local seeded state. Its demo reset restores seed data. Those seeds must not be imported as real tenant data.

The uploaded AgentGit frontend initializes repositories, commits, pull requests, branches, issues, pipelines, models and keys from hard-coded arrays. It loads selected collections from generic records storage, but that is not equivalent to the full Git server described by the separate AgentGit repository README. UI decisions and sample merge controls are not proof of actual Git operations. Production integration must call real repository services and verify the resulting Git refs and signed receipts.

The uploaded Blackboard / AgentGit apps use `fetch("actions")` with generic records actions. Bugython's existing API is a different authenticated API contract. Do not point these clients at Bugython endpoints without a deliberate adapter, auth propagation, schema validation, tenant scoping and tests.

## Required implementation gates

- [ ] Source inventory and feature-preservation matrix for all uploaded screens and actions.
- [ ] API/schema design and migrations for boards, regions, contributions, memberships, ACLs, agent principals, tasks, leases, repositories, branches, PRs, reviews and cross-module audit references.
- [ ] Authenticated tenant-scoped service adapters; deny-by-default authorization tests.
- [ ] Blackboard CRUD, sequence conflict, idempotency, ACL, quarantine and supersession tests.
- [ ] AgentGit real Git object/transport, protected branch, stale-base, merge conflict, review and receipt tests.
- [ ] Cross-module receipt verification and historical compatibility tests.
- [ ] UI integration with loading, empty, error and success states; no seeded records presented as live.
- [ ] Chromium, Firefox and WebKit end-to-end tests; accessibility and keyboard qualification.
- [ ] SQLite and PostgreSQL migration, backup/restore and concurrency qualification.
- [ ] SBOM, provenance, reproducible distribution and fresh CI on the exact candidate head.

## Explicitly not enabled by this integration baseline

- Arbitrary agent code execution.
- Automatic merge of pull requests.
- Production model claims or benchmark scores from the static UI.
- Import of sample users, credentials, API keys, tasks, commits or receipts.
- Deployment, release or production data migration.

## Completion rule

A feature is complete only when its server-side implementation, authorization boundary, persistence, negative tests, browser interaction and evidence are all verified on the exact commit. Keep the integration PR draft until the release gates pass.


## HTML5 preview reference

The latest uploaded standalone HTML5 file, `bugython-unified-platform (2).html`, is the canonical visual/interaction reference for the next preview pass. Use its unified dark terminal-green visual language, responsive header/navigation, compact status bar, command dashboard, workbench panels, Blackboard plane and AgentGit/Forge plane as the design baseline.

Important distinction: the reference is a standalone browser prototype. Its localStorage-backed records and browser-side hash/receipt demonstrations are preview behavior only. Do not treat them as Bugython server persistence, tenant isolation, Git server operations, trusted signatures or production execution. The application preview must replace each demo data path with the authenticated Bugython API or explicitly label it as a local-only prototype.

Preview acceptance:
- Match the HTML5 reference layout and visual hierarchy across desktop and mobile.
- Preserve Bugython's route/module functionality and grouped workspace architecture.
- Keep Blackboard and AgentGit actions visible only where implemented; label unavailable integrations honestly.
- Keep all authorization, execution-disabled and human-approval boundaries intact.
- Verify browser navigation, keyboard access, reduced motion and responsive layouts before calling the preview qualified.
