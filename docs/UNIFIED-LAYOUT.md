# Unified layout — COMMAND · ATTACK · DEFEND · SECURE · PROOF · MODULES

The SPA now opens with the six views from the `variants/bugython-unified` design reference,
on top of the same 40 modules:

| View | Route | What it shows |
| --- | --- | --- |
| COMMAND | `#/command` | live counts from `GET /stats`, the 6-agent roster, 4 target kinds, the ASI01–ASI10 case table and the 6 role bundles |
| ATTACK | `#/attack` | live challenges from `GET /challenges` (track, scope, pool, deadline, authorization, Join → `POST /join`) and the Arena + Academy module cards |
| DEFEND | `#/defend` | Bugython Remediate and Bugython Guard |
| SECURE | `#/secure` | Bugython Proof and Bugython Rewards |
| PROOF | `#/proof` | signed checkpoints from `GET /checkpoints` with a `POST /checkpoints/<id>/verify` button |
| MODULES | `#/modules` | all 40 modules with search, grouped by pillar and suite |

Every card links to the module's own route (`#/<route>`), so nothing here replaces a module
page. The sidebar keeps the full pillar/suite list and the older Dashboard, Execution and
Notebook links.

## Wiring

- counts — `GET /stats` (live database)
- challenges — `GET /challenges`, join — `POST /join` (live, server-enforced scope/deadline/authorization)
- checkpoints — `GET /checkpoints`, `POST /checkpoints/<id>/verify` (live, tenant-scoped)
- the agent roster, target kinds, ASI cases, gates and role bundles are the reference's
  **static catalogue** (a taxonomy, not live data) — they are labelled as such in the UI copy
  ("ASI cases and defence gates"), not as findings.

The accessibility audit (`tests/a11y_audit.py`) now walks the six views in every role
(210 → 240 audited pages, 0 violations).

## The merged prototype (2026-12-27)

`variants/unified-platform/bugython-unified-platform.html` (142 KB, localStorage, pure-JS
SHA-256) merges four builds — Bugython Unified, Agentsec Hacker Green, HuntStrong Notebook
and the Bugython 4.0 shell — into **nine** views: COMMAND, ATTACK, DEFEND, SECURE, BOUNTY,
PROOF, LAB, PLATFORM, MODULES. The SPA now carries all nine:

| View | Route | Data |
| --- | --- | --- |
| BOUNTY | `#/bounty` | `GET /submissions` — status counts and a findings table, links to TriageCenter, CVSS Studio, RewardLedger |
| LAB | `#/lab` | the Notebook page (`/notebooks`) — simulated kernel |
| PLATFORM | `#/platform` | `GET /health`, `GET /stats`, `GET /workloads` — version, counts, `execution_enabled` |

## Two more views from the 2026-12-27 uploads

| View | Route | Data | Reference |
| --- | --- | --- | --- |
| FORGE | `#/forge` | `GET /events` (the signed event chain = commits: seq, type, tenant, hash), `GET /checkpoints` (anchors), plus the 4-model registry catalogue | `variants/agenticgit` |
| BOARD | `#/board` | `GET /agents` — agent actions with state and time (propose → human decision → receipt) | `variants/blackboard` |

`GET /events` is sponsor/judge/admin only, so a hunter sees the API's own message instead of
the chain. The model registry is the reference's static catalogue and is labelled as such.

## From the 256 KB prototype (second upload)

The BOARD view now also shows the reference's **eight planes** and **four deployment modes**
as a labelled static catalogue; the live table stays `GET /agents`. FORGE is unchanged.

## From the 312 KB prototype (third upload)

Two more views — **KALI** (`#/kali`, the reference's 11-tool catalogue, labelled as a catalogue:
no Kali tool is installed or run) and **COMPETE** (`#/compete`, `GET /leaderboard` +
`GET /challenges` pools). The SPA now has 13 views, matching the reference's 13.
