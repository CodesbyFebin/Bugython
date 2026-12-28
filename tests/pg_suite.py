#!/usr/bin/env python3
"""Run the whole apps/api test suite against a real PostgreSQL server.

Starts a bundled PostgreSQL 16 (pip package `pgserver`), then points every
`app.Store(...)` call at it. Each new store path (i.e. each test) gets a fresh
schema. Usage: python3 tests/pg_suite.py
"""
import os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "apps", "api"))
os.environ.setdefault("BUGYTHON_KEY_PASS", "pg-test-pass")

import pgserver  # bundled PostgreSQL binaries

import tempfile
# fresh data dir per run: a stale postmaster.pid from a killed server would otherwise block start
_DATA = os.environ.get("BB_PGDATA") or os.path.join(tempfile.mkdtemp(), "pgdata")
server = pgserver.get_server(_DATA)
URL = server.get_uri()

import app, pgdb  # noqa: E402

_orig_store = app.Store
_seen = set()


def PgStore(path=None):
    key = str(path)
    if key not in _seen:          # fresh path -> fresh schema (one per test)
        _seen.add(key)
        pgdb.reset_schema(URL)
    return _orig_store(URL)


app.Store = PgStore


def main():
    print("PostgreSQL:", URL)
    suite = unittest.defaultTestLoader.discover(os.path.join(ROOT, "apps", "api"), pattern="test_*.py")
    res = unittest.TextTestRunner(verbosity=1).run(suite)
    print("tests:", res.testsRun, "failures:", len(res.failures), "errors:", len(res.errors))
    # These tests exercise the SQLite file format / file rename protocol.
    # PostgreSQL's separate encrypted dump/restore and crash drills are mandatory.
    expected_sqlite_only = {
        "test_backup.Recovery." + name for name in (
            "test_restore_into_fresh_database", "test_rejects_bad_input_and_overwrite",
            "test_stale_backup_fails_checkpoint", "test_missing_event_blocks_restore",
            "test_checkpoint_required_by_default")
    } | {
        "test_backup_enc.Encrypted." + name for name in (
            "test_no_plaintext_and_round_trip", "test_truncation_and_tamper",
            "test_trailing_data_and_oversized_frame_rejected", "test_stale_checkpoint_and_bad_passphrase")
    } | {
        "test_recovery_i.Interrupted." + name for name in (
            "test_every_tenant_needs_a_checkpoint", "test_killed_between_renames")
    }
    # Encrypted SQLite file exercise; the real PostgreSQL encrypted-dump
    # counterpart is mandatory in tests/backup_restore.py.
    expected_sqlite_only.add("test_blackboard.Blackboard.test_encrypted_sqlite_restore_blocks_old_collaboration_lease")
    observed = {test.id() for test, _ in res.skipped}
    for test, reason in res.skipped:
        print("SKIP", test.id(), ":", reason)
    unexpected = observed - expected_sqlite_only
    missing = expected_sqlite_only - observed
    if unexpected or missing:
        print("Skip inventory mismatch:", sorted(unexpected), "missing:", sorted(missing))
        return 1
    return 0 if res.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
