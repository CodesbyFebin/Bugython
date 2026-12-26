# RC24 — Immutable educational catalog and signed preflight

**Status: catalog and authorization preflight are wired; execution stays disabled.**

The canonical catalog is `apps/api/workloads_catalog.json` (schema
`bugython.workloads.v1`). It contains three local educational fixtures
(`idor-invoice`, `jwt-alg-confusion`, `xss-reflected`) under `fixtures/`.
Each entry pins its entire list of source file paths and SHA-256 digests,
the aggregate source digest, maximum capabilities, budget and deny-network
policy. The catalog itself is pinned by `apps/api/workloads_pin.py`.

The API rehashes the actual regular-file trees before exposing the catalog or
creating, approving or validating preflight records. Changed, missing, additional
or symlinked fixture files and changed catalog contents fail closed. This is
a local source check, not an attestation of the bytes a remote runtime will load.
The Dockerfile now includes the fixtures in the API image.

## Governance contract

1. `GET /workloads` (authenticated) returns the verified catalog digest and
   workload summaries; `GET /execution-authorization` (tenant staff) returns
   the full reviewed catalog, reserved challenge scope, per-workload requested
   policies and policy digests, and the existing runtime key/source pin.
2. The sponsor chooses one pinned local workload in the Execution Center,
   reviews its source and requested limits, selects an approved challenge and
   provides fresh MFA. The exact POST body to
   `/execution-authorization/request` is:
   - `challenge_id`
   - `workload_id`
   - `catalog_sha256`
   - `source_digest`
   - `execution_policy_sha256`
   - `mfa_code`

   No caller-supplied source bytes, paths, commands, prompts, repository,
   targets, or policy overrides are accepted.
3. The backend resolves the workload and policy independently, verifies actual
   fixture bytes, approved challenge/scope and runtime pin, and signs a
   `bugython.workload-request.v2` receipt. The binding contains the full
   catalog entry, catalog and source digests, requested limits and their
   digest, and existing tenant/scope/runtime information.
4. The same-tenant independent judge reviews the exact signed request with
   fresh MFA. Approval rechecks every binding before signing
   `bugython.workload-approval.v2`. Validation repeats the checks; expiry,
   revocation or any source/policy/runtime change invalidates current preflight.
   All these responses explicitly disable execution.
5. Existing RC23 v1 receipts remain unchanged and verifiable as historical
   signed records; they can be viewed and revoked, but cannot be treated as
   current RC24 approvals. Request a new v2 preflight with a selected workload.

The source pin may be regenerated only as part of a reviewed source change:
`python3 scripts/gen_workload_catalog.py`. OpenAPI and both SDKs describe the
new required request fields; old request bodies fail closed.

## RC24 containment — open gates

The pinned runtime is HackaSandbox RC22 at `144c9b5bb22e0ed04205dcc1abf7fc2e72048f8e`.
Its generic worker already excludes `bugython-*` projects, and upstream
rootless qualification exercises a different, generic coding test project.
Those checks do NOT establish that an approved Bugython workload can be admitted
or contained. Bugython uses SHA-256 Git objects while the generic worker takes
a SHA-1 Git commit and archives a repository; the local fixture tree digest
must be treated as its own identity, never converted or forwarded as a commit.

| Release gate | Evidence required before enablement |
| --- | --- |
| Independent admission | Verify Bugython's trusted request and approval signatures, current tenant/project, exact catalog/source/policy/runtime identities, freshness/revocation and atomic single-use consumption on the receiving side. Generic worker denial remains. |
| Immutable stage and fixed runner | Match every staged fixture byte against the independently pinned signed manifest, reject changed/extra files and unsafe archive entries, pin the runner image by digest, use only approved fixed harmless fixtures and no arbitrary commands or targets. |
| Host boundary | Demonstrate genuine rootless execution with cgroup v2 delegation, non-root identity, no privileged/device/host-secret mounts, no capabilities and no-new-privileges; fail if readiness cannot be established. |
| Network and filesystem | Test denied external/host/DNS access and isolation of other tenants, read-only root/source, narrowly bounded temporary storage and no host write/exposure. |
| Resource limits | Measure enforcement of the signed ceilings, including 64 MiB memory, eight processes, 2 CPU-seconds, 10 wall-seconds, 4096 output bytes and bounded disk. The generic runner's 256 MiB, 64 PIDs, one CPU and 150 KB output do not establish enforcement of these limits. |
| Lifecycle | Prove cancellation, deadline, output cap, orphan cleanup, lease fencing, replay denial, restart and backup/restore without resurrecting consumed authorizations. |
| Independent evidence | Bind host/runner/runtime identity, measured limits, policy and exact staged bytes to receipts, independently verify output bytes and distinguish claimed outcomes from independently verified facts. |

No real container workload was run by this preflight change. No remote mutation,
operator token, execution credential, target scanning or dispatch route is added.
`POST /exec/jobs` remains denied. Docker-host and independent assessment gates
are explicitly unqualified even when the control-plane CI is green.
