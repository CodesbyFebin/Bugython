# Design reference — Bugbountython_8_ (Hacker Green UI)

`App.tsx` (3,690 lines), `index.css` and the two hero images in `assets/` come from the
uploaded `Bugbountython_8_.tar.gz` (2026-12-27). This is the readable form of the Hacker
Green design reference that was previously only available as a damaged HTML file.

## What it is

A single-file React reference UI with **20 tabs** — Arena, Challenges, Submit, Hackbot,
Leaderboard, Triage, Sponsor, Hunter client, Proof verify, CVSS studio, Reward ledger,
Remediation hub, Academy, Audit, OSRP, ScopeGuard builder, Dispute court, Replay,
Marketplace, Blueprint — plus en / हिन्दी / മലയാളം strings, an official CVSS 3.1
calculator, a scope check, an evidence gate and a duplicate-candidate helper.

## What it is not

It is **not wired to the Bugython API** and is not part of the built SPA. Its backend
contract is a generic records API:

```ts
api(action, args) -> POST "actions" { action, args }      // records.list / records.create / records.replace
```

The Bugython API is REST (`/challenges`, `/submissions`, `/triage`, …). Wiring this UI
would need a records adapter (or a rewrite of its calls) and a mapping to the Bugython
data shapes; the images are referenced as `container:///mnt/data/src/assets/…` and would
need to move to `apps/web/public/`.

The shipped SPA (`apps/web/src`, 40 modules, 8 suites, 4 pillars) remains the interface
in production.

## Variants received 2026-12-27

Three reference UIs arrived in one upload (all records-API prototypes, none wired):

| Folder | Source | Lines | What it is |
| --- | --- | ---: | --- |
| `../` (this folder) | `Bugbountython_8_.tar.gz` | 3,690 | 20 tabs — Arena, Challenges, Submit, Hackbot, Triage, Sponsor, Hunter client, CVSS studio, OSRP, ScopeGuard, Dispute court, Replay, Marketplace, Blueprint; en / hi / ml |
| `variants/ultmax/` | `Bugbountython+Ultimate+Max_3_.tar.gz` | 1,535 | agent-security dashboard over 15 collections (findings, receipts, enrollments, ledger, disputes, credentials, teams, policies, moduleRecords, benchmarkRuns, agentLog, settings, bundles, issuers, catalogImports) |
| `variants/agentsec/` | `Agentsec+Hacker+Green.tar.gz` | 1,320 | AgentSec scenario UI (spectre, mimic, rugpull, echo, sudo, shellghost, support, coding, finance, mcp) on a darker green theme, pure-JS SHA-256 |

`Bugbountython_8_.tar-2.gz` is byte-identical to the first archive (same App.tsx SHA-256
`7f136759…`) — not stored twice.

All three speak `POST actions` → `records.list / records.create / records.replace /
records.delete`, not the Bugython REST API, so they remain references: the shipped
interface is the 40-module SPA in `apps/web/src`.

## Variant received 2026-12-27 — `variants/agentsec-asi/`

`Agentsec+Hacker+Green_1_.tar.gz` (1,339 lines) is a **different** AgentSec reference from
`variants/agentsec/` (1,320 lines), not a newer copy of it — keep both:

- 5 modes: HUNT · BOUNTY · DEFEND · SECURE · PITCH
- 5 attack stages (untrusted input → planner model → memory/context → MCP tool calls → external action)
- **10 ASI cases** (OWASP agentic security): Agent Goal Hijack, Tool Misuse, Identity and Privilege
  Abuse, Agentic Supply Chain, Unexpected Code Execution, Memory and Context Poisoning, Insecure
  Inter-Agent Communication, Cascading Failures, Human-Agent Trust Exploitation, Rogue Agents
- 7 defence gates D1–D7 (taint labels, deterministic policy engine, least-privilege per-task identity,
  tool hash pinning, sandbox + egress allowlist, human approval, signed audit receipt per tool call)
- a bounty board persisted through the same `POST actions` records API (`bounties` collection,
  `records.list / create / replace / delete`, idempotency key on create)

Like the other references it speaks `records.*`, not the Bugython REST API, and is not wired.

The stored copy is the **rebranded** `Agentsec+Hacker+Green_2_.tar.gz` (BugBountython → Bugython in
six strings, 1,339 lines); the earlier `_1_` archive differs only in that branding.

## Variant received 2026-12-27 — `variants/bugython-unified/`

`Bugython+Unified.tar.gz` (1,110 lines + 3 hero images) — the design that lines up with the
shipped product:

- 6 views: COMMAND · ATTACK · DEFEND · SECURE · PROOF · MODULES (40)
- **the same 40 module names as `apps/web/src/modules.ts`** across the same 8 suites and
  4 pillars, plus the 6 role bundles (Researcher, Judge, Sponsor, Student, Security Team,
  Administrator)
- 6 hunting agents (SPECTRE, MIMIC, RUGPULL, ECHO, SUDO, SHELLGHOST) mapped to ASI cases,
  4 target kinds (helpdesk-1, devloop, ledger-9, toolmesh), ASI01–ASI10 cases with gates
- persisted through `POST actions` → records: `bugython_config`, `bugython_bounties`,
  `bugython_receipts` (create/replace/list), receipts SHA-256 hashed in the browser

