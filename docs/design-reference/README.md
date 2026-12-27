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
