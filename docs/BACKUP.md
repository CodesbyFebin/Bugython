# Backup and restore

`apps/api/backup.py` backs up the database **and** the encrypted keyring and
restores both into a fresh location.

## SQLite — one encrypted file

```bash
export BUGYTHON_BACKUP_PASS='at least 12 characters'
python3 apps/api/server.py backup /path/to/backup.bbk
python3 apps/api/backup.py backup /path/to/backup.bbk
python3 apps/api/backup.py restore /path/to/backup.bbk sp@x.io 12 <head-sha256>
```

- A consistent snapshot is taken with the sqlite3 backup API while the server runs.
- The snapshot and the keyring (its private keys are already PKCS8-encrypted with
  `BUGYTHON_KEY_PASS`) are streamed through **AES-256-GCM in 1 MiB chunks**;
  the key comes from **scrypt** (n=2^15) over `BUGYTHON_BACKUP_PASS`
  (minimum 12 characters). Every chunk has its own nonce and an AAD that binds
  its index, so a reordered or truncated file fails.
- The file is written to `.tmp` (0600, fsynced) and renamed — a crash mid-backup
  never leaves a partial file at the destination; it refuses to overwrite an
  existing one.
- Format: `BBBK2 | salt(16) | chunk*` — each chunk `nonce(12) | len(4) | ciphertext`.
  The original single-blob format `BBBK1` is still restorable.

## What restore verifies before anything is installed

1. passphrase, decryption, chunk order and the end marker;
2. `PRAGMA integrity_check` and `PRAGMA foreign_key_check`;
3. **every tenant's event chain** against every key in the keyring (revoked keys
   still prove old bytes);
4. **a checkpoint for every tenant in the backup** — a tenant without one fails
   the restore (`no checkpoint for: …`); several checkpoints can be passed;
5. **every historical receipt** (submissions + decisions) — an unverified one
   blocks the restore unless `allow_unverified=True` (G02);
6. only then the database and keyring are installed; a failure between the two
   renames rolls the first one back (G03);
7. restored sessions are deleted — old logins do not come back.

## Crash-safe install

`restore_sqlite` takes the keyring lock, first finishes or undoes an earlier
interrupted restore (`_recover`), then writes a `db.sqlite.restoring` marker
before the two renames and removes it after. If the process dies between the
renames, the next `app.Store(db)` raises `interrupted restore: run the restore
again`, and re-running the restore completes it. Decrypted snapshots live in a
`.bbrestore-*` temp directory that `_recover` removes.

## G-series findings from the backup review

| ID | Finding | State |
| --- | --- | --- |
| G01 | checkpoint validation optional | **fixed** — `require_checkpoint=True` by default |
| G02 | unverified receipts do not block | **fixed** — restore raises (`allow_unverified=True` overrides and the report counts them) |
| G03 | db + keyring install not atomic | **fixed** — staged then renamed; a failure rolls back |
| G04 | one checkpoint per restore | **fixed** — a list of `(tenant, count, head)` or a dict |
| G05 | backup read entirely into memory | **fixed** — chunked streaming, 1 MiB chunks |
| G06 | commit ids not verified against repositories | **accepted** — no repository integration |
| G07 | retests are human attestation | **accepted** — documented |
| G08 | overflow did not fail the browser test | **fixed** — `tests/e2e_spa.py` exits 1 on overflow |
| G09 | Chromium only | **open** — needs system libs for Firefox/WebKit |
| G10 | modified tracked files | **resolved** — `git status` clean |

## I-series findings (RC11)

| ID | Finding | Fix |
| --- | --- | --- |
| I01 | PostgreSQL restore accepted a missing checkpoint | `restore_postgres` requires `expect` (`require_checkpoint=True`) |
| I02 | PostgreSQL restore did not install the archived keyring | `restore_postgres(..., key_base=...)` installs `key_base + ".ring"` (refuses an existing one, 0600) |
| I03 | SQLite recovery not crash-safe across the renames | `.restoring` marker + `_recover()` + `interrupted restore` guard in `Store.__init__` |
| I04 | checkpoints did not cover every tenant | every tenant in the backup needs one, else `no checkpoint for: <tenant>` |
| I05 | plaintext PostgreSQL dumps in temp files | `pg_dump` is piped into the encryptor; `pg_restore` reads the decrypted stream from stdin — no dump file is ever written in the clear |
| I06 | contradictory backup documentation | this file |
| I07 | outdated CI test counts | `docs/CI.md`, README, STATUS updated to the measured counts |
| I08 | lost executable permissions | every shebang script is `chmod +x` (git mode tracked) |
| I09 | unbounded event-chain verification memory | `app.verify_events_iter()` + `Store.iter_events()`; `GET /events?limit=N` |
| I10 | incomplete Git ancestry | original history `30f8938…fcba78a` grafted as the parent of the first commit (`git log` shows all 12 commits) |

## PostgreSQL

`backup_postgres(url, key_base, out_dir, pw)` → encrypted `db.dump.enc` (piped
`pg_dump -Fc`) + independently encrypted `keyring.enc` + HMAC-authenticated manifest (v3).
Historical v2 backups can still be restored, but their separate plaintext keyring
was not protected by the backup passphrase. Protect those archives, migrate to
v3, and assess signing-key rotation if previous access is uncertain.

`restore_postgres(url, backup_dir, new_db, pw, expect, key_base=...)` → creates a
fresh database, streams the decrypted dump into `pg_restore`, verifies the
chains, checkpoints and receipts, installs the keyring at `key_base + ".ring"`;
on any failure it drops the database it created.

## Tests

`tests/backup_restore.py` — 51 checks (SQLite + PostgreSQL) including I01, I02.
`apps/api/test_recovery_i.py` — the I-series recovery tests (every tenant needs a
checkpoint; killed between the renames → `interrupted restore`, then re-run
recovers). `apps/api/test_backup.py` — the review's four recovery tests.
`tests/crash_recovery.py` — SIGKILL drills (transaction, backup, PG backend,
server restart).
