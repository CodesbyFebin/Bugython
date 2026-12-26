# Source reconciliation

Computed on 2026-12-26 from the five uploaded archives.

## Input archive SHA-256

| Archive | SHA-256 | Commit | Notes |
| --- | --- | --- | --- |
| `bugbountython-workflow.zip` | `160037a1ae497316669c97a644da85829a8cb9e01231c4b0b97da85d087f2b69` | `49eaeb2` | **selected backend** — RC4.5 + workflow (fix/retest/credential) + e2e |
| `bugbountython-rc4.5-partial.zip` | `6df9c11098a31215d7d4c41d560121de6c3e0e555fa2c202dcb0c60a9ff7e51e` | `8ccb47e` | matches the SHA-256 stated in the brief exactly |
| `Bugython-Ultimate-Master-v2.zip` | `56811c3847268471d9e3e178f713c92cd15f29a4dddf00ccfefaa61737b4fa34` | no `.git` | older consolidated backend (RC1, 15 tests) + verifier v1.2 + protocol-core |
| `Bugython-Ultimate-Master.zip` | `d60b92acac6a0383395d16ce59157537f7c7727ad4f862ab868aeecd770444e9` | no `.git` | superseded by v2 |
| `Bugython-RC1-Standalone_2.zip` | `766b08a996c162d5d9d2e2f6d1cb786c3b58bd33004da75e87048cb0c3c647b1` | no `.git` | superseded by v2 |

## What was selected, and why

| Component | Chosen source | Evidence |
| --- | --- | --- |
| Backend API | `bugbountython-workflow/backend` (commit `49eaeb2`) | 43 tests pass; supersedes RC4.5 (`8ccb47e`) which supersedes RC4.4.1 |
| OSRP protocol package | `Bugython-Ultimate-Master-v2/protocol-core/osrp` | 15 tests pass |
| Independent verifier | `Bugython-Ultimate-Master-v2/osrp-verifier-v1.2` | 15 tests pass |
| Hunter CLI | `bugbountython-workflow/hunter` | preserved unchanged (demo client, not API-wired) |
| Legacy React source | `bugbountython-workflow/legacy` | preserved byte-for-byte under `legacy/` |

### Why the workflow backend, not the master-v2 backend

The master-v2 backend is the older RC1 consolidated core: 15 tests, and it lacks
the RC4.4/RC4.5 security work. The workflow backend has 43 tests and includes the
later fixes:

- `BUGYTHON_KEY_PASS` required — the Ed25519 signing key is encrypted at rest
- RFC 8785 canonicalization (the older one used `json.dumps(sort_keys=True)`)
- per-tenant hash-chained event log with `seq` / `prev_event`
- key rotation and revocation (`rotate-key`, `revoke-key`)
- operator-only challenge approval (`server.py approve ID`)
- sponsor-authorization receipt binding the challenge scope and deadline
- fail-closed authorization checks

Overwriting it with the older backend would have silently dropped those fixes, so
it was kept and only extended (read endpoints), never replaced.

## What this build adds on top of the selected sources

| Change | Where |
| --- | --- |
| Read API for the SPA: `/stats`, `/ledger`, `/audit`, `/events`, challenge `authorized`/`joined` flags | `apps/api/server.py` |
| Static serving of the built SPA from `apps/web/dist` | `apps/api/server.py` |
| 6 new API tests for those endpoints | `apps/api/test_read_api.py` |
| New React + TypeScript + Vite frontend wired to the real API | `apps/web/` |
| End-to-end integration smoke test (27 checks) | `tests/integration_smoke.py` |
| Chromium browser test of the SPA | `tests/e2e_spa.py` |

## Test baseline, measured

