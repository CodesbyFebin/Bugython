# RC25 — Durable execution admission (single-use, leased, fenced)

A signed preflight approval (`execution_authorization.py`) is a permission, not a job.
`apps/api/execution_admission.py` turns one approval into **at most one admission** and
gives it a lease a worker must hold.

| Endpoint | Who | What |
| --- | --- | --- |
| `POST /execution-admission/admit` `{approval_id, receipt_sha256, idempotency_key}` | tenant staff | re-validates the approval, consumes it once, returns `{id, lease_token, lease_epoch, lease_expires}` |
| `POST /execution-admission/<id>/renew` `{lease_token}` | lease holder | extends the lease (capped) |
| `POST /execution-admission/<id>/complete` `{lease_token, outcome}` | lease holder | `succeeded` / `failed` |
| `POST /execution-admission/<id>/cancel` | tenant staff | cancels |
| `POST /execution-admission/<id>/reclaim` | tenant staff | re-leases an expired admission, epoch + 1 |
| `POST /execution-admission/sweep` | any | expires every lease past its time |
| `GET /execution-admission[/<id>]` | tenant | list / read |

## Guarantees

- **Single use** — `approval_id` is UNIQUE: a second admit of the same approval is refused
  (`this approval has already been admitted`).
- **Idempotent** — the same `idempotency_key` returns the same admission *and the same
  lease token* (`replayed: true`); a key from another tenant is refused.
- **Fenced** — every lease carries an epoch. `reclaim` bumps the epoch and issues a new
  token; the old worker's token is rejected on complete/renew.
- **Expiring** — a lease past `lease_expires` cannot complete; the sweep (run lazily on
  every call) marks it `expired`; `reclaim` can then hand it to a new worker.
- **Atomic** — every transition runs in one `BEGIN IMMEDIATE` transaction; a crash leaves
  either the old or the new state, never a half state.
- **Still no execution** — `execution_enabled` is false everywhere and `POST /exec/jobs`
  stays 403. The admission is the record a future runtime will have to present.

## What is still open

End-to-end durable execution (a worker that actually consumes the lease on rootless
infrastructure), rollback-safe authorization, and recovery tests against the HackaSandbox
runtime — RC24 containment and the rest of RC25.

## RC24.3 hardening update (2026-12-27)

The approved workload remains an authorization-only record: `execution_enabled`
stays false and downstream execution is not enabled. Admission now validates
the signed approval in the same database transaction as single-use consumption.
Idempotency binds the exact approval and receipt and never returns a cancelled,
completed or expired lease. Renewal and reclaim are bounded by signed approval
expiry; revoked, expired or changed policy/runtime approvals cannot be reused.
Lease transitions lock approval then admission in PostgreSQL and use SQLite
write transactions; concurrent tests use four independent connections.

Five regression cases reproduced on the previous head and passed after the fix:
wrong-approval idempotency replay, terminal token replay, revoked reclaim,
renewal beyond signed expiry, and changed runtime pin. The admission suite
passed 15/15 with SQLite and 15/15 with real PostgreSQL 16.2 in isolated
loopback tests. No claim is made about integrated runtime containment or
independent signer custody.
