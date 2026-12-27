# RC33 full-stack archive review — 28 December 2026

## Uploaded artifact

File: `Bugython-Ultimate-4.0-MAX-PRO-RC33-FULLSTACK.zip`  
Size: 9,328,587 bytes  
External SHA-256: `67c392cf9bdbc265e0c7201ecbf14d98552c0e208e2d45a22e3e242afb2faef9`  
Sidecar: exact match  
ZIP entries: 579; explicit directory entries: 0; one root; duplicate names: 0; CRC test: pass.

The archive contains 576 signed source files plus `SHA256SUMS`, `release/provenance.signed.json`, and `release/VERIFICATION.txt`. All 576 signed file hashes/sizes and all 578 checksum entries matched the extracted archive. No `apps/api/git-data/`, `.git/`, `node_modules/` or secret `.env` files were found; `.env.example` is present.

## Cryptographic verification

The archive's own `scripts/verify_release_archive.py --integrity-only` returned:

- commit string: `4598622ee82f15739082b7d51ccbc8f5efe985e2`;
- signed files: 576;
- checksums: 578;
- signer: embedded key only;
- unsigned note: `release/VERIFICATION.txt`;
- runtime_qualified: false;
- release_approved: false.

The Ed25519 signature validates against the public key embedded in the envelope. No independent custodian key was supplied, so signer identity is not established.

The embedded commit string is 40 hex characters. A direct GitHub commit lookup returned HTTP 422 (no commit found). This repository's current PR commits use SHA-256 Git object IDs (64 hex); therefore the archive does not establish an exact pushed GitHub source identity. Do not claim that the archive was built from current PR #4.

## Stale release metadata — RC33 blocker

Although the uploaded filename says RC33:
- `VERSION.txt` says `4.0.0-maxpro-rc32-final`;
- `release/VERIFICATION.txt` is headed `RC32-FINAL verification record`;
- that note repeats historical claims of 285 API tests and a Chromium E2E run from the RC32 tree, not fresh RC33 evidence.

The package must be rebuilt with a coherent RC33 version, verification report, exact 64-character source commit and newly generated provenance after source qualification. Do not edit the signed metadata in place: doing so invalidates the signature and manifest.

## Focused tests executed on the extracted uploaded tree

| Suite | Result |
|---|---:|
| Release archive verifier | 16/16 passed |
| Runtime bundle | 5/5 passed |
| Provenance | 8/8 passed |
| Blackboard | 10/10 passed |
| AgentGit | Timed out after two tests; suite incomplete |
| Full API suite | Not completed |
| Frontend rebuild | Not completed; npm dependencies absent locally |

The Python environment is 3.13.5, while the pinned release workflow uses Python 3.12.16. The package includes `apps/web/dist` and `package-lock.json`, but no `node_modules`. Local frontend rebuild and browser qualification were not established.

## Live local API smoke and discovered PWA defect

The extracted application server was started against a fresh disposable SQLite database and temporary Git root using a test-only key passphrase. Observed:
- `GET /health`: 200 (version reports 2.0.0-rc4);
- `GET /`: 200, SPA HTML;
- `GET /favicon.svg`: 200;
- unauthenticated `GET /me`, `/stats`, `/workloads`: 401 as expected;
- `GET /manifest.webmanifest`: 401 (bug: manifest was not in the public static asset allowlist).

This PWA manifest defect was fixed on the existing Bugython PR #4 branch:
- `apps/api/server.py`: allow the exact public `manifest.webmanifest` path and serve it as `application/manifest+json`;
- `apps/api/test_headers.py`: add a regression verifying public access, correct MIME type, valid manifest JSON, product name and standalone display.
- The focused new manifest regression passed 1/1 against the locally patched extracted tree.

This is a targeted API/static asset test, not a full browser test. A local Playwright launch was blocked by the environment (`ERR_BLOCKED_BY_ADMINISTRATOR`); no browser pass is claimed.

## Current GitHub state

