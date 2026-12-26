# Continuous integration

`.github/workflows/ci.yml` runs three jobs on every push to `main` and on every
pull request (and can be started by hand with `workflow_dispatch`):

| job | what it runs |
| --- | --- |
| `api-sqlite` | `python3 -m unittest discover -s apps/api` (144 tests), the OpenAPI in-sync check, the SDK in-sync check, `packages/osrp` (15), `apps/verifier` (15), `tests/integration_smoke.py` (77), `tests/sdk_smoke.py` (19), `tests/crash_recovery.py` (15) |
| `postgres` | `tests/pg_suite.py` — the same 144 tests on PostgreSQL 16 (bundled via pip `pgserver`) — and `tests/backup_restore.py` (51 checks, SQLite + PostgreSQL) |
| `web` | `npm ci && npm run build`, then `tests/e2e_spa.py` (Chromium) and `tests/a11y_audit.py` (axe-core, 207 page audits) |

Two drift gates fail the build if anything is stale:

```bash
python3 scripts/gen_openapi.py && git diff --exit-code docs/openapi.json
python3 scripts/gen_sdk.py     && git diff --exit-code packages/sdk
```

## Run the same thing locally

```bash
bash scripts/verify_all.sh --full     # everything above except npm ci / playwright install
```

or the fast subset (no PostgreSQL, no browser):

```bash
bash scripts/verify_all.sh
```

## Honest state

- The workflow was validated by parsing the YAML and by running every command it
  contains locally, in this environment (see the results in `docs/STATUS.md`).
- It has **not** run on GitHub: there is no remote repository to push to
  (`CodesbyFebin/Bugython` does not resolve), so no CI run URL exists.
- The repository is a local git repo; the final commit is the one reported in the
  chat and in `release/VERIFICATION.txt`.
