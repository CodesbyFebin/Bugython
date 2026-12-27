# BUGYTHON Ultimate 4.0 MAX PRO — RC22–RC30 qualification ledger

**Source snapshot reviewed:** Bugython `723b7bef` on stacked draft PR #2.
HackaSandbox `144c9b5b` on stacked draft PR #17.
Both repositories remain independent. The earlier RC14 vendored source remains preserved
as a pinned historic copy; the separately deployed upstream serves the integration API.
These entries describe implementation, NOT production certification.

## Evidence hierarchy

1. GitHub SHA and workflow results identify exactly the source under test.
2. Source inspection and regression fixtures demonstrate control-plane logic.
3. Loopback integration establishes an authenticated protocol, not a real workload.
4. Production execution requires actual bounded rootless container tests, host proofs,
   scope approvals, disaster recovery and independent assessment.
5. The RC21 archive checksum supplied for this review is historical, not a reproducible
   signed FINAL artifact for this new head.

## J01–J12 ledger

| ID | Finding | RC22 action / observed source evidence | Gate |
|---|---|---|---|
| J01 | Execution policy not bound to scope approval | Generic HackaSandbox `Control.claim` refuses `bugython-*` jobs; no execute route introduced. | P0 safely blocked, feature not implemented |
| J02 | SHA-256 Bugython vs SHA-1 HackaSandbox source identity | Both IDs remain immutable and distinct. New standalone `scripts/verify_runtime_pair.py` verifies two separately pinned historical runtime candidates without executing either, enforcing distinct SHA-256 and SHA-1 commit formats, product identity, all archive hashes and a canonical pair digest. See `J02-RUNTIME-PAIR-EVIDENCE.json`; actual integrated source binding remains open. | Partial |
| J03 | Artifact-byte verification | Read-only project-bound evidence endpoint; Bugython verifies independent Ed25519 pin, manifest digest, exact UTF-8 artifact sizes/bytes and hashes; all errors fail closed. | Partial; fresh CI and full OSRP linkage required |
| J04 | Host isolation attestation | Prior upstream CI tests rootless boundary, but Bugython has no host-bound independently verified attestation. | Open |
| J05 | Worker outcome independence | UI explicitly says `Worker-reported`; bytes do not certify runtime claims. | Open |
| J06 | Tenant-project mapping cardinality | One tenant/project per installation. | Open |
| J07 | Actual educational container jobs | No Bugython jobs execute; generic worker explicitly rejects Bugython prefix. | Open |
| J08 | Combined CycloneDX SBOM | Deterministic CycloneDX 1.6 source graph with frozen historical HackaSandbox inventory, immutable Dockerfile Node 24 and Python 3.12 Alpine OCI indices, platform child digests, independent external runtime evidence, and excluded digest-pinned image scanners. See [J08 installed-image qualification](J08-IMAGE-QUALIFICATION.md). Build/installed-image inventory, vulnerability and license evidence are reported by a separate exact-head workflow; the Debian negative scan is retained (122 high/critical matches) and the Alpine candidate requires independent qualification and full license review. | Partial |
| J09 | Signed reproducible provenance | `scripts/provenance.py` signs a file manifest with the Bugython Ed25519 key and verifies it offline; `scripts/build_release.py` writes a deterministic ZIP (same tree → same hash). External signer custody / timestamp authority still open. | Partial |
| J10 | Design reference corrupted | Readable references stored (`docs/design-reference/` + `variants/{ultmax,agentsec,agentsec-asi,bugython-unified}`; five records-API prototypes). Unified views preserve all 40 implemented modules and link to the 60-module reference reconciliation; the user-supplied fourth revision is retained as inert source bytes, matching all 40 product names/suites/pillars with 20 explicit reference-only modules. The Boot dashboard style is adapted to live server records; full browser and human qualification remains open. | Partial |
| J11 | Legacy report branded 3.1 | Historic 3.1 report retained as historical evidence, not mislabelled 4.0 results. | Open |
| J12 | Bugython Firefox/WebKit | The three-browser matrix (chromium, firefox, webkit) is green on the previously qualified head (CI 7/7 on d2a9a36 and earlier). Local sandbox still has no firefox/webkit libs — CI only. | Resolved (CI) |

