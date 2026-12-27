> Historical PR4 design/review record. Not evidence of current RC34 support or release qualification. See RC34-RECONCILIATION.md for current boundaries.

# Standalone HTML design review and safe React adoption

**Reviewed:** 28 December 2026
**Product:** Bugython Ultimate 4.0 MAX PRO
**Target:** existing unified SPA on draft PR #4
**Decision:** adopt the visual language and information architecture; do not embed or execute the standalone document as the application.

## 1. Input identity and comparison

Two newly uploaded files were inspected:

- `bugython-standalone.html`
- `bugython-standalone(1).html`

Both are exactly 325,831 bytes and byte-for-byte identical.

SHA-256 for each:

```text
e58271fb883c32a5364d38383b154a8a4d7540b6bea732168caa263491a98eb6
```

The second upload is a duplicate, not a competing design revision. The file is also the same 13-view unified-platform design family already retained in `docs/design-reference/variants/unified-platform/`; this review does not create a second copy of the HTML source.

Static inventory of the uploaded document:
- 174 named JavaScript functions.
- One inline script; no external script source.
- Thirteen rendered workspace branches: COMMAND, ATTACK, DEFEND, SECURE, BOUNTY, PROOF, LAB, KALI, COMPETE, PLATFORM, FORGE, BLACKBOARD and MODULES.
- Browser-local `localStorage` persistence.
- Dynamic DOM construction, including `innerHTML`.
- One `new Function` use for JavaScript notebook execution.
- No `fetch()` or XMLHttpRequest calls to the Bugython REST API.

## 2. Functional/security classification

The standalone file is a self-contained prototype, not a deployable replacement for the authenticated React application.

| Prototype behavior | Classification | Adoption decision |
|---|---|---|
| Hacker-green / phosphor-green theme, monospace typography, terminal panels, compact status chips | Visual design | Adopted where compatible with the SPA |
| 13 workspace views and left-side navigation | Information architecture | Mapped to the existing React route model |
| Browser-local records via `localStorage` | Prototype persistence | Do not port; server API remains authoritative and tenant-scoped |
| JavaScript notebook using `new Function` | Arbitrary in-browser code execution | Do not port into the authenticated production shell |
| Python and Bash notebook examples | Simulated kernels | Keep accurately labelled; do not claim real kernel execution |
| Hunt/attack timeline and simulated target behavior | Demonstration only | Keep within explicitly authorized, harmless educational fixtures; no external target automation |
| Browser-generated receipt hashes | Local integrity demonstration | Do not substitute for server-signed receipts, OSRP evidence or independent checkpoints |
| DOM content inserted through `innerHTML` | Injection-sensitive rendering | Do not port without safe DOM/text rendering and strict sanitization |
| Invented dashboard counters / boot timeline | Presentation-only | Do not port as operational telemetry |

The document itself states that its state runs locally in the browser and that parts of the hunt engine and Python/Bash kernels are simulated. These are not equivalent to authenticated, multi-tenant application services.

## 3. Existing React application mapping

The current PR #4 SPA already carries the appropriate production boundary and a large part of the reference's visual treatment:

- `apps/web/src/App.tsx`: authenticated React shell, server-backed login/MFA/OIDC/session lifecycle, route selection, module navigation and dashboard.
- `apps/web/src/Unified.tsx`: COMMAND, ATTACK, DEFEND, SECURE, BOUNTY, PROOF, LAB, PLATFORM, FORGE, BLACKBOARD, KALI, COMPETE and MODULES.
- `apps/web/src/Blackboard.tsx`: tenant-scoped boards, regions, ACLs, contributions, human review, tasks, leases, snapshots and event-chain verification.
- `apps/web/src/AgentGit.tsx`: authenticated local Git service UI.
- `apps/web/src/Boot.tsx`: real API readiness checks; each line is reported OK only when its API call succeeds and WARN on failure. The fixed 20-second simulated timeline from the standalone file is not used.
- `apps/web/src/styles.css`: existing black/terminal-green design tokens, monospace typography, dark panels, neon-green controls, navigation state, responsive layout, boot and dashboard styling.

The existing application is the selected implementation. The uploaded standalone HTML is retained as a design reference, not injected as a runtime script or iframe.

## 4. Safe adoption rules

1. Keep all authenticated data operations on the Bugython REST API.
2. Preserve server-side tenant scoping, role checks, session lifecycle and MFA.
3. Do not import the standalone `localStorage` records adapter.
4. Do not import `new Function`, `eval`, shell execution or arbitrary code execution.
5. Keep Python/Bash kernels clearly marked simulated until an independently qualified, isolated runtime is available.
6. Render untrusted content as text; never concatenate it into executable HTML.
7. Keep dashboard counts sourced from authenticated API responses.
8. Keep boot/readiness status sourced from real checks, not timers or hard-coded success.
9. Keep HackaSandbox execution fail-closed until signed approval-to-execution binding, containment, quotas and independent evidence are qualified.
10. Preserve the existing React route structure, SDK, OpenAPI, module registry and regression tests.

## 5. Verification and limitations

- Both uploads independently materialized and compared locally: exact byte equality.
- SHA-256 independently computed for each: identical digest above.
- Static source inventory completed.
- Current GitHub React shell, route model, CSS, Boot component and reference README inspected.
- Existing CSS already includes the visual system adopted from the same unified-platform design family. No duplicate raw HTML import was necessary or safe.
- No browser screenshot or cross-browser run was performed during this static review. Fresh exact-head GitHub CI remains the qualification mechanism.
- No production code execution was performed from the standalone HTML.

## 6. Release boundary

The standalone HTML review does not change release status. Draft PR #4 remains open and unmerged. PR #3 and HackaSandbox PR #17 histories remain preserved. No deployment, release tag, production execution enablement or 100/100 claim is authorized.

**Conclusion:** the design is accepted as a visual and navigation reference. The authenticated React + REST implementation remains the production candidate. Prototype-only persistence, execution and simulated telemetry are deliberately not promoted.
