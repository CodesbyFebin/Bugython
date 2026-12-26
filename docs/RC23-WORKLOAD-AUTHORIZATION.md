# RC23 authorization-to-execution milestone 1 — signed preflight

This milestone implements an actual durable, authenticated governance workflow. It does **not**
admit or execute workloads. The existing Bugython and HackaSandbox denial boundaries remain intact. The HTTP server itself
rejects every legacy /exec POST except local historical signature verification; it does not dispatch
remote mutations, even when an operator credential is configured.

## Configuration and workflow

1. Configure the existing administrator-managed tenant/project mapping, independent Ed25519 runtime
   public-key file and matching project name (`BUGYTHON_SANDBOX_TENANT`, `BUGYTHON_SANDBOX_PROJECT`,
   `BUGYTHON_SANDBOX_PUBLIC_KEY`). A pin is not live runtime identity or isolation attestation.
2. Create a challenge for the reserved, non-routable educational scope `rc23-fixture.invalid`.
   Propose it through ScopeGuard and have the authorized administrator approve it. A legacy generic
   challenge receipt without the explicit policy is insufficient.
3. A verified tenant sponsor with active MFA reviews the fixed catalog, then submits its exact digest,
   challenge ID and fresh TOTP to `POST /execution-authorization/request`.
4. A different verified judge in the same tenant reviews the exact signed request and submits its
   ID, digest and fresh TOTP to `POST /execution-authorization/approve`. Request replay is denied.
5. `POST /execution-authorization/validate` checks the two signatures, role/tenant separation,
   current scope and challenge authorization, runtime key/source pin, catalog and policy digests,
   expiry and durable revocation state. The response ALWAYS states `executionEnabled: false`.
6. `POST /execution-authorization/revoke` revokes a tenant's pending/approved local record.

The Execution Center has real authenticated controls for this workflow. Sponsor requests and judge
decisions are persisted in SQLite/PostgreSQL. The request expires within ten minutes; the resulting
approval expires within five minutes or at the challenge deadline, whichever comes first. TOTP
steps are consumed atomically with the request/approval using the existing MFA row and transaction.
The signed approval is bound to the signed request, immutable built-in fixture hash, approved
policy digest, identity, tenant/project, scope, current signed challenge receipt and independent
key fingerprint. No caller-supplied commands, repository, target, URL, prompt or capabilities are accepted.

The two detached Ed25519 receipts use the existing OSRP signing primitives and keyring; they are
not execution receipts and do not alter the historical tenant-event schema. The local approval
validation is not a substitute for an independently checkpointed event log or runtime validation.

## RC24 mandatory gates

- Independent runtime source/key qualification and cross-repository signed envelope verification.
- Actual rootless container resource, network and filesystem containment for harmless fixture only.
- Durable atomic single-use authorization admission, cancellation, lease fencing, and recovery;
  recheck current authorization at admission. Restore/rollback must not resurrect used grants.
- Actual independently measured artifact evidence; no assertion of execution from preflight.
- No operator token, arbitrary targets, user-defined programs or unqualified execution paths.

No deployment, external workload, release, or production enablement is authorized by this change.

## RC24 successor

RC23 v1 hash-only approvals are preserved as historical signed records. New
preflight requests use the pinned RC24 workload catalog, exact source digest
and reviewed policy digest; see [RC24 workload catalog and preflight](RC24-WORKLOADS.md).
The new v2 envelopes must not be interpreted as execution credentials.
