# HackaSandbox integration — RC23 safety boundary

**Current contract: read-only.** The historical integration description below is retained for history,
not as a supported deployment instruction. Do not configure a HackaSandbox operator token for Bugython.
The current configuration is in `.env.example`. Legacy create, approve, export and cancel endpoints deny
all requests until independently qualified authorization and isolation exist. Historical job/receipt rows
are retained; their historical verification flags cannot establish trusted runtime identity or artifact bytes.
See `RC22-RC30-QUALIFICATION-LEDGER.md` and `RC23-RECONCILIATION.md`.

---

# Bugython × HackaSandbox

**Bugython** is the governance and verification layer (authorization, policy, OSRP
receipts). **HackaSandbox Sovereign OS** is the execution and isolation layer
(leases, network-deny workspaces, signed execution evidence). They stay two
independent repositories; the contract between them is the HackaSandbox
Sovereign API, schema `hackasandbox.sovereign.v1`.

```
Bugython  (apps/api/hacksandbox.py)            HackaSandbox (sovereign/server.mjs)
  GET  /exec/runtime      ─────────────────▶  GET  /health, /v1/status
  POST /exec/jobs         ─────────────────▶  POST /v1/tasks
  GET  /exec/jobs/<id>    ─────────────────▶  GET  /v1/tasks/<id>
  POST /exec/jobs/<id>/cancel             ──▶  POST /v1/tasks/<id>/cancel
  POST /exec/jobs/<id>/approve            ──▶  POST /v1/tasks/<id>/approve
  POST /exec/jobs/<id>/export             ──▶  POST /v1/tasks/<id>/export
```

## Configuration

| Variable | Meaning |
| --- | --- |
| `BUGYTHON_HSX_URL` | HackaSandbox control URL, default `http://127.0.0.1:8788` |
| `BUGYTHON_HSX_TOKEN` | HackaSandbox **operator** token (32+ chars). Without it the whole integration answers 503 |
| `BUGYTHON_HSX_TIMEOUT` | request timeout in seconds, default 10 |

Start HackaSandbox (Node ≥ 22.5, for `node:sqlite`):

```sh
SOVEREIGN_OPERATOR_TOKEN=$(openssl rand -hex 24) \
SOVEREIGN_WORKER_TOKEN=$(openssl rand -hex 24) \
SOVEREIGN_DATA=./sovereign/data SOVEREIGN_PORT=8788 \
node sovereign/server.mjs
```

## What Bugython does before a job exists

1. The caller must be staff (sponsor/judge/admin) of the challenge's tenant.
2. The challenge must have a **valid authorization receipt** (`store.authorized`) —
   otherwise 403 and nothing is sent to HackaSandbox.
3. The request is validated: `repository` owner/repo, `commit` a full 40-hex SHA,
   1–4 distinct capabilities, `budgetSeconds` 1–3600, module in
   coding/business/security. `network` is always `deny`.
4. The authorization statement handed to HackaSandbox quotes Bugython's
   authorization receipt digest, so the execution is bound to that scope.

## Evidence binding (OSRP)

On export, Bugython:

1. calls `POST /v1/tasks/<id>/export` (needs the judge's approval nonce),
2. verifies the HackaSandbox receipt: `manifestDigest == sha256(canonical(manifest))`
   and the Ed25519 signature against the **pinned** runtime public key,
3. re-hashes every exported artifact and compares it with the signed manifest,
4. builds and signs an OSRP **execution receipt** that binds:

| Field | Meaning |
| --- | --- |
| `tenant`, `challenge` | who and under which challenge |
| `authorization_sha256` | digest of the Bugython authorization receipt |
| `policy_digest` | sha256 of `{module, capabilities, network, budgetSeconds, execution}` |
| `runtime` | HackaSandbox name, schema, URL and public-key fingerprint |
| `task_id`, `commit`, `outcome` | the job |
| `artifacts` | name, bytes, sha256 per artifact |
| `hsx_manifest` + `hsx_manifest_digest` + `hsx_signature` | the original HackaSandbox evidence |
| `recorded_at` | time of export |

`POST /exec/jobs/<id>/verify` re-checks both signatures and the digests.
A receipt that does not verify is never stored as verified.

## Fail closed

- no `BUGYTHON_HSX_TOKEN` → `/exec/runtime` says `configured: false`, job creation 503;
- HackaSandbox unreachable → 503, nothing queued;
- runtime public key changed since it was pinned → `identity_error`, export refused;
- no valid authorization receipt → 403, no task created.

## Qualification (this repository)

`tests/hsx_integration.py` starts the **real** HackaSandbox control service
(`sovereign/server.mjs`, Node 24) and the real Bugython API, then runs 27 checks:
discovery, pinned identity, authorization refusal, validation, tenant isolation,
worker claim → heartbeat → finish with artifacts, judge approval, export,
OSRP receipt verification, tamper detection, cancellation, runtime unreachable,
unconfigured, and crash recovery (HackaSandbox killed and restarted on the same
data directory).

Run it:

```sh
BUGYTHON_NODE24=/path/to/node24 HACKASANDBOX_DIR=/path/to/HackAsandboX python3 tests/hsx_integration.py
```

It skips cleanly (exit 0) when either is missing.

## Not qualified here

- The **rootless container worker** (Docker) is not available in this sandbox; the
  qualification used HackaSandbox's offline repository-test worker.
- HackaSandbox's own Node test suite was not re-run in this environment.
- No zkVM proof (`zkProof: not_generated` in the manifest), no RFC 3161 timestamp.
- The SPA execution center covers the API above; HackaSandbox's own builder/console
  stay in its repository.
