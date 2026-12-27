#!/usr/bin/env bash
# Run only after the candidate archive was verified/extracted.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${BUGYTHON_KEY_PASS:?Set a new signing-key passphrase (not part of the distribution)}"
[[ -f apps/web/dist/index.html && -d runtime/wheelhouse ]] || { echo "Runtime candidate payload is missing" >&2; exit 1; }
python3 -c 'import platform,sys; assert sys.version_info[:2]==(3,12) and platform.system()=="Linux" and platform.machine()=="x86_64"'
python3 -m venv .runtime-venv
.runtime-venv/bin/pip --disable-pip-version-check install --no-index --find-links="$PWD/runtime/wheelhouse" -r runtime-wheels-linux-x86_64.txt --require-hashes
.runtime-venv/bin/pip check
exec .runtime-venv/bin/python apps/api/server.py