## Protocol guarantees

- The special bearer token is read-only and tied to one `bugython-*` project.
- Runtime and Bugython each enforce project equality; only staff roles may view status.
- The upstream metadata response contains no artifact plaintext.
- Exact evidence bytes are obtainable only through the scoped `GET /v1/evidence/bugython/:taskId`.
- The backend must hash bytes and compare against the signed manifest before showing an outcome.
- This proves stored evidence correspondence only; a worker's claimed success is not ground truth.
- The cross-repository fixture seeds a signed receipt without running a worker or container.
- All future execution tasks require a separate immutable allowlisted catalog, signed scope,
  policy digest, source format binding, isolated runner and independently measured resource limits.

## Unfinished phases

RC23: MFA/OIDC tenant authorization, recovery, scope-policy binding and independent review.
RC24: **pinned educational workload catalog implemented** (fixtures/, apps/api/workloads.py, docs/RC24-WORKLOADS.md, 5 tests); the signed authorization path is execution_authorization.py (RC23). Approved rootless job execution, quota enforcement, network and filesystem isolation still open — execution stays disabled.
RC25: **durable single-use admission with leases, epoch fencing, cancellation and orphan sweep implemented** (apps/api/execution_admission.py, docs/RC25-ADMISSION.md, 6 tests); durable execution in the integrated runtime path still open.
RC26: real local model defense benchmarks with pinned model/dataset and negative evidence.
RC27: **signed tenant checkpoints with rollback/rewrite detection implemented** (apps/api/checkpoints.py, docs/RC25-CHECKPOINTS.md, 6 tests); OSRP full chain, external checkpoint custody and trusted timestamps still open.
RC28: verify all 40 modules/12 engines/8 suites against actual authenticated routes.
RC29: Run and qualify the new Bugython Chromium/Firefox/WebKit matrix, manual WCAG 2.2 AA, host adversity/perf.
RC30: combined SBOM, complete verified checksums, signed reproducible release bundle.

**Release decisions:** no merge; no release; no payout; no external target testing;
no purchases; unqualified Bugython execution stays disabled. A 100/100 score is not justified.

## RC23 reconciliation addendum

The divergent RC14 successor was inspected and reconciled on the integration branch.
It contained a legacy operator-token execution endpoint that bypassed RC22's project-scoped read-only contract.
The endpoint now denies all remote mutations; the original read-only status route and evidence byte checks are
restored. Historical jobs and receipts are retained with explicit assurance limits and same-tenant reads.
J01 remains **blocked safely, not closed**: signed workload approval and containment have not been qualified.
J02/J04/J05/J06/J07/J08/J09/J10 remain open. J03 still requires independent OSRP linkage. J12 requires
fresh matrix results. See [RC23 reconciliation](RC23-RECONCILIATION.md).

## RC23 workload authorization milestone 1

Signed, short-lived educational **preflight** is implemented with immutable fixture,
approved scope/tenant/project, independently configured runtime key/source pin,
distinct sponsor and judge, fresh TOTP, durable revocation and exact request/digest checks.
See [RC23 workload authorization](RC23-WORKLOAD-AUTHORIZATION.md). No actual execution
admission, runner, containment claim or single-use execution consumption is enabled.
J01 remains blocked safely pending RC24 runtime verification/admission and containment.

## RC24 catalog preflight integration

