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
