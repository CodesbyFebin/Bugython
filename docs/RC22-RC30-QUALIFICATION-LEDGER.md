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
| J02 | SHA-256 Bugython vs SHA-1 HackaSandbox source identity | Both IDs remain immutable and distinct. No unsafe conversion or arbitrary command mapping. | Open |
| J03 | Artifact-byte verification | Read-only project-bound evidence endpoint; Bugython verifies independent Ed25519 pin, manifest digest, exact UTF-8 artifact sizes/bytes and hashes; all errors fail closed. | Partial; fresh CI and full OSRP linkage required |
| J04 | Host isolation attestation | Prior upstream CI tests rootless boundary, but Bugython has no host-bound independently verified attestation. | Open |
| J05 | Worker outcome independence | UI explicitly says `Worker-reported`; bytes do not certify runtime claims. | Open |
| J06 | Tenant-project mapping cardinality | One tenant/project per installation. | Open |
| J07 | Actual educational container jobs | No Bugython jobs execute; generic worker explicitly rejects Bugython prefix. | Open |
| J08 | Combined CycloneDX SBOM | Existing separate inventories retained; no new combined fully validated SBOM. | Open |
| J09 | Signed reproducible provenance | Existing unsigned preview retained; external signer custody not established. | Open |
| J10 | HTML reference corrupted | Existing functional green-accent UI retained; exact reference implementation unavailable. | Open |
| J11 | Legacy report branded 3.1 | Historic 3.1 report retained as historical evidence, not mislabelled 4.0 results. | Open |
| J12 | Bugython Firefox/WebKit | Upstream passed three browsers independently. Bugython SPA CI now defines a Chromium/Firefox/WebKit matrix, but no fresh passing matrix run has been observed on this head. | Open |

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
RC25: durable queue, fencing, cancellation and recovery in the integrated execution path.
RC26: real local model defense benchmarks with pinned model/dataset and negative evidence.
RC27: OSRP full chain, independent external checkpoints and trusted timestamps.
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
