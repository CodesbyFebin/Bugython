# RC24 — Immutable educational workload catalog

**Status: catalog implemented and pinned; execution still disabled.**

`apps/api/workloads_catalog.json` (schema `bugython.workloads.v1`) lists the only
workloads Bugython may ask a runtime to run. Each entry is a harmless fixture from
`fixtures/`:

| Field | Meaning |
| --- | --- |
| `id`, `name`, `description` | what the exercise is |
| `path`, `files[]` | every fixture file with its SHA-256 |
| `source_digest` | SHA-256 over the sorted `{path, sha256}` list — exact source identity |
| `capabilities` | the maximum the workload allows (`read`, `test`, `local-security-check`) |
| `budget_seconds` | the maximum budget the workload allows |
| `network` | always `deny` |

The catalog digest is pinned in `apps/api/workloads_pin.py`. `workloads.catalog()`
recomputes it and refuses a catalog that differs — edit the catalog or a fixture
without re-pinning and `GET /workloads` answers 400.

Fixtures shipped: `xss-reflected`, `idor-invoice`, `jwt-alg-confusion`.

```sh
python3 scripts/gen_workload_catalog.py     # regenerate after changing a fixture
GET /workloads                              # list (any signed-in user), execution_enabled: false
```

## Where authorization lives

The signed request → judge approval → validate → revoke workflow for a workload is
`apps/api/execution_authorization.py` (RC23, `docs/RC23-WORKLOAD-AUTHORIZATION.md`).
This module is the catalog only — there is deliberately one governance path, not two.

## Still open

- No runtime consumes the catalog: `POST /exec/jobs` stays 403 and
  `execution_enabled` is false everywhere (the RC23 boundary).
- Rootless container isolation, quotas, network and filesystem boundaries, host
  attestation and artifact bytes from a real workload are RC24 work that needs the
  HackaSandbox runtime on a container host.
