# RC32 archive reconciliation — 28 December 2026

## Decision

RC32 is an input candidate, not a replacement for this unified branch. Its canonical archive integrity verifies against the archive's embedded signing key, but does not establish independent signer identity, repository ancestry, runtime qualification, or release approval.

The RC32 provenance payload identifies commit `b3621053b981a6fa5f67c97fe3844955c53b9165`. A direct GitHub commit lookup returned HTTP 422 (no commit found). Do not treat that embedded commit string as a GitHub source identity until the corresponding commit/tree is pushed and independently compared.

The canonical archive's internal verifier reported:
- 584 checksum records;
- 582 signed source files;
- embedded-key-only signer identity;
- unsigned note `release/VERIFICATION.txt`;
- `release_approved: false`;
- `runtime_qualified: false`.

The archive itself passed ZIP integrity and the repository's `scripts/verify_release_archive.py --integrity-only` when run against the uploaded file. This is an integrity result, not a release qualification.

## Reproduced archive concerns

The archive contains tenant-local AgentGit runtime storage under `apps/api/git-data/`, including a bare repository with local refs and Git objects. This data is runtime state, not distributable source. The source branch's `.gitignore` already marks this path as runtime data; however, the extracted-tree fallback in `scripts/build_release.py` did not exclude it because `git-data` was absent from `EXCLUDED_DIRS`.

The archive's own signed manifest covers six files under that runtime path. Their presence demonstrates that the RC32 packaging pipeline included tenant-local repository state.

The archive is not the full unified PR #4 source tree. The existing unified branch contains additional tracked integration history and modules; therefore, replacing the branch tree with the RC32 archive would be a destructive downgrade.

## Changes applied to the existing PR #4 branch

On `feat/unified-blackboard-agentgit`:
1. Added `git-data` to the shared fail-closed excluded directory set used by archive path policy. This excludes runtime Git repositories from both release collection and verifier-accepted portable archive paths.
2. Added a regression test that creates a harmless local bare-repository-shaped runtime path in an extracted source tree and asserts that release collection excludes it.
3. Kept the branch's existing application modules, tenant data boundaries, security fixes, PR history, and existing integration code. No archive wholesale replacement was performed.

These are targeted packaging/security corrections only. They do not certify the whole application.

## Local tests performed on the extracted RC32 tree

- Canonical archive external SHA-256 matched its sidecar.
- ZIP structural test passed.
- `verify_release_archive.py --integrity-only`: 584 checksums and 582 signed files verified; embedded key only; release approval and runtime qualification false.
- Release-archive tests after the targeted correction: 17/17 passed.
- Provenance, runtime-bundle, and AgentGit suites: 23/23 passed.
- Full API suite was started but did not complete within the execution window; it stopped during email-verification tests. No full-suite pass is claimed.
- Frontend build was attempted but could not start because dependencies were not installed in the isolated environment (`vite/client` types unavailable). No frontend build pass is claimed.

## Remaining blockers

- Push or otherwise recover the exact Git tree/commit for `b3621053...` so the source identity can be verified. The commit is currently absent from GitHub.
- Compare all RC32 file hashes against the current unified PR #4 tree, and selectively port any additional reviewed changes not already represented there.
- Reconcile the separate Bugython PR #3 security/runtime lineage with PR #4 without deleting or overwriting either history.
- Restore and execute all runtime-pair tests, session regression tests, and verification tooling on the merged exact head.
- Install dependencies from the lockfile in a network-enabled CI environment and complete clean frontend build.
- Run fresh SQLite, PostgreSQL, Chromium, Firefox, WebKit, installed-image and offline-runtime CI on the exact resulting PR head.
- Complete offline dependency closure, runtime smoke, disaster recovery, SBOM and independent provenance review.
- Establish independently trusted signer custody and trusted timestamps. Embedded-key verification alone is insufficient.
- Keep HackaSandbox execution fail-closed until integrated approval, containment and evidence gates are independently passed.

## Release decision

**NO-GO.** This reconciliation does not authorize merge, deployment, tag, production release, or runtime execution. Do not publish a 100/100 score. Award points only against fresh, exact-head evidence.
