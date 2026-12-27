> Historical PR4 design/review record. Not evidence of current RC34 support or release qualification. See RC34-RECONCILIATION.md for current boundaries.

# RC32 archive reconciliation and RC33 qualification — 28 December 2026

## RC32 artifact identity

The uploaded canonical archive is `Bugython-Ultimate-4.0-MAX-PRO-RC32-FINAL.zip`.

- External SHA-256 sidecar and independently calculated archive digest: `c10e7efc35b76928ffe2e60b5e4fb7c9ea048185fa479ef7053c1c456586d727`.
- ZIP structural integrity: pass; 585 archive entries; no CRC errors.
- `scripts/verify_release_archive.py --integrity-only`: 584 checksum records and 582 signed source files verified.
- Embedded Ed25519 signature: cryptographically valid.
- Signer: embedded public key only; no independent signer identity established.
- Unsigned note: `release/VERIFICATION.txt`.
- Provenance payload commit: `b3621053b981a6fa5f67c97fe3844955c53b9165`.
- Provenance metadata explicitly reports `release_approved: false` and `runtime_qualified: false`.

Direct GitHub commit lookup for `b3621053...` returned HTTP 422 (no commit found). The archive commit identity therefore cannot currently be tied to a pushed GitHub commit. Do not claim repository provenance from the embedded string.

## Independently executed RC32 tests

Tests were run against the freshly extracted uploaded RC32 tree, not against the current PR #4 checkout.

| Suite | Result |
|---|---:|
| Release archive verifier | 16 passed |
| Runtime bundle | 5 passed |
| Provenance | 8 passed |
| AgentGit | 10 passed |
| MFA/session lifecycle | 7 passed |
| Password reset/session revocation | 3 passed |
| Signed execution authorization | 11 passed |
| Blackboard tenant/ACL/lease/evidence | 10 passed |
| HackaSandbox source integrity | 5 passed |
| RC23 fail-closed boundary | 3 passed |
| Execution admission / single-use lease fencing | 15 passed |
| **Completed focused tests** | **93 passed** |

The execution-admission suite initially appeared to stall when invoked as part of a long multi-suite shell sequence. It was rerun independently with a bounded timeout and completed **15/15 passed**, including single-use admission, concurrent consumption, idempotency, lease-token enforcement, expiry, reclaim, fencing, cancellation and tenant isolation. Full API unittest discovery still exceeded the available execution window; no full-suite pass is claimed. No full-suite pass is claimed. A frontend build was not completed locally because this isolated environment did not have the lockfile dependencies installed. Python available locally was 3.13.5, whereas the release workflow pins CPython 3.12.16; this is not a substitute for the pinned CI environment.

## Reproduced packaging defect

The archive contains tenant-local AgentGit runtime storage under `apps/api/git-data/`, including a bare repository with refs and Git objects. This is runtime data, not distributable source. The extracted-tree fallback in `scripts/build_release.py` did not exclude it because `git-data` was absent from `EXCLUDED_DIRS`.

The archive's own signed manifest includes six files beneath this path. The archive must not be promoted as a runtime package while this data is embedded.

## Changes applied to existing Bugython PR #4

Branch: `feat/unified-blackboard-agentgit`.

1. Added `git-data` to the shared fail-closed excluded directory set in `scripts/archive_paths.py`. It is now excluded from source collection and rejected by the release archive path verifier.
2. Added a regression test that creates a harmless bare-repository-shaped `apps/api/git-data` tree and confirms the extracted-tree release collector excludes it.
3. Added this reconciliation and qualification record.
4. Updated PR #4 description with the actual evidence and unresolved gates.

Latest exact PR #4 head: `cc97db9eab82aac5af0cf54a5ea2c7d1999ceb1bd383ea21c0416a806ae9a36e`. PR remains OPEN, DRAFT, UNMERGED. GitHub reports mergeable=true, which is not a qualification decision.

## Cross-branch reconciliation