Still a reference: the records contract is not the Bugython REST API, and the images point at
`container:///mnt/data/src/assets/…`.

## Variants received 2026-12-27 — `variants/agenticgit/` and `variants/blackboard/`

- `agenticgit/` (508 lines) — "AgenticGit": git for agents and models. Repos with a Merkle
  root, commits as sovereign evidence receipts (agent DID, model, prompt hash, tool calls,
  Merkle proof), PRs with checks and risk, issues, branches, API keys, a model registry,
  policies, endpoints, test suites and a rubric. Real XXH64 (pure JS, BigInt) for ids.
- `blackboard/` (372 lines) — "Blackboard full stack v5": boards → regions → contributions
  with provenance (agent, model, tokens, cost, valid-from/to, supersedes, quarantine on a
  prompt-injection pattern list), agent roster, tasks, an event log, a cost model per model
  and modes Notebook · Server · Swarm · Cluster. Records API collection `blackboard`.

Both were merged into the Unified SPA as two more views — see `docs/UNIFIED-LAYOUT.md`.

## Variant received 2026-12-27 — `variants/colab-notebook/`

`Bugython+Kaggle+Colab+Notebook.tar.gz` (1,043 lines) — a Colab-style notebook: cells in
Python / JavaScript / Bash, ATTACK / DEFEND / SECURE sandbox consoles, datasets, models, a
secrets panel and a hash-chained receipt ledger. Merged into the Notebook feature: languages
and receipts (see `docs/NOTEBOOK.md`); the sandbox consoles were not ported.

## Updates received 2026-12-27 (second upload)

- `variants/unified-platform/bugython-unified-platform_1.html` (256 KB, 113 functions) adds the
  **FORGE** and **BLACKBOARD** views to the 9-view prototype → 11 views, matching the SPA
  (COMMAND, ATTACK, DEFEND, SECURE, BOUNTY, PROOF, LAB, PLATFORM, FORGE, BLACKBOARD, MODULES).
  BLACKBOARD brings 8 planes, 4 deployment modes, regions, contributions, quarantine and cost.
- `variants/colab-notebook/App.tsx` is now the 1,704-line build: Kali tool readiness, armed
  gates, layers, module groups, MCP tools, targets and programs on top of the 1,043-line one.

## Updates received 2026-12-27 (third upload)

- `variants/unified-platform/bugython-unified-platform_2_1.html` (312 KB, 150 functions) → **13 views**:
  adds **KALI** (11-tool readiness catalogue) and **COMPETE** (competition boards). Its module
  list also grows to **60 modules in 12 suites** (adds Forge, Boards, Kali, Compete suites).
  The product's declared inventory stays 40 modules / 8 suites — the extra 20 are reference-only
  and were **not** added to `modules.ts`.
- `variants/colab-notebook/App.tsx` is now 1,781 lines: the 60-module registry, COMPETE, secrets
  names-only simulation, an accelerator selector.
- `Bugython+Kaggle+Colab+Notebook_1_.tar-2.gz` is byte-identical to `_1_` (same App.tsx SHA-256) — not stored twice.

## Combined build — `variants/unified-platform/bugython-unified-platform-combined.html`

The three 2026-12-27 uploads were two distinct builds plus one duplicate: `_1-2.html` is
identical to `_1.html` (11 views, 50 modules) and `_2_1-2.html` is identical to `_2.html`
(13 views, 60 modules). The 13-view build is a **strict superset** — every function and every
top-level constant of the 11-view build is in it — so the combined file is that build with a
merge header comment. Verified in Chromium: all 13 views render on click, 0 console errors,
0 external requests, no horizontal overflow at 375 px.

## User-supplied fourth revision

`variants/unified-platform/bugython-unified-platform-4.html.txt` is preserved byte-for-byte as design evidence. SHA-256: `af0b9b1f51eabaf8a83ede5d54521d3b83209a48839956d3df463a13c393ee04`. It declares 60 modules / 12 suites / 6 pillars; all 40 product modules reconcile by name, suite and pillar. The 20 additional reference modules are proposals, not executed or qualified functionality. See [module reconciliation](../MODULE-RECONCILIATION.md). Earlier snapshots remain intact.

## Boot dashboard style adaptation

The provided `Bugython+Boot (2).tar.gz` (SHA-256 `471ddbf1e6e207a98acf466543f7952b2953c84f7dc86f6dfc952e209822ce88`) and dashboard screenshot were used as visual references for the actual SPA. The template CSS SHA-256 is `97f7632d9b0c591e96f09c1e65c1706e8c854d82ab32b8be9babc565450372c8`. The phosphor palette, monospace typography, operator bar, workspace navigation, four KPI cards, three workspace panels and recent receipts table are adapted in `apps/web/src/{App.tsx,styles.css}`. The application uses its own authenticated database records, bounded tenant event API, real session loading, responsive controls and system light/dark preference. It does not replay the template's simulated hardware, execution, verification, agent or WAF logs. There is no 20-second artificial boot delay, external font fetch or newly enabled execution. All 40 declared routes, 13 unified views, authentication modes, settings and existing APIs remain intact. Browser and assistive-technology qualification are separate release gates.
