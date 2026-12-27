#!/usr/bin/env bash
# Run the core verification suites; --full adds the additional checks.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export BUGYTHON_KEY_PASS="${BUGYTHON_KEY_PASS:-verify-pass}"
# Always build from the locked source: an existing index could be stale.
# Stop before the API, smoke and browser checks if the build fails.
echo "== build SPA from locked dependencies"
bash "$ROOT/scripts/build_web.sh"

echo "== apps/api unit + HTTP tests"
(cd "$ROOT/apps/api" && python3 -m unittest discover -s . 2>&1 | tail -3)
echo "== packages/osrp protocol tests"
(cd "$ROOT/packages/osrp" && python3 -m unittest discover -s osrp 2>&1 | tail -3)
echo "== apps/verifier OSRP Verifier v1.2 tests"
(cd "$ROOT/apps/verifier" && python3 -m unittest discover -s osrp 2>&1 | tail -3)
echo "== integration smoke test"
python3 "$ROOT/tests/integration_smoke.py" 2>&1 | tail -2
echo "== SDK smoke test (generated client against a live server)"
python3 "$ROOT/tests/sdk_smoke.py" 2>&1 | tail -1
echo "== crash-recovery drill"
recovery_args=()
if [ "${1:-}" = "--full" ]; then recovery_args+=(--require-postgres); fi
python3 "$ROOT/tests/crash_recovery.py" "${recovery_args[@]}" 2>&1 | tail -1
echo "== browser e2e (needs playwright + chromium)"
if python3 -c "import playwright" 2>/dev/null; then python3 "$ROOT/tests/e2e_spa.py" 2>&1 | tail -2; else echo "skipped: playwright not installed"; fi
if [ "${1:-}" = "--full" ]; then
  echo "== PostgreSQL suite (needs pip install pgserver)"
  python3 "$ROOT/tests/pg_suite.py" 2>&1 | tail -2
  echo "== backup and restore (SQLite + PostgreSQL)"
  python3 "$ROOT/tests/backup_restore.py" --require-postgres 2>&1 | tail -1
  echo "== accessibility audit (needs playwright + axe-core)"
  python3 "$ROOT/tests/a11y_audit.py" 2>&1 | tail -4
  echo "== accessibility manual review (needs playwright + chromium)"
  python3 "$ROOT/tests/a11y_manual_review.py" 2>&1 | tail -2
  echo "== HackaSandbox cross-repo integration (needs Node >= 22.5 and a HackaSandbox checkout)"
  HACKASANDBOX_CHECKOUT="${HACKASANDBOX_CHECKOUT:?Set exact pinned HackaSandbox checkout}" python3 "$ROOT/tests/sandbox_cross_repo.py"
fi
