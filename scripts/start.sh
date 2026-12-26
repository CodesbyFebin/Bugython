#!/usr/bin/env bash
# One-command local startup: build the SPA if needed, then run the server on :8787
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [ ! -f apps/web/dist/index.html ]; then "$ROOT/scripts/build_web.sh"; fi
: "${BUGYTHON_KEY_PASS:?export BUGYTHON_KEY_PASS before starting}"
exec python3 apps/api/server.py "$@"
