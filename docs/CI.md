# Continuous integration

The [draft PR #3](https://github.com/CodesbyFebin/Bugython/pull/3) runs the
seven-job workflow in `.github/workflows/ci.yml`. Each job checks out the
exact SHA-256 source commit; a PR's synthetic merge commit is not used as
test evidence. The workflow also supports branch pushes and manual dispatch.

| Job | Checks |
| --- | --- |
| `api-sqlite` | Locked SPA build, high/critical web advisory gate, API SQLite unit and HTTP tests, SBOM/OpenAPI/feature-inventory/SDK drift gates, protocol and verifier tests, integration and SDK smoke, crash recovery |
| `postgres` | Locked SPA build, API PostgreSQL 16 tests, encrypted backup/restore |
| `web` (three jobs) | Locked SPA build, Chromium / Firefox / WebKit E2E and automated axe accessibility checks |
| `hackasandbox-source` | Pinned source integrity and control-plane tests (no live workload) |
| `hackasandbox-contract` | Pinned upstream read-only contract and separate preflight verifier |

See [Actions](https://github.com/CodesbyFebin/Bugython/actions) for exact-head
results and counts. [Run 52097885193](https://github.com/CodesbyFebin/Bugython/actions/runs/52097885193)
passed on the preceding commit `aede08e`; subsequent commits need their own runs.

## Local verification

Install Python requirements and the optional browser, PostgreSQL and other
test dependencies described in the README and workflow.

```bash
bash scripts/verify_all.sh
```

The local runner builds the SPA **every time**, using `npm ci` from the
committed lockfile before any API, smoke or browser checks. A pre-existing
`dist/index.html` is not accepted in lieu of a fresh build. An installation or
build failure stops the runner before tests. The default runner includes
Chromium E2E when Playwright is installed.

```bash
HACKASANDBOX_CHECKOUT=/path/to/exact-pinned-checkout bash scripts/verify_all.sh --full
```

The full runner also performs PostgreSQL, backup/restore, accessibility and
read-only cross-repository contract checks. CI additionally runs Firefox,
WebKit, drift checks and separate pinned source/verifier jobs. Automated
accessibility and local cryptographic evidence do not establish manual
assistive-technology review or external production signer custody.

No workflow outcome is a release authorization. See `docs/STATUS.md` and
`docs/RC22-RC30-QUALIFICATION-LEDGER.md` for remaining gates.