Bugython PR #4 remains OPEN / DRAFT / UNMERGED. The manifest fix commits are on `feat/unified-blackboard-agentgit`. Latest exact head at review: `9e198b977130ab20800da49ed05c2cab41564d2c3a2941b86c89b6eb43ccfd6f`.

Latest exact-head CI:
- [CI #52182348803](https://github.com/CodesbyFebin/Bugython/actions/runs/52182348803) — queued.
- [Offline runtime #52182348800](https://github.com/CodesbyFebin/Bugython/actions/runs/52182348800) — pending.
- [Installed image #52182348741](https://github.com/CodesbyFebin/Bugython/actions/runs/52182348741) — pending.

PR #3 and PR #4 remain divergent. Compare at the latest head: PR #4 is 249 commits ahead and 27 behind PR #3 from merge base `1ef1791e6e2770d108bf156aa072df2941082e558348650d3407c81c7c0602ac`. This is not safe for blind merge/fast-forward. Preserve both histories and reconcile source-level changes.

HackaSandbox PR #17 remains OPEN / DRAFT / UNMERGED at `6d574139d457c846df17f1ae7904c6a3ee9a1e9a`. No HackaSandbox runtime ZIP was included with this upload. Its exact-head runtime, infrastructure and portal workflows remain queued; no package can be certified from this Bugython archive.

## Acceptance

**NO-GO for RC33 final/runtime replacement.** The archive's ZIP, checksums and embedded signature validate, and it excludes the prior AgentGit runtime-data packaging defect. However, the source commit is not on GitHub, release metadata is stale RC32, independent signer custody is absent, full API/AgentGit/frontend/browser qualification is incomplete, and exact-head CI is pending.

No merge, tag, deployment, production release or execution enablement. Preserve RC31 as fallback. Generate both final runtime packages only from verified exact pushed commits after all mandatory tests pass.


## Follow-up verification run — 28 December 2026

The extracted RC33 package was re-tested in a longer local execution window. Completed focused suites:

| Suite | Result |
|---|---:|
| Release archive verifier | 16/16 passed |
| Runtime bundle | 5/5 passed |
| Provenance | 8/8 passed |
| Blackboard | 10/10 passed |
| AgentGit | 10/10 passed |
| Security headers + public manifest regression | 4/4 passed after applying the PR #4 source fix to the extracted copy |
| MFA/session lifecycle | 7/7 passed |
| Password reset/session revocation | 3/3 passed |
| Signed execution authorization | 11/11 passed |
| Execution admission/lease fencing | 15/15 passed when run as an isolated suite with `PYTHONPATH=apps/api` |
| HackaSandbox source integrity | 5/5 passed |
| RC23 fail-closed boundary | 3/3 passed |
| **Completed focused checks** | **97 passed** |

A complete `unittest discover -p test_*.py` run was attempted with a 240-second bound. It did not complete; the captured log stopped at `test_checkpoints.Checkpoints.test_tenant_isolation`. No full API pass is claimed. The execution-admission suite also stalled once when run as part of a longer multi-suite shell sequence, but passed 15/15 when rerun independently. The extracted archive itself still has the original manifest access defect; the four manifest/header tests passed only after applying the exact PR #4 patch locally.

Frontend dependency installation was attempted with `npm ci --ignore-scripts --offline` and failed because the required `yallist@3.1.1` tarball is not present in the local npm cache. Therefore no fresh TypeScript/Vite build or Playwright browser test is claimed. The browser workflow remains the authoritative pending gate.

The PWA fix is committed in PR #4: `a65215a` (public manifest route/MIME) and `9e198b9` (regression test). Latest exact PR #4 head after the archive review is `fc9a93a713ac1e0fcf04a995540c4cf86fc366e0942a6ebf9950bb5ad9410fc4`.

Exact-head GitHub Actions on that head remain queued: CI `52182467044`, offline runtime `52182466844`, installed image `52182466847`. No pass is established.