| Suite | Command | Result |
| --- | --- | --- |
| Backend (as received, workflow) | `python3 -m unittest discover -s apps/api` | 43 / 43 |
| Backend (after this build's additions) | same | 49 / 49 |
| protocol-core `osrp` | `python3 -m unittest discover -s packages/osrp/osrp` | 15 / 15 |
| OSRP Verifier v1.2 | `python3 -m unittest discover -s apps/verifier/osrp` | 15 / 15 |
| Integration smoke | `python3 tests/integration_smoke.py` | 27 / 27 |
| Chromium browser e2e | `python3 tests/e2e_spa.py` | passed, 0 page errors |

Run them all with `scripts/verify_all.sh`.

## Conflicts that were not resolved by this build

The five archives disagree on frontend implementations (`ultimate-max-original`,
`variants/ultimate-max-2`, `react-workspace`, `frontend/index.html`). Those are
preserved under `legacy/` and in the source-variants of the original master
archives; the working frontend in `apps/web` is new and wired to the real API.
No old frontend was wired in, and no old backend was dropped.

## Later upload — `bugbountython-backup.zip` (2026-12-26)

| Property | Value |
| --- | --- |
| SHA-256 | `06426831bfb103e67dd1cc020678ca873b170c50fd1a3ae2562c70fb96e44dd4` |
| Size | 3.89 MB, 283 entries |
| Git | `fcba78a` on top of `49eaeb2` (same lineage as this repo's core) |
| Tests in the archive | 47 / 47 |
| New in it | `backend/backup.py`, `backend/test_backup.py` (encrypted backup + verified restore) |

This archive is **not** a superset of this repo: it lacks the 40 module packs, the
React SPA, PostgreSQL, OpenAPI, CI and the earlier backup work. It was reconciled
by taking its one new commit into `apps/api/backup.py` (merged with the existing
PostgreSQL backup) and porting its four recovery tests into `apps/api/test_backup.py`.
Nothing from it replaced newer work.

## Later upload — `files.zip` → `Bugython-Ultimate-3.0.1-MAX-PRO.zip`

| Property | Value |
| --- | --- |
| files.zip SHA-256 | `e2b9783b5e12f79ffa096e03ed71542ed85bfdc8eb9c1b2b9e281b9ee109ce54` |
| inner ZIP SHA-256 (as uploaded) | `a3f68e5e53aaebff74a21ad3176620958706ea4721754a0862e310ad835b6cb4` |
| inner `.sha256` file says | `a8b171b1…` (the pre-repack archive — the repack renamed `.git` → `_.git`, so the bytes differ) |
| Contents | this repo's 3.0.0 tree with a **different backup module** (`backup.py` v2 dir format + `test_backup_enc.py`) |

It is a variant, not a superset: it has the same 40 modules, SPA, PostgreSQL,
OpenAPI and CI, but its `backup.py` differs from the merged one and its
`server.py` is the pre-merge version (no encrypted sqlite CLI).

**Merged from it** into `apps/api/backup.py`: encrypted pg_dump (`db.dump.enc`),
HMAC-authenticated manifest (`bb-backup-v2`), PostgreSQL restore that drops the
database it created on failure, and database-name validation. Its four tests are
kept as `apps/api/test_backup_enc.py` (adapted to the merged API). The G01–G05
fixes already in this repo were kept.

## Later upload — `files_1.zip` → `Bugython-Ultimate-3.0.2-MAX-PRO.zip`

| Property | Value |
| --- | --- |
| files_1.zip SHA-256 | `cda8710c4728ebc58cfcb75f57c22c5255ad9ffdfc3b2ede606579bdf6a2c4a5` |
| inner ZIP SHA-256 (as uploaded) | `c7aa9c4511f00aca3b1141ce08c12b8ecebec14e55a2f6b066ebed0b2f0d4a63` |
| Contents | my 3.0.0 tree (commit 63f1f42) + the I01–I05 recovery fixes in `backup.py` / `app.py` + `apps/api/test_recovery_i.py` |

Merged into this tree: `backup.py` (checkpoint-required PostgreSQL restore,
keyring install, crash-safe restore markers, every-tenant checkpoints, piped
pg_dump/pg_restore), the `interrupted restore` guard in `app.py`, and its two
recovery tests. This tree keeps everything it already had on top (SECURITY.md,
SBOM, SDK, crash-recovery drill, atomic backup write) and adds I06–I10.
