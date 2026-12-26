#!/usr/bin/env bash
# Run every test suite in this repo.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export BUGYTHON_KEY_PASS="${BUGYTHON_KEY_PASS:-verify-pass}"
echo "== apps/api unit + HTTP tests"
(cd "$ROOT/apps/api" && python3 -m unittest discover -s . 2>&1 | tail -3)
echo "== packages/osrp protocol tests"
(cd "$ROOT/packages/osrp" && python3 -m unittest discover -s osrp 2>&1 | tail -3)
echo "== apps/verifier OSRP Verifier v1.2 tests"
(cd "$ROOT/apps/verifier" && python3 -m unittest discover -s osrp 2>&1 | tail -3)
if [ ! -f "$ROOT/apps/web/dist/index.html" ]; then
  echo "== build SPA for full-stack smoke test"
  (cd "$ROOT/apps/web" && npm ci && npm run build)
fi
echo "== integration smoke test"
python3 "$ROOT/tests/integration_smoke.py" 2>&1 | tail -2
echo "== SDK smoke test (generated client against a live server)"
python3 "$ROOT/tests/sdk_smoke.py" 2>&1 | tail -1
echo "== crash-recovery drill"
python3 "$ROOT/tests/crash_recovery.py" 2>&1 | tail -1
echo "== browser e2e (needs playwright + chromium)"
if python3 -c "import playwright" 2>/dev/null; then python3 "$ROOT/tests/e2e_spa.py" 2>&1 | tail -2; else echo "skipped: playwright not installed"; fi
if [ "${1:-}" = "--full" ]; then
  echo "== PostgreSQL suite (needs pip install pgserver)"
  python3 "$ROOT/tests/pg_suite.py" 2>&1 | tail -2
  echo "== backup and restore (SQLite + PostgreSQL)"
  python3 "$ROOT/tests/backup_restore.py" 2>&1 | tail -1
  echo "== accessibility audit (needs playwright + axe-core)"
  python3 "$ROOT/tests/a11y_audit.py" 2>&1 | tail -4
fi
