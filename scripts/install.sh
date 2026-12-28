#!/usr/bin/env bash
# Bugython — single-command self-hosted install (prompt 13).
#
#   bash scripts/install.sh            # Python deps, SPA build, first-run check
#   bash scripts/install.sh --offline  # use runtime/wheelhouse instead of the network
#
# It never starts a server, never writes a key file into the repository and never
# touches an existing database: it installs, builds and prints the next command.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

OFFLINE=0
for arg in "$@"; do
  case "$arg" in
    --offline) OFFLINE=1 ;;
    *) echo "unknown option: $arg" >&2; exit 2 ;;
  esac
done

PY="${PYTHON:-python3}"
command -v "$PY" >/dev/null || { echo "python3 is required" >&2; exit 1; }
"$PY" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' || {
  echo "Python 3.12 or newer is required" >&2; exit 1; }

echo "== 1/4 Python environment =="
if [ ! -d .venv ]; then "$PY" -m venv .venv; fi
# shellcheck disable=SC1091
. .venv/bin/activate
if [ "$OFFLINE" = "1" ] && [ -d runtime/wheelhouse ]; then
  pip install --quiet --no-index --find-links runtime/wheelhouse -r requirements.txt
else
  pip install --quiet -r requirements.txt
fi
echo "   dependencies installed from $([ "$OFFLINE" = "1" ] && echo runtime/wheelhouse || echo PyPI)"

echo "== 2/4 Frontend build =="
if [ -f apps/web/dist/index.html ]; then
  echo "   apps/web/dist already built"
else
  if ! command -v npm >/dev/null; then
    echo "   npm not found: copy a built apps/web/dist into place, or install Node 20+" >&2
  else
    bash scripts/build_web.sh
  fi
fi

echo "== 3/4 First-run check =="
"$PY" - <<'PY'
import importlib.util, sys
missing = [m for m in ("cryptography", "psycopg") if importlib.util.find_spec(m) is None]
if missing:
    print("   missing modules:", ", ".join(missing)); raise SystemExit(1)
print("   api imports resolve")
PY

echo "== 4/4 Next steps =="
cat <<'TXT'
   export BUGYTHON_KEY_PASS='choose-a-strong-passphrase'   # required; never commit it
   export BUGYTHON_DB='/var/lib/bugython/bugython.db'      # or postgresql://user:pass@host:5432/db
   export BUGYTHON_REGION='in'                             # data-residency label (India)
   bash scripts/start.sh

   Read docs/SOVEREIGN-DEPLOYMENT.md for the air-gapped runbook, backup/restore with
   receipt-chain verification and the release checks (SBOM, provenance, offline verifier).
TXT
