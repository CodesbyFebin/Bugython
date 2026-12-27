# RC31 controlled reconciliation (local candidate, not a release)

Source input: the uploaded signed RC31 preview identifies commit
`35a8becda49324adbda1e08246478af82132f6922142557b1938be1961147af3`,
archive SHA-256 `b1f85155a44ffa31b715fb3e7363a084937bb26980244f4a27ed42624726185d`.
The signature establishes integrity against its embedded key only. The active
PR #3 parent was `aaf35aeadc0bfc776e1f871edf9a14a8bc0ed3b9da3d264c8337801965caa0f7`.
A subsequent concurrent provenance-only commit `4303c1008b29c74906218473e0a9c45b6a87154305fffeb95969bd9e889534a1` was incorporated byte-for-byte. Its historical provenance file is preserved, not presented as an attestation of reconciled bytes. The histories diverged. This is an additive, reviewed reconciliation against
the active parent, **not a branch replacement or a release**.

## Implemented
- Keep the 40 existing routed modules, eight suites, four pillars, session
  identity validation, Replay Boot timeout/cancellation, mobile navigation,
  static manifest MIME, pinned runtime workflows, admission boundaries,
  historical evidence and existing regressions intact.
- Add persistent Blackboard collaboration within the existing Board view:
  tenant-scoped memberships and regions, user-submitted contributions,
  review decisions, data-only agent/tool registries and handoff metadata,
  snapshots, local audit verification and fenced collaboration task leases.
  No agent, tool or notebook source is invoked by this service.
- Scope task transitions to the selected tenant and board; reject stale
  lease tokens and retain epoch tombstones. Require owner/admin for full
  board evidence; disallow owner downgrade and reactivation of rejected or
  quarantined records. Quarantine previously active leases on database restore.
  The local hash chain is not a separately trusted checkpoint or attestation.
- Add source-only deterministic notebook packages for manual Kaggle/Colab
  upload. Simulated outputs are omitted; non-Python cells are markdown.
  Source and receipts may contain sensitive user data; inspect before upload.
  No credentials, remote invocation or provider attestations are generated.
  Notebook access is tenant-scoped even for administrators.
- Add the opt-in local AgentGit workspace on the existing Forge route.
  The default is disabled. For single-process local qualification only,
  the operator may set `BUGYTHON_LOCAL_GIT=1` and configure an absolute,
  private, non-symlink `BUGYTHON_GIT_ROOT` with a separately installed Git.
  All Git operations use locally generated paths and local repositories,
  fixed argv, no external remotes or hooks. Default branch changes require
  current independent review of pinned source and target commits.
  The existing server-wide 64 KiB HTTP request ceiling remains in force.
  Local Git repository storage is distinct from the database; encrypted,
  independently verified volume/database recovery and resource limits remain
  unqualified. Do not enable in a production environment. No untrusted Git
  archive restore helper or external CLI submission automation has been added.
- Regenerate OpenAPI, SDKs and static feature inventory; bind and escape dynamic path parameters and correctly map reserved body names such as Python from_ to JSON from. Actual route additions
  are wired to the authenticated backend, not a simulated production mock.

## Deliberately not claimed or enabled
The incoming twenty supplementary module labels, standalone boot animation,
tooling/competition templates, external provider execution, Git volume backup
helper, and alternative source shell remain available in the separately retained
RC31 input/commit, not promoted as production functionality. No existing
registered module was removed. The existing terminal-green workspace is retained.
Integrated offensive execution stays disabled. No arbitrary code execution,
remote Git integration, external model or target invocation is enabled.

## Qualification
Local tests and reproducible candidate packaging are recorded separately with
exact source identities. Both hosted CI and manual accessibility, production
PostgreSQL, installed-container SBOM and vulnerability checks, independent
signing/checkpoint custody, runtime containment and real-model benchmark results
remain required. This file does not assert independent trust or release approval.
