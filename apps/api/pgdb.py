"""PostgreSQL adapter: a small DB-API shim so the existing store code runs on PostgreSQL.

The store code was written for sqlite3 (qmark placeholders, INSERT OR IGNORE,
BEGIN IMMEDIATE, cursor.lastrowid, sqlite3.Row). This module wraps a psycopg
connection and translates exactly those idioms, so every module (core + the 40
module pack) works unchanged against PostgreSQL.

Enable it by pointing BUGYTHON_DB at a URL:

    BUGYTHON_DB=postgresql://user:pass@host:5432/db python3 apps/api/server.py
"""
import os, re

import psycopg
from psycopg.rows import dict_row

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                           "database", "migrations", "postgres", "001_schema.sql")


# tables written with sqlite's INSERT OR REPLACE -> (primary key, columns to update)
# tables written with sqlite's INSERT OR REPLACE -> (primary key, columns to update)
OR_REPLACE = {
    "authorizations": ("challenge_id", "receipt"),
    "session_meta": ("token_hash", "created", "last_used"),
    "mfa_pending": ("token_hash", "user_id", "expires"),
    "mfa": ("user_id", "secret", "active", "last_step", "created"),
    "scope_policies": ("challenge_id", "tenant", "scope", "note", "state", "proposed_by", "proposed_at",
                       "decided_by", "decided_at"),
    "user_flags": ("user_id", "disabled", "updated"),
    "email_verified": ("user_id", "verified_at"),
    "oidc_state": ("state", "nonce", "created", "expires"),
    "password_reset": ("token_hash", "user_id", "expires", "used"),
}


class Row:
    """sqlite3.Row-like row: r["col"] and r[0] both work, and dict(r) works."""

    __slots__ = ("_d", "_v")

    def __init__(self, d):
        self._d = d
        self._v = list(d.values())

    def __getitem__(self, k):
        return self._v[k] if isinstance(k, int) else self._d[k]

    def __iter__(self):
        return iter(self._v)

    def __len__(self):
        return len(self._v)

    def keys(self):
        return self._d.keys()

    def get(self, k, default=None):
        return self._d.get(k, default)

    def __repr__(self):
        return "Row(%r)" % (self._d,)


class PGResult:
    def __init__(self, rows, rowcount, lastrowid):
        self._rows = rows
        self.rowcount = rowcount
        self.lastrowid = lastrowid

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)

    def __iter__(self):
        return iter(self._rows)


def _convert(sql):
    """qmark -> pyformat, keeping literal '?' inside quoted strings intact."""
    out, in_str = [], False
    for ch in sql:
        if ch == "'":
            in_str = not in_str
            out.append(ch)
        elif ch == "?" and not in_str:
            out.append("%s")
        else:
            out.append(ch)
    return "".join(out)


class PGConn:
    """Connection shim: same surface the store code uses on a sqlite3 connection."""

    def __init__(self, url):
        self.url = url
        self.conn = psycopg.connect(url, autocommit=False, row_factory=dict_row)
        self._id_tables = None

    # ---- introspection
    def id_tables(self):
        if self._id_tables is None:
            cur = self.conn.execute(
                "SELECT table_name FROM information_schema.columns WHERE table_schema='public' "
                "AND column_name='id' AND (column_default LIKE 'nextval%' OR is_identity='YES')")
            self._id_tables = {r["table_name"] for r in cur.fetchall()}
        return self._id_tables

    # ---- DB-API surface
    def execute(self, sql, params=()):
        s = sql.strip()
        if s.upper().startswith("BEGIN IMMEDIATE"):        # sqlite write-lock hint: no-op here
            return PGResult([], 0, None)
        if s.upper().startswith("PRAGMA"):
            # sqlite-only probes; the PostgreSQL schema is the same logical version
            if "user_version" in s:
                return PGResult([Row({"user_version": 3})], 1, None)
            return PGResult([], 0, None)
        params = tuple(params) if params is not None else ()
        add_returning = False
        m = re.match(r"(?is)\s*INSERT\s+(?:OR\s+IGNORE\s+)?INTO\s+(\w+)", s)
        if m:
            table = m.group(1).lower()
            if table in self.id_tables() and "returning" not in s.lower():
                add_returning = True
        r = re.match(r"(?is)\s*INSERT\s+OR\s+REPLACE\s+INTO\s+(\w+)", s)
        if r:
            cols = OR_REPLACE.get(r.group(1).lower())
            if not cols:
                raise ValueError("INSERT OR REPLACE is not mapped for table " + r.group(1))
            pk, rest = cols[0], cols[1:]
            s = re.sub(r"(?i)^\s*INSERT\s+OR\s+REPLACE\s+INTO", "INSERT INTO", s, count=1)
            s = s.rstrip().rstrip(";") + " ON CONFLICT (" + pk + ") DO UPDATE SET " + \
                ", ".join(c + " = EXCLUDED." + c for c in rest)
        if re.match(r"(?is)\s*INSERT\s+OR\s+IGNORE\s+INTO", s):
            s = re.sub(r"(?i)^\s*INSERT\s+OR\s+IGNORE\s+INTO", "INSERT INTO", s, count=1)
            if "on conflict" not in s.lower():
                s = s.rstrip().rstrip(";") + " ON CONFLICT DO NOTHING"
        q = _convert(s)
        if add_returning:
            q = q.rstrip().rstrip(";") + " RETURNING id"
        cur = self.conn.cursor()
        cur.execute(q, params or None)
        rows = [Row(r) for r in cur.fetchall()] if cur.description is not None else []
        last = rows[0]["id"] if (add_returning and rows) else None
        return PGResult(rows, cur.rowcount if cur.rowcount is not None else 0, last)

    def executescript(self, sql):
        self.conn.execute(sql)
        self.conn.commit()

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass

    # ---- `with db:` commits on success, rolls back on error (sqlite semantics)
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            self.conn.commit()
        else:
            self.conn.rollback()
        return False


def connect(url):
    return PGConn(url)


def schema_sql():
    with open(SCHEMA_PATH, encoding="utf-8") as fh:
        return fh.read()


def init_schema(conn):
    """Idempotent: CREATE TABLE IF NOT EXISTS for every core and module table,
    then the same two rows the sqlite migrations add (alias salt, and live
    challenges without an authorization go back to pending)."""
    import secrets
    conn.conn.execute(schema_sql())
    conn.conn.execute("INSERT INTO meta(k,v) VALUES('alias_salt', %s) ON CONFLICT (k) DO NOTHING",
                      (secrets.token_hex(32),))
    conn.conn.execute("UPDATE challenges SET status='pending' WHERE status='live' "
                      "AND id NOT IN (SELECT challenge_id FROM authorizations)")
    conn.conn.commit()
    conn._id_tables = None


def reset_schema(url):
    """Drop and recreate the public schema — used by the PostgreSQL test runner.

    Other sessions are terminated first: a test's old connection may sit idle
    in a transaction holding a lock that DROP SCHEMA would otherwise wait on.
    """
    with psycopg.connect(url, autocommit=True) as c:
        c.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                  "WHERE datname = current_database() AND pid <> pg_backend_pid()")
        c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
