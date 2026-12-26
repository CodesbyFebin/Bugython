# RC21 integration foundation (not a final qualification)

Bugython RC14 base: 3d06030e9f656da72e06d6e434c01652145ee86e00622a3e994d85877b0b9bce
Initial audit base: 7bb473569c18589bf940ce9e9d7b55132435099da241120bbea76753858803fb
RC14 vendored snapshot is preserved unchanged; the live status service uses the separately pinned integration commit.
HackaSandbox base: f30d241a5eb25a4928d95e55070e8e998e975080
Pinned integration commit: 2d46a3ccf8c8101ef26eef60210fd40ce2e2b10a

The supplied archive declared ced9cc9f963923505d621af626c516f3e1339022
and all 252 file entries matched that commit byte-for-byte. It predates
the draft runtime branch. The supplied HTML had a damaged gzip-like header
and 7,128 Unicode replacement sequences; its source could not be read.
The workspaces use the existing accessible green-accent design instead.

## Start

Follow HackaSandbox's sovereign/README.md for its independent Node 24 service.
In the same host's private environment configure its operator and worker tokens,
SOVEREIGN_BUGYTHON_PROJECT=bugython-tenant1 and a distinct random
SOVEREIGN_BUGYTHON_TOKEN. Start only the control service. Independently provision
its PEM signing public key; do not download a key from the status API and trust it.

In Bugython configure BUGYTHON_SANDBOX_PROJECT with that exact project,
BUGYTHON_SANDBOX_TENANT with the exact existing staff tenant identity,
BUGYTHON_SANDBOX_TOKEN with the dedicated read-only credential,
BUGYTHON_SANDBOX_ORIGIN with http://127.0.0.1:8788, and
BUGYTHON_SANDBOX_PUBLIC_KEY with the independently provisioned PEM file path.
Keep secrets outside source. Start Bugython using its existing startup instructions.

The Execution Center is staff-only and binds one tenant to one project per
installation. The cross-repo test uses the real server and SQLite control state
with a synthetic worker evidence fixture, not an actual container workload.
The integration verifies the Ed25519 manifest, task ID, spec digest and commit
against a separately pinned key. It does not verify artifact bytes, host
attestation, OSRP authorization or the worker's reported outcome as fact.
Older truncated signer IDs are not supported by this new adapter. Rotate the
independent pin through an operator-controlled change. Existing OSRP receipts,
historical data, modules, API routes and SDKs are not replaced.

## Release gates

RC21: source and archive inspection, versioned read-only HTTP contract,
tenant enforcement, pinned-key verification, frontend wiring and targeted tests.
Execution is not enabled. The existing generic worker supports coding tests,
and the existing scope approval system does not bind approvals to those jobs.
The sandbox accepts only SHA-1 Git commit IDs, while Bugython uses SHA-256 Git;
do not pass an arbitrary commit, target, command or prompt across the boundary.

RC22–RC30 remain open: trusted workload catalog, exact scope and policy
authorization binding, rootless startup and per-job checks, resource/cancellation
and recovery qualification, governed model integration, complete OSRP linkage,
cross-browser and PostgreSQL qualification, historical evidence preservation
matrix, independent provenance and reproducible signed final artifact.
