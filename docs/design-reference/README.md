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

## Variant received 2026-12-27 — `variants/unified-platform-react/`

`Agentsec+Hacker+Green_4_.tar.gz` — the combined 13-view build split into React components:

| File | Lines | What |
| --- | ---: | --- |
| `App.tsx` | 7 | entry — renders the uploaded app |
| `assets/App.tsx` | 1,381 | the main app: views, hero art (CSS gradients, not the missing images), saved-data wiring |
| `unified.tsx` | 1,233 | the subsystems — `LabView`, `KaliView`, `CompeteView`, `PlatformView`, `ForgeView`, `BlackboardView`, `sha256Hex`, `uid`, `Ctx` |
| `index.css` | 57 | Tailwind layers + the same hacker-green tokens |

The archive also carried `assets/bugython-unified-platform-combined_3.html` (320,035 bytes) — byte-identical to
`variants/unified-platform/bugython-unified-platform-combined.html` apart from its header comment, and not
referenced by the code — so it is not stored twice. Same rules as the other references: a records-API
prototype, not the shipped SPA (which calls the Bugython REST API).

## Variants received 2026-12-27 — the Boot family and notebook build 3

| Folder | Source | Lines | What |
| --- | --- | ---: | --- |
| `variants/boot/` | `Bugython+Boot.tar.gz` | 640 | a 20-second boot overlay: 40 named subsystems (`kernel`, `receipt-chain`, `blackboard`, `mcp-bridge`, …) load on a fixed 6–14 s timeline, then "Boot runs once per session" |
| `variants/boot-hunt/` | `Bugython+Boot_1_.tar.gz` | 501 | a hunt console with views COMMAND · HUNT · DEFEND · SECURE · AGENTS · TARGETS · FINDINGS · EVIDENCE · REPORTS over seed targets, findings, agents and receipts |
| `variants/boot-standalone/` | `Bugython+Boot+Standalone.tar.gz` | 312 | the boot screen alone: cursor → wordmark → log → ready, with a fixed list of subsystem lines |
| `variants/colab-notebook/` | `Bugython+Kaggle+Colab+Notebook_3_.tar.gz` | 1,944 | the notebook plus the boot timeline (`BOOT_CHECKS`, `BOOT_TL`, `enterBoot`, `replayBoot`) |

**A caveat on the Boot family:** they animate a fixed loading list — "loading 60 catalog entries",
"mounting 40 module routes", "agent HUNT online" — with timers, not with real readiness. The
shipped SPA reports real state from the API, so the boot timeline was **not** adopted: a splash
that claims modules are online before the API answers is exactly the misleading demo behaviour
the current priority removes.

## Update 2026-12-27 — `variants/unified-platform/bugython-unified-platform_3.html`

285 KB, 156 functions, same 13 views and 60-module registry. The change is in **BLACKBOARD**:
it now has membership roles (`owner`, `maintainer`, `writer`, `reviewer`, `observer`) with
`bbAddMember`, contribution decisions (`bbDecide(contribId, decision, reviewer, note)`),
`bbCreateTask`, `bbEvent`, `bbEmptyStore`, `bbFlash`. The earlier static catalogues
(`BB_PLANES`, `BB_MODES`, `BB_ROADMAP`, `BB_TOOLS`, `BB_MEM_TIERS`, `BB_MODEL_RATES`) and the
`bbClaim` / `bbCliRun` / `bbCost` / `bbErase` helpers were dropped, as were the Forge seed
constants (`GIT_AGENTS`, `GIT_BRANCHES`, `GIT_COMMIT_SEEDS`). Still a records-API prototype.

## Update 2026-12-27 — `variants/unified-platform/bugython-unified-platform_4.html`

297 KB, 166 functions, same 13 views and 60-module registry. Adds the **boot overlay** from the
Boot family: `BOOT_MS = 20000`, a 40-entry `BOOT_MODULES` list (`kernel`, `receipt-chain`,
`blackboard`, `mcp-bridge`, …), a BIOS-style `BOOT_LOG` with fixed timestamps (`0.05 s …`),
`bootRun`, `bootRowHTML`, `bootPhaseFor`, `finish`, `tick`, `onKey`. It runs once per session
(`sessionStorage` flag) and has a **skip** button. Still simulated: the rows are a timer, not a
readiness probe. Same caveat as the Boot family — not adopted in the SPA, which shows real API state.

## Adopted: the Boot template's boot screen and dashboard layout

`Bugython+Boot_2_.tar.gz` (identical to `variants/boot/`) is the template the SPA now follows in two places,
with every figure and line taken from the API:

- **Boot overlay** (`apps/web/src/Boot.tsx`) — the template's boot screen, once per browser session and
  skippable. Each line is a real call: `GET /health`, `/me`, `/stats`, `/checkpoints`, `/workloads`,
  `/notebooks`; a line is `[OK]` only when the call succeeded and `[WARN]` with the error when it did not.
  The template's fixed 20-second timeline and its invented numbers ("1,248 seals OK", "40 modules loaded")
  were not carried over.
- **Dashboard** (`Dashboard` in `apps/web/src/App.tsx`) — the template's stat cards, three lane cards and a
  recent-receipts table, fed by `GET /stats`, `GET /checkpoints` and `GET /events`. The template's
  "1,937 threats blocked", "1,248 receipts sealed" and "3/3 agents online" are hard-coded in its source and
  are not used; the receipts table shows the real chain (sponsor/judge/admin) or says who can read it.

## Update 2026-12-28 — `variants/unified-platform/bugython-unified-platform_6.html`

318 KB, 174 functions, same 13 views. The boot overlay gained a navigation toggle
(`bootMakeNavToggle`, `bootSyncNavToggles`), a phase/progress pair (`bootPhaseAt`,
`bootProgressAt`) and animated counters with detail lines (`addRow`, `counterDetail`,
`fmtNum`); the earlier per-module row helpers (`bootModuleStart`, `bootModuleDone`,
`bootRowHTML`, `bootRowNode`, `bootPhaseFor`) were replaced. Still a simulated timeline —
the SPA keeps the real-check boot overlay (`apps/web/src/Boot.tsx`).


## Duplicate standalone design uploads reviewed 2026-12-28

Two separately uploaded files, `bugython-standalone.html` and `bugython-standalone(1).html`, are byte-identical (325,831 bytes each; SHA-256 `e58271fb883c32a5364d38383b154a8a4d7540b6bea732168caa263491a98eb6`). They are not competing revisions and are not stored twice.

The file contains the same 13-view unified-platform design family (174 named functions). It is a standalone browser prototype, not a REST-connected app: records are persisted in `localStorage`, there is no `fetch()` or XMLHttpRequest API adapter, JavaScript notebook execution uses `new Function`, Python/Bash kernels are simulated, and some hunt/boot behavior is demonstration-only.

**Adoption decision:** retain it as a visual and information-architecture reference. The existing React SPA already uses the terminal-green visual language in `apps/web/src/styles.css` and implements the 13 workspace routes in `apps/web/src/Unified.tsx`. The authenticated REST application remains authoritative. Do not embed the HTML, import its localStorage data layer, or port dynamic code execution, simulated boot telemetry, or unsafe HTML insertion into the production shell.

Detailed inventory and security rationale: `docs/STANDALONE-HTML-DESIGN-REVIEW.md`.
