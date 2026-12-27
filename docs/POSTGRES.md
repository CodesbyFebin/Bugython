# PostgreSQL support

The store runs on PostgreSQL when `BUGYTHON_DB` is a URL instead of a file path:

```bash
export BUGYTHON_KEY_PASS='choose-a-passphrase'
export BUGYTHON_DB='postgresql://user:pass@host:5432/bugython'
python3 apps/api/server.py
```

The schema is created on start from `database/migrations/postgres/001_schema.sql`
(idempotent `CREATE TABLE IF NOT EXISTS`, all 41 tables: core + the three module
packs, with foreign keys, the `amount_inr >= 0` check, unique constraints and
indexes on the hot lookups). SQLite stays the default and is unchanged.

## How the adapter works — `apps/api/pgdb.py`

The store code was written for sqlite3. `pgdb.py` wraps a psycopg connection and
translates exactly the sqlite idioms it used, so every module (core and all 40
module workflows) runs unchanged:

| sqlite idiom | PostgreSQL translation |
| --- | --- |
| `?` placeholders | `%s` (literal `?` inside quoted strings left alone) |
| `INSERT OR IGNORE` | `INSERT ... ON CONFLICT DO NOTHING` |
| `INSERT OR REPLACE` (authorizations) | `ON CONFLICT (challenge_id) DO UPDATE SET receipt = EXCLUDED.receipt` |
| `cursor.lastrowid` | `INSERT ... RETURNING id` for serial-id tables |
| `BEGIN IMMEDIATE` | no-op (PostgreSQL transactions start implicitly) |
| `json_extract(receipt,'$.payload.type')` | `(receipt::jsonb)->'payload'->>'type'` |
| `PRAGMA user_version` | answers 3 (the same logical schema version) |
| `sqlite3.Row` | a Row that supports `r["col"]`, `r[0]` and `dict(r)` |

## Concurrency

SQLite serialises writers with a database-wide write lock (`BEGIN IMMEDIATE`).
PostgreSQL needs explicit row locks, so the read-modify-write paths take them:

- `_decide` locks the submission row (`SELECT ... FOR UPDATE`) **and** the
  challenge row (the pool the reward is paid from) — two concurrent decisions on
  different submissions of the same challenge serialise on the challenge row;
- `stage` locks the submission row; `approve` locks the challenge row;
- `emit` locks the tenant's last event row (`ORDER BY seq DESC LIMIT 1 FOR UPDATE`)
  so the per-tenant event chain stays linear.

`test_security.test_n12_concurrent_pool` (two threads, two connections, same pool)
passes on PostgreSQL: exactly one decision wins.

## Tests

`tests/pg_suite.py` starts a bundled PostgreSQL 16.2 (pip package `pgserver`, no
system install needed), points every `app.Store(...)` at it, resets the schema per
test, and runs the whole `apps/api` suite:

```
python3 tests/pg_suite.py
→ PostgreSQL: postgresql://postgres:@/postgres?host=/tmp/bb-pgdata
→ Exact test counts and skipped IDs are emitted by the runner
```

The previously verified exact-head CI on `ba2600a` ran 233 tests on
both backends (233 SQLite passes, 221 PostgreSQL passes and 12 skips).
This RC30.1 review moved the backend-independent database-name validation
out of the SQLite setup, so it must now run on PostgreSQL too. The runner
rejects any skip outside the explicit 11-test SQLite-only inventory.

| SQLite-only tests | Count | PostgreSQL coverage |
| --- | ---: | --- |
| `test_backup.Recovery` | 5 | Encrypted pg_dump round-trip, checkpoints, stale/tampered refusal and rollback |
| `test_backup_enc.Encrypted` | 4 | Encrypted dump and keyring, wrong passphrase, truncated input, overwrite refusal |
| `test_recovery_i.Interrupted` | 2 | Multi-tenant checkpoints and PostgreSQL backend termination; SQLite rename protocol is file-specific |

The hosted recovery and backup drills now require pgserver explicitly;
a missing dependency or a broken import inside either scenario fails CI.
The earlier 12-check crash report omitted PostgreSQL because the SQLite job
had not installed pgserver. Neither a skipped backend nor a successful
local test is a substitute for the complete hosted drill.

## Limits (honest)

- One connection per process; no connection pool.
- Backup/restore and crash-recovery drills use ephemeral test databases, not production disaster-recovery infrastructure.
- One schema file, no migration ladder on the PostgreSQL side (the sqlite
  `user_version` migrations stay sqlite-only).
- The bundled `pgserver` binaries are for tests; production needs a normal
  PostgreSQL server (the adapter uses plain psycopg3).
