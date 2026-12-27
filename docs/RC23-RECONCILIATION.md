# RC23 — reconciliation and execution safety boundary

Inputs observed in Git:
- Previous integration head: `1da919555618dd4f4cb210ee3274ce3bcca77a91811dda25a6581d4522501796`.
- RC14 successor/base: `8d0625a66fde8cb726896b01fc5caa6c0b61c9d01a15f1f9925e8640bff277b4`.
- Upstream contract: HackaSandbox `144c9b5bb22e0ed04205dcc1abf7fc2e72048f8e`.

The base had already incorporated earlier integration changes and independently added a legacy operator-token
execution API. That API accepted caller-selected repositories, commits, projects, prompts and capabilities;
a generic challenge receipt was not a workload-specific authorization. It also pinned the first runtime key
it observed and allowed admin reads across tenant boundaries. This was incompatible with the RC22 read-only
boundary. The integration branch reconciles both histories, restores the dedicated read-only bridge and
denies all legacy remote mutations even when an operator token is configured. Do not enable legacy API
behavior on the base branch; review this patch before any deployment. No PR is merged by this work.

The old execution job table and SDK paths are retained. Historical records are tenant-scoped (including admin)
and identified as unqualified. Legacy OSRP verification checks local signature/binding, not runtime trust,
artifact bytes, isolation or current authorization. PostgreSQL gets the corresponding idempotent tables.
The UI uses the authenticated read-only contract and displays historical records separately.

## Qualification

The integration test starts the real pinned upstream control service with recorded synthetic evidence.
It verifies the manifest and artifact bytes, project binding, wrong token rejection and mismatched signing key;
this is not a test of actual container execution. The legacy operator path is covered by HTTP regressions.
`tests/hsx_integration.py` is retained as a historical test of the superseded operator contract; it is not
a valid qualification test of RC23. Use `HACKASANDBOX_CHECKOUT=/path/to/pinned/source python tests/sandbox_cross_repo.py`.

No workload-specific signed runtime authorization, rootless workload qualification, resource enforcement,
independent checkpoint or real inference benchmark has been established. No final distribution or rating
is warranted. The historical 3.x reports remain historical evidence, not fresh qualification.

## Authentication follow-up

The existing MFA flow permitted replacing active enrollment, retained older single-factor sessions,
and the SPA did not complete MFA challenges. RC23 now denies replacement, revokes other sessions on
activation, atomically consumes second-factor tokens/recovery codes and clears pending tokens on
password recovery. The SPA handles TOTP and recovery-code challenges for password and SSO sign-in.
OIDC now requires a verified email and local MFA for staff. Configured provider trust, issuer/subject
account linkage, PKCE, encrypted TOTP custody, independent IdP testing and complete enterprise
authorization still require qualification. The in-repository OIDC tests use a controlled test provider
with real RSA signatures, not a live third-party IdP.