Baseline `738d3770c0b6cba0c4957194ed55933f91f711e65a97357103cd6f9c7f4b421c`:
[CI #51941358746](https://github.com/CodesbyFebin/Bugython/actions/runs/51941358746)
completed 7/7 jobs successfully, including Chromium, Firefox and WebKit.
This establishes automated browser coverage on that baseline (J12), not manual
WCAG conformance or any containment gate.

The RC24 catalog is now the source of truth for new v2 signed preflight
requests and approvals. Local fixture bytes and exact reviewed source and
policy digests are rechecked at every authorization stage. Historical RC23 v1
records remain available, independently signature-verifiable and revocable;
current preflight requires a newly selected pinned workload. No remote mutation
or job claim is enabled. See [the containment acceptance matrix](RC24-WORKLOADS.md#rc24-containment--open-gates).
J01 remains blocked safely; J02/J04/J05/J06/J07 remain open for actual
container execution; none of the rootless resource limits are qualified for
this Bugython workload path.

## RC24 independent qualification — 2026-12-26

- Bugython `738d3770c0b6cba0c4957194ed55933f91f711e65a97357103cd6f9c7f4b421c`:
  [CI 51941358746](https://github.com/CodesbyFebin/Bugython/actions/runs/51941358746)
  passed 7/7 jobs.
- Concurrent successor `16eb7089d80e807c97ea63fc759000c54325fb864a1d8f4a2c894527a4aafcf5`:
  [CI 51942730419](https://github.com/CodesbyFebin/Bugython/actions/runs/51942730419)
  passed 7/7, including SQLite (179 tests), PostgreSQL (168 passed, 11 skipped),
  backup/restore (51 checks) and all three browsers. Retain the v2 preflight, not a second workflow.
- Local catalog verification now bounds bytes and entries, checks opened file type,
  and rejects malformed catalog shape. Tests exercise oversized fixture and invalid JSON shape.
- HackaSandbox PR #17 `2b5656b07c0d5cbb8548f80c95c0735b437731cf`:
  [qualification 51942750158](https://github.com/CodesbyFebin/HackAsandboX/actions/runs/51942750158)
  rootless, recovery and GGUF passed; provenance skipped.
  Actual rootless runner used `node@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202`.
  Log records kernel quotas, network none, read-only root, forced worker death,
  expired-lease cleanup and stale completion rejection. Generic harmless fixture,
  not a Bugython job; signed Bugython policy ceilings differ.
- GGUF single offline smoke case produced “The capital of France is Paris.”
  Deterministic output was recorded at 184.6 tokens/s, one thread.
  Model digest `2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d`.
  This proves local inference availability only, not defensive benchmark quality.
- HackaSandbox `66c344f998c47349c3ed8dc19086af736d5d72a4` adds test-side
  independent hash/signature verification of actual runtime artifacts under the
  test-local public key. [Fresh qualification 51943080592](https://github.com/CodesbyFebin/HackAsandboX/actions/runs/51943080592)
  started; no result assumed here.

Bugython still pins the independently maintained RC22 runtime source; no change to
runtime admission or the legacy denial boundary. No automatic upgrade to the newer
qualification-only commits. The generic runtime checks do not establish integrated
single-use approval, isolation at signed limits, rollback resistance, governed AI
quality, independently retained OSRP checkpoints, comprehensive UI/engine coverage,
combined runtime SBOM or signed release provenance. No FINAL ZIP or 100/100 claim.

## RC24.1 / RC25 / RC27 continued qualification — 2026-12-26

Independent baseline review: Bugython draft PR #3
`2fbd38c54fc937351aaae2e8e01042007f96711b203a2a759206affda8823a8c`,
[CI 51943211294](https://github.com/CodesbyFebin/Bugython/actions/runs/51943211294)
passed all seven jobs, including the browser matrix. HackaSandbox draft PR #17
`66c344f998c47349c3ed8dc19086af736d5d72a4`,
[CI 51943080592](https://github.com/CodesbyFebin/HackAsandboX/actions/runs/51943080592)
passed rootless, recovery and GGUF jobs; provenance skipped. These tests do not
qualify Bugython job admission. Both source histories are preserved.

- Independent Node evidence verifier pinned at HackaSandbox
  `1fcaeb444082cc33632b7782e1eb10d827ba4f89` (qualification code, not an
  authoritative runtime upgrade). It independently verifies actual Bugython-issued
  request and approval Ed25519 signatures, source/catalog bytes, policy ceilings,
  tenant, distinct actors and configured runtime SHA-1 and key fingerprint.
  The Node suite passed 17/17; the real loopback Python-to-Node test passed 11/11.
  Offline evidence status explicitly denies current authorization, admission and
  execution. It cannot see live revocation, independently attest a host or
  consume approvals. J01/J02/J04/J05/J06/J07 remain open for integrated execution.
- SQLite and PostgreSQL restore now cryptographically verify historical v1/v2
  preflight records and recovery-revoke all pending/approved records before
  installing/restoring fresh state; original signed evidence remains intact.
  This defends against stale preflight restoration via supported recovery tools,
  not arbitrary database snapshots or a future execution admission ledger.
- PostgreSQL backup v3 encrypts the separately stored keyring with the backup
  passphrase and authenticates exact file names, sizes and hashes. Historical v2
  restores remain readable and explicitly report their legacy keyring limitation.
  Strict frame-length and authenticated-terminator checks reject malformed backups.
- Fresh local targeted backup tests: 6/6; real SQLite backup/restore checks:
  33/33 including altered signed preflight rejection even with the historical
  receipt override. PostgreSQL server package unavailable locally; actual
  PostgreSQL recovery and fresh three-browser CI require exact-head runner results.
- Machine-readable `docs/feature-inventory.json` reconciles all 40 declared routes,
  four pillars, eight suites, documented API and tests with the actual App switch
  and OpenAPI path declarations. It is a static inventory, not qualification of
  each control, 12 engines or functional preservation. Historical status reports
  are retained; earlier scores and “wired” labels are not new acceptance points.

Open external and integrated gates: atomic online consumption, independently
attested real rootless runtime at the exact approved limits, integrated crash and
fencing, real governed defensive-model quality, independently held OSRP checkpoints
and timestamps, complete functional coverage and localization, independent security
and accessibility assessment, performance qualification, combined validated SBOM,
signed reproducible provenance and verified complete distribution.

NO execution enabled, no merge, deployment or release, no hosting purchases.
No FINAL distribution and no 100/100 claim.

Concurrent successor `ceae3232af581714b15c40f360dbd47bf85778e29833003608f5cdb20ed97037`
was independently reconstructed (exact Git tree
`907005450542e04e880709626e79796593776be7270af8b18724bf6fee02b4e0`)
before applying these changes. Its provenance scripts, tests and signed historical
manifest are preserved. The embedded-key manifest is not independent signer custody,
and specifically does not attest this newer source tree. Re-signing and release
packaging are not performed or represented as completed.

Packaging input was further hardened to use indexed files for Git checkouts,
excluding untracked secrets/runtime state and previous generated archive
outputs. Actual repeated-build, fixture extraction and provenance tests passed
7/7 locally, including self-inclusion and untracked-secret regression cases.
This is source-archive tooling, not a signed release or proof of clean build
environment, complete combined SBOM, signer custody or runtime qualification.

## RC24.3 / RC29 / RC30 source hardening (2026-12-27)

- Exact input head `98153dabad1b006df52d5aef1b1c1fc682a4fcaa91a69ed9bd6304f248f9412b`,
  prior CI [52095949465](https://github.com/CodesbyFebin/Bugython/actions/runs/52095949465) successful.
- Admission defects reproduced on an extracted baseline; five new regressions
  fail there and pass after fail-closed authorization, expiry and idempotency
  hardening. Separate database connections exercise actual concurrency.
- RC29: deterministic source SBOM now inventories every component and graph
  edge of the *frozen*, manifest-verified upstream BOM, as well as pinned Python
  requirements and npm lockfile dependencies. Both official schema versions
  are validated and missing validation is an error. This is not a deployed
  container/OS/model inventory or a vulnerability assessment.
- RC30: archive builder and offline verifier reject unsafe, credential/runtime
  and ambiguous case/Unicode paths. Extracted-tree packaging will exclude
  local databases and credentials; tracked sensitive paths fail closed.
- Existing signed provenance in the repository is historical; a new archive
  needs a matching manifest signed after source selection. Embedded or locally
  pinned test keys do not qualify independent production signer custody.
- Unclosed gates: runtime host/evidence linkage, real multi-model defensive
  evaluation, independent checkpoint custody, complete functional feature
  and human accessibility review, independent assessment, deployed-artifact
  SBOM and external signing. No FINAL or 100/100 claim; no execution enabled.

## RC31 additive reconciliation (not release-qualified)

See [RC31 reconciliation](RC31-RECONCILIATION.md). Existing J01–J12 statuses are not upgraded by source additions or local-only testing. Integrated execution remains disabled.
