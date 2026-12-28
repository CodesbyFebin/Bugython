# Sovereign deployment — self-hosted and air-gapped (prompt 13)

Everything here runs from the source tree; nothing calls out to a hosted service.

## 1. Install (one command)

```sh
bash scripts/install.sh              # venv + requirements + SPA build + first-run check
bash scripts/install.sh --offline    # same, installing from runtime/wheelhouse
```

The installer never starts a server, never writes a key file into the tree and never touches
an existing database.

## 2. Configure

| Variable | Purpose |
| --- | --- |
| `BUGYTHON_KEY_PASS` | required passphrase that unlocks the Ed25519 keyring and the vault key (scrypt) |
| `BUGYTHON_DB` | SQLite path (default) or `postgresql://user:pass@host:5432/db` |
| `BUGYTHON_REGION` | data-residency label, e.g. `in` — reported by `GET /deployment` |
| `BUGYTHON_GIT_ROOT` | directory for AgentGit bare repositories (default `apps/api/git-data`) |
| `HOST` | bind address (default `127.0.0.1`; exposing it requires `BUGYTHON_KEY_PASS`) |

**India data residency.** `BUGYTHON_REGION=in` is a declaration shown by `GET /deployment`; the
actual residency is enforced by where the host, the database file and the Git root live. Keep
the SQLite file (or the PostgreSQL server), `BUGYTHON_GIT_ROOT` and any backups inside the
region. Nothing in the application sends data to another region.

## 3. Start

```sh
bash scripts/start.sh        # builds the SPA if needed, then serves on 127.0.0.1:8787
```

`GET /deployment` (signed in) returns region, storage engine, execution state and version.
Integrated execution stays disabled (`execution_enabled: false`).

## 4. Offline verification

The verifier is open and needs no network:

```sh
python3 apps/verifier/osrp/cli.py verify receipt.json          # one receipt
python3 scripts/verify_release_archive.py --integrity-only release/<archive>.zip
python3 scripts/provenance.py verify release/provenance.signed.json
```

## 5. Backup and restore with receipt-chain verification

`apps/api/backup.py` encrypts the database and verifies every tenant's event chain, the
checkpoint and the keyring before a restore is accepted:

```sh
python3 apps/api/server.py backup  <dir>                 # encrypted backup
python3 -m unittest tests/backup_restore.py              # the drill (SQLite)
python3 tests/pg_suite.py                                # PostgreSQL run
```

`backup.check(db, ring, expect)` re-walks every chain (`app.verify_events`), compares the
supplied checkpoints and refuses an unverified restore unless explicitly allowed.
Git storage is covered by `scripts/git_storage_backup.py`.

## 6. Release checks

| Check | Command |
| --- | --- |
| Source SBOM (CycloneDX) | `python3 scripts/gen_sbom.py` → `docs/sbom.cdx.json` |
| Signed provenance | `python3 scripts/provenance.py make` / `verify` |
| Deterministic archive | `python3 scripts/build_release.py --name <name>.zip` |
| Archive verifier | `python3 scripts/verify_release_archive.py --integrity-only <zip>` |
| Offline runtime candidate | `python3 scripts/runtime_bundle.py build bugython <zip> <wheelhouse>` |

## 7. Hardening checklist

- [ ] `BUGYTHON_KEY_PASS` set, key file and database outside the source tree, file mode 0600
- [ ] `HOST=127.0.0.1` behind a TLS reverse proxy (the app speaks plain HTTP)
- [ ] PostgreSQL with `BUGYTHON_DB=postgresql://…`; schema applies on startup
- [ ] backups taken and a restore drill run (`tests/backup_restore.py`, `tests/pg_suite.py`)
- [ ] `BUGYTHON_GIT_ROOT` on a persistent volume, included in backups
- [ ] rate limits and MFA/OIDC configured (`/mfa`, `/oidc/login`)
- [ ] release archive verified with a separately obtained public key

## 8. Not claimed

No single-binary package, no Kubernetes manifests, no signed installer, no external
timestamp authority, no independent signer custody. The verifier and the archive scripts are
the trust path; the host and database controls are the operator's.