Bugython PR #3 head: `8191747e378863b7c774303f703e90db198683764713d7dea0af1027cef8d395`.
Bugython PR #4 head: `cc97db9eab82aac5af0cf54a5ea2c7d1999ceb1bd383ea21c0416a806ae9a36e`.

GitHub compare reports the branches have diverged: PR #4 is 240 commits ahead and 27 commits behind PR #3 from their merge base. They are not safe to replace or fast-forward blindly. PR #3 contains the separate RC23–RC30 signed workload authorization and runtime lineage; PR #4 contains the 62-module / Blackboard / AgentGit integration. A deliberate source-level merge with full conflict and feature-preservation review is required.

HackaSandbox PR #17 remains at `6d574139d457c846df17f1ae7904c6a3ee9a1e9a`, OPEN, DRAFT and UNMERGED. Its execution contract remains fail-closed; the generic control plane refuses Bugython jobs without a verified approval-to-execution implementation.

## Exact-head hosted CI state observed

- Bugython PR #4 source/browser CI: [52169046678](https://github.com/CodesbyFebin/Bugython/actions/runs/52169046678) — pending; seven jobs queued.
- Bugython PR #4 offline runtime: [52169046628](https://github.com/CodesbyFebin/Bugython/actions/runs/52169046628) — queued.
- Bugython PR #4 installed image: [52169046637](https://github.com/CodesbyFebin/Bugython/actions/runs/52169046637) — queued.
- Bugython PR #3 CI: [52164341198](https://github.com/CodesbyFebin/Bugython/actions/runs/52164341198), installed image [52164341214](https://github.com/CodesbyFebin/Bugython/actions/runs/52164341214), runtime [52164341223](https://github.com/CodesbyFebin/Bugython/actions/runs/52164341223) — all queued.
- HackaSandbox PR #17 portal [52160417097](https://github.com/CodesbyFebin/HackAsandboX/actions/runs/52160417097), infrastructure [52160417066](https://github.com/CodesbyFebin/HackAsandboX/actions/runs/52160417066), runtime [52160416491](https://github.com/CodesbyFebin/HackAsandboX/actions/runs/52160416491) — all queued.

No fresh exact-head hosted CI pass is established by these runs.

## RC33 remaining integrated qualification gates

1. Recover/push the exact source tree represented by archive commit `b3621053...`, or explicitly supersede it with a new reviewed commit; do not rewrite provenance to pretend the old SHA exists.
2. Complete file-by-file RC32 versus PR #4 comparison and selectively port legitimate improvements.
3. Reconcile PR #3 authorization/runtime lineage with PR #4's 62-module integration without dropping either feature set or security boundary.
4. Run the entire API suite on the pinned Python version; focused execution-admission and lease-fencing tests now pass 15/15.
5. Install lockfile-pinned web dependencies and complete clean TypeScript/Vite build and all route interaction tests.
6. Complete PostgreSQL concurrency, backup/restore and combined database/keyring/Git-volume disaster recovery.
7. Complete Chromium, Firefox and WebKit E2E plus manual WCAG 2.2 AA/assistive technology review.
8. Complete HackaSandbox rootless isolation, signed approval-to-execution binding, exact resource limits, lease recovery and independently verified artifact-byte evidence.
9. Build both runtime packages twice from clean exact-source worktrees, compare byte-for-byte, freshly extract, install offline, migrate and start with no network dependency.
10. Complete installed-image SBOM, vulnerability and license checks, independent signer custody, trusted timestamp and independently verifiable build provenance.

## Release decision

**NO-GO.** RC32 archive integrity is verified, but the embedded source commit is not on GitHub, local full API and frontend qualification are incomplete, exact-head CI is pending, and independent signer custody/runtime qualification are not established.

No merge, deployment, tag, production release, unrestricted execution, or 100/100 claim is authorized by this work. Preserve RC31 as a fallback candidate until a successor passes every mandatory gate.
