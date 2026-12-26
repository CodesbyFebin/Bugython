# Provenance

What went into this build and how to check it.

## Inputs

| Input | Where it came from |
| --- | --- |
| Bugython source | this repository, branch `feat/ultimate-3.0-max` |
| HackaSandbox Sovereign OS | `CodesbyFebin/HackAsandboX`, `sovereign/` (schema `hackasandbox.sovereign.v1`) — not vendored, called over HTTP |
| Original archives | `docs/history/` and `docs/SOURCE-RECONCILIATION.md` (SHA-256 recorded there) |

## Build

| Step | Command |
| --- | --- |
| API tests | `python3 -m unittest discover -s apps/api` (144) |
| PostgreSQL | `python3 tests/pg_suite.py` (144 on PostgreSQL 16) |
| SPA | `cd apps/web && npx tsc --noEmit && npx vite build` |
| OpenAPI | `python3 scripts/gen_openapi.py` (111 paths, 120 operations) |
| SDK | `python3 scripts/gen_sdk.py` (Python + TypeScript, 120 methods) |
| SBOM | `python3 scripts/gen_sbom.py` → `docs/sbom.cdx.json` |
| Integration | `python3 tests/hsx_integration.py` (27 checks, real HackaSandbox) |

## Checksums

- `Bugython-Ultimate-4.0-MAX-PRO-FINAL.zip.sha256` — the archive.
- `docs/sbom.cdx.json` — CycloneDX 1.6 SBOM of the Python + npm dependency sets.
- `docs/openapi.json` — spec digest is embedded in the generated SDK (`SPEC_SHA256`).

## What is NOT claimed

- No signed build attestation (no Sigstore/OIDC identity), no container digests.
- No RFC 3161 timestamps; receipts carry server time only.
- HackaSandbox's own test suite was not re-run here; its evidence receipt says
  `assurance: worker-reported` and `zkProof: not_generated`.
