# J08 — Immutable image identities and installed-image qualification

This increment does not enable any Bugython execution path and publishes no image.
The existing vendor source manifest and its historical dependency evidence remain unchanged.

## What is pinned

`docs/container-images.json` records the OCI image index digests and Linux child
manifest identities resolved from Docker Hub metadata and independently compared
with the registry response header and SHA-256 of the exact registry manifest bytes.
`Dockerfile` uses immutable references. The web build moves from EOL Node 20 to
Node 24 (the supported LTS line already used for HackaSandbox); Python stays 3.12.
The current draft candidate uses official Alpine/musl base images after the Debian scan identified unresolved distribution advisories. CPython 3.12 musllinux x86_64 and aarch64 wheels are available for cffi, cryptography and psycopg-binary; the Docker build requires binary wheels. The separate glibc Linux runtime bundle is not changed. Both actual base references have linux/amd64 and linux/arm64 entries. This is
identity coverage, not an assertion both platforms have been executed.

The Dockerfile now also copies the PostgreSQL migration directory needed by the
database adapter. Build context exclusions omit local caches, Git metadata, local
DB/keyring files and root environment secrets without changing the frozen vendor
manifest. Existing named volume ownership and runtime user behavior remain
unchanged; a non-root migration needs separately qualified data compatibility.

## Evidence and release gate

`scripts/verify_container_pins.py --registry` retrieves immutable index bytes
from the registry and verifies the header, digest and child-platform map.
`scripts/gen_sbom.py` rejects mutable Dockerfile references and creates a
deterministic schema-validated source SBOM; the image scanner pins are excluded
from the shipped application dependency graph.

The exact-head **Installed image qualification** GitHub workflow builds the
web-build stage and runtime image locally on an Ubuntu runner, runs a network-none
HTTP health and authorization smoke test, verifies frozen imported source, checks
the migration is present, and saves the two local Docker archives. Syft and Grype
are run as digest-pinned tools, not as shipped runtime dependencies. Only evidence,
not the images, is uploaded. The evidence includes source commit, registry
verification, image inspections and archive SHA-256, native and CycloneDX 1.6
SBOMs, both vulnerability reports, scanner versions, license-metadata summary,
and SHA256SUMS. The workflow rejects invalid/missing inventory and fails on any
high/critical vulnerability in either image. Failed scan reports are retained.

The source and installed-image workflow action references are pinned to exact official action commits. Scanner findings are dependency intelligence, not proof of exploitability; missing
license metadata is recorded, not declared allowed. The scan database is refreshed
at run time. Full legal/license review, complete runtime protection, external
signer custody, physical isolation and production qualification remain separate
gates. No new final ZIP or release is created.

## Retained Debian baseline and Alpine candidate

Exact-head Debian build and startup succeeded on `d2a9a36` but the image gate
failed. Its source CI was green (7/7). The independently downloaded evidence ZIP
matched its GitHub SHA-256 and internal checksums. A compact inventory of every
advisory match, severity and fix state plus the original image identities and
artifact checksums is retained in [J08-IMAGE-BASELINE-d2a9a36.json](J08-IMAGE-BASELINE-d2a9a36.json).

| Debian image | Components | Critical | High | Moderate | Low | Negligible |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Web build | 3513 | 4 | 51 | 83 | 20 | 68 |
| Application runtime | 2781 | 2 | 65 | 103 | 14 | 55 |

No advisories were ignored or reclassified. The Alpine alternative changes the
OS package ecosystem (apk rather than deb); real built-image scans determine
whether the candidate reduces risk. No clean scan is claimed in advance.

## RC38 remediation candidate — 28 December 2026

The prior exact-head Alpine scan (GitHub job 161487573822) reported 32 high
findings in the web build and one critical plus 12 high in the runtime.
Keep that evidence and the Debian baseline above. The Alpine v3.25 main APK
indices for x86_64 and aarch64 were retrieved and both list the exact patched
busybox, busybox-binsh and ssl_client 1.38.0-r13, krb5-libs 1.22.5-r0 and
sqlite-libs 3.54.1-r1. The Dockerfile requests those exact versions; APK
repository signature verification remains enabled. The two SQLite advisories
with no fixed version in the previous report remain subject to fresh scanning.

The build stage removes the unused bundled npm executable and library before
any application install, replacing it with a separately SHA-512-pinned native
pnpm 12.31.0 archive per architecture. It retains the package's metadata and
licenses for inventory. The npm lock is retained; the imported pnpm lock
contains exactly the same 120 name/version/integrity sets. Only the existing
esbuild dependency's install script is allowed. Both lockfiles are checked
before install; the source SBOM explicitly includes the new build tool and
declared APK corrections. The other build workflows retain their prior npm
lock and are not reclassified as installed-image evidence.

The local native pnpm frozen-lock build passed. No clean image scan is claimed
until the hosted Docker build and unsuppressed Syft/Grype scan complete.
