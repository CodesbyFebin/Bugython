# Security policy

Bugython Ultimate 3.1 MAX PRO — the Verifiable Cybersecurity OS.
Discover. Verify. Defend. · Proof over Promises.
Proof over Promises.

## Reporting a vulnerability

Please do **not** open a public issue for a security problem.

- Email **security@bugython.in** with the details (or use GitHub's private
  "Report a vulnerability" advisory on the repository once it is hosted).
- Include: the affected component and file, the version/commit, a reproduction
  (request, payload, steps), and the impact you believe it has.
- Encrypt if you can: PGP key fingerprint on request.

What to expect:

| Step | Target |
| --- | --- |
| Acknowledgement | within 3 working days |
| Triage and first assessment | within 10 working days |
| Fix or a mitigation plan | within 90 days of the report |
| Credit in the changelog | on request, when the fix ships |

Please give us the 90 days before any public disclosure. If a fix is not ready
in time we will tell you why and agree a new date with you.

## Supported versions

| Version | Supported |
| --- | --- |
| 3.0.x (current) | yes |
| 2.0.0-rc4.x | no — upgrade |
| anything older | no |

## Scope

In scope: the code in this repository — `apps/api` (API, store, backup,
PostgreSQL adapter), `apps/web` (SPA), `apps/verifier`, `packages/osrp`,
`hunter`, the scripts and the CI workflow.

Out of scope: findings that need a compromised host or browser extension; spam
or social-engineering reports; missing hardening headers with no demonstrated
impact; reports about dependencies that are already public upstream (report
those upstream — but do tell us so we can bump).

**Authorised testing only.** The platform runs competitions where researchers
test *challenge scopes that a sponsor authorised*. There is no blanket
permission to test any system mentioned in the docs or the demo data. Do not
run scans against third-party hosts.

## How the security model works (so a report can be judged)

- **Server-authoritative.** The browser never decides a role, an authorisation,
  a receipt or a reward. `GET /challenges`, `/submissions`, `/stats`, `/ledger`,
  `/audit`, `/events` are scoped by the server to the caller's role and tenant.
- **Authorisation.** A challenge is live only after an operator approval that
  signs an *authorization* receipt binding its tenant, scope and deadline.
  Joining and submitting check that receipt, the deadline and the scope suffix.
- **Separation of duties.** A judge cannot decide a report they filed or an
  appeal of their own decision; a hunter cannot triage; a sponsor cannot triage.
- **Evidence.** Receipts are Ed25519 signatures over RFC 8785 canonical JSON,
  chained per tenant (`seq`, `prev_event`, `sha256`); an independent verifier
  (`apps/verifier`) checks them offline. A receipt proves the bytes were signed
  by a key — it does not by itself prove the vulnerability is real.
- **Keys.** The signing keyring is PKCS8-encrypted with
  `BUGYTHON_KEY_PASS`; `rotate-key` / `revoke-key` exist and a revoked key
  invalidates the receipts it signed.
- **Backups.** AES-256-GCM + scrypt, streamed in 1 MiB chunks, keyring included,
  checkpoint-required restore, unverified historical receipts block a restore.
- **Tenants.** Every query that touches a submission is tenant- or owner-scoped;
  cross-tenant access is tested in `apps/api/test_security.py`.

## Known limitations (honest list)

- No MFA, OIDC, email verification or password recovery yet.
- No RFC 3161 trusted timestamps; no independent checkpoint custody service.
- Remediation commits are human-attested and not checked against a repository.
- CyberLab sessions are records only — no code execution.
- Hackbot AI is a deterministic rule baseline, not an LLM.
- Real-money payouts are disabled (ledger records only).
- Browser tests run on Chromium only (Firefox/WebKit need system libraries this
  environment does not have).
- No independent security assessment has been done; the score in
  `docs/STATUS.md` is a self-assessment.

## Supply chain

`docs/sbom.cdx.json` is a CycloneDX 1.6 SBOM for the Python and npm
dependencies (validated against the official schema). Python dependencies are
pinned in `requirements.txt`; the web dependencies in `apps/web/package-lock.json`.
Regenerate with `python3 scripts/gen_sbom.py`.

## What we do when a fix ships

A regression test for the reported defect is added to `apps/api/test_*.py` (or
`tests/`) and named after it, so the same bug cannot come back silently.
