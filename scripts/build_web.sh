#!/usr/bin/env bash
# Build the React frontend into apps/web/dist
set -euo pipefail
cd "$(dirname "$0")/../apps/web"
npm install --no-audit --no-fund
npm run build
