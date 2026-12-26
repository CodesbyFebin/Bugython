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
    return 0 if res.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
