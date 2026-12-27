# RC36 — PR stack reconciliation (source qualification, not release)

Integration base: PR #5 `fef5a2fb7336b8d1b26f1ccdd78f9f8d985539e47825f000459fdda958243136`.
Other reviewed branch tips:
- PR #1: `7818ab118bb40aa137e09d31d7919bafd7a22b28a1e3429e7b7ffaec34efc329`
- PR #3: `8191747e378863b7c774303f703e90db198683764713d7dea0af1027cef8d395` (already an ancestor of PR #5).
- PR #4: `8f6e45f09316982781ac7fd419220812deb30c4be0e9dd9ddc9ea870e6fecba7`
- PR #6: `cc497ae4b5eb307fc429816e03155a284a46f45c3d2a3201479ab693dd8ca9e7`

Compared each divergent branch against its common ancestor and the PR #5 source.
- PR #1: retain the stronger request-local timeout fixture and actual form-based accessibility login in fresh browser contexts. The earlier WebKit storage sleep is superseded. No stale ledger downgrade. Skip only SPA-dependent header tests when a build genuinely does not exist; the health response header test remains mandatory.
- PR #4: preserve the unmodified historical archive review. Narrow the manifest allowlist to the exact root manifest, preserve its MIME type and add direct regression coverage.
- PR #6: retain the newer replay-boot identity validation, 62-module dashboard, mobile navigation and browser interaction coverage. Retain pinned build inputs, existing backup protections and tenant-scoped notebook lookup. Preserve stable notebook cell IDs based on original cell identifiers and verify both supported export variants. Retain source-only manual export; do not restore executable provider shell scripts. Generated dist artifacts are rebuilt from the current source, not imported from a stale branch. Historical status text already remains in docs/STATUS.md; no previous CI result is promoted to current qualification.
- Preserve all historical receipts; no database migration is introduced. No integrated offensive execution, remote targeting, new production authentication bypass or automatic provider invocation.

New exact-head hosted tests and runtime artifacts must be independently checked. Source merging does not establish production readiness or release authorization. Existing RC35 runtime candidates are evidence for their original source commits, not this new tree. No tag, release, or production deployment is implied by this reconciliation.
