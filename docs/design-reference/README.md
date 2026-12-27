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
