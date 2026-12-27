# HTML5 Unified Platform Reference — production adoption contract

The uploaded `bugython-unified-platform (6).html` is retained as a visual and interaction reference for Bugython Ultimate 4.0 MAX PRO. It is a single-file browser prototype, not a production backend or a trusted source of execution evidence.

## What the reference contains

- Phosphor-green terminal shell, responsive sidebar, operator bar and replayable boot overlay.
- Dashboard, Hunt, Defend, Secure, Bounty Board, Proof Vault, AgentGit FORGE, Blackboard, Catalog, LAB, KALI, COMPETE and Platform views.
- Agent fleet, hunt/bounty workflows, notebook authoring, local Git-like object storage, Blackboard records, receipts, KALI and competition workflows.
- A 20-second visual boot sequence and optional browser sound.

## Data and execution boundaries found in the reference source

The reference explicitly declares that its records backend uses browser `localStorage`. The `DB` helper stores collections under `bugython:<collection>`; the AgentGit-like `GitStore` persists objects and repositories under `bugython:gitfs_*`. These are browser-local records, not shared multi-user Git hosting or a server-side tenant database.

The reference also labels the Hunt engine and Python/Bash notebook kernels as simulated. Its boot sequence includes counters, agent/target rosters and example activity. Those values must not be presented as live service telemetry.

## Production adoption mapping

| Reference capability | Production integration boundary | Required evidence |
|---|---|---|
| Shell, terminal-green theme, sidebar, responsive layout | React SPA and authenticated application shell | Browser E2E in Chromium, Firefox and WebKit |
| Replay boot | Authenticated session identity check; no fake delay | Valid, revoked and timed-out session tests |
| Dashboard KPI and proof receipts | Authenticated API records only | API response-to-UI E2E; no hard-coded counts |
| Agent fleet and governance | Server-side tenant-scoped registry and policy records | RBAC, tenant-isolation and audit tests |
| Hunt / Attack | Authorized lab-only orchestration; no real external target without explicit scope | Safe fixture tests, containment and authorization review |
| Defend / Secure | Deterministic controls and defensive review; advisory output only | Frozen benchmark, independent recomputation, human review |
| Proof Vault | Existing signed receipt/checkpoint verifier | Independent signature and rollback tests |
| AgentGit FORGE | Actual Git repositories only where server Git storage is installed and qualified | Git object integrity, RBAC, merge and recovery tests |
| Blackboard | Server-side tenant ACLs, durable records and event chain | PostgreSQL/SQLite, concurrency and recovery tests |
| LAB notebooks | Jupyter export/import; hosted runtimes use user-owned accounts | Provider-side Kaggle/Colab evidence; no simulated kernel claims |
| KALI | Local-tool catalogue and user-controlled execution only | Explicit authorization, sandbox boundary and install provenance |
| COMPETE | Training/submission preparation; provider submission only with user authorization | Provider receipts and reproducible score evidence |

## Do not promote these prototype behaviors as production functionality

- Browser `localStorage` persistence is not server persistence, tenant isolation, backup or disaster recovery.
- A Git-like content-addressed object model is not a native Git repository unless the server-side Git plumbing and refs are verified.
- Browser-only agent rosters do not establish running model agents.
- A notebook preview does not establish Python/Bash execution or hosted Kaggle/Colab inference.
- Visual boot counters, random hardware readings, generated activity and example bounties are not operational telemetry.
- Hashes in a client-only receipt chain are not independently signed receipts or proof of signer custody.
- A simulated attack or lab event is not a real scan, exploit, vulnerability or remediation.

## Release rule

Keep the uploaded HTML as a reference fixture. Port its visual design and useful interaction patterns into the React application, then wire each action to an authenticated API or label it clearly as a local preview. Do not replace the production API, tenant store, Git object database, signed receipt system, authorization checks or benchmark verifier with prototype JavaScript.

Release only after exact-head CI, three-browser E2E, PostgreSQL recovery, installed-image security, reproducible runtime build, signed provenance, independent signer custody and human accessibility review have evidence.
## RC30.6 — supplied revised reference

Reviewed the attached `bugython-unified-platform (6)(1).html` (SHA-256
`e58271fb883c32a5364d38383b154a8a4d7540b6bea732168caa263491a98eb6`).
The authenticated SPA now groups its primary workspace routes into Operate and
Prove, matching the reference's navigation hierarchy while retaining all
existing routes, role checks and records. Selecting a mobile route closes the
menu and moves focus to the main content; Escape returns focus to the nav
toggle. Replay Boot's verified-session notice is in the primary content flow
rather than a separate grid item. Browser regression assertions cover these
interactions; browser qualification remains required. The prototype's sound,
artificial boot delay, simulated counters and arbitrary JavaScript notebook
execution were not imported.
