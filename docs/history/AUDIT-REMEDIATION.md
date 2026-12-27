# A01-A25 remediation matrix (honest status)
Implemented in standalone RC1-RC4 core: A01 auth+PBKDF2+sessions, A02 judge RBAC,
A03 tenant on challenges/submissions, A04 self-triage blocked, A06 server timestamp,
A07 HMAC-signed receipts (Ed25519 hardening pending), A08 ScopeGuard, A09/A14
idempotent reward ledger, A11 official CVSS 3.1, A12 duplicate candidates vs persisted
reports, A13 durable triage state machine, A15 server deadline, A16 secrets-based tokens
(client invite codes use crypto.getRandomValues in web app), A17 joined-only submit,
A19 ledger-derived leaderboard, A21 reproducible stdlib build + Docker/CI files,
A23 unit tests for core.
Partial: A05/A10 hackbot is labelled simulation, no lab execution; A18 retry queue pending;
A20 live feed is seeded demo in web prototype; A22 strict typing pending in React source;
A24 reduced-motion in web upgrade; A25 audit log present, monitoring/backup tooling pending.
Roadmap RC5-RC8: isolated labs, real Hackbot AI with benchmarks, enterprise modules,
WCAG/browser qualification, SBOM + signed provenance, independent security assessment.
No simulated finding, earning or payout in this core is presented as production evidence.
