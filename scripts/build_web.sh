#!/usr/bin/env bash
# Build the React frontend into apps/web/dist
set -euo pipefail
cd "$(dirname "$0")/../apps/web"
npm ci --no-audit --no-fund
npm run build
