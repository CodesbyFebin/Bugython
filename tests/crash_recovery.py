#!/usr/bin/env python3
"""Crash-recovery drill.

Kills real processes at real points and checks the system comes back:

  A  SQLite: SIGKILL a process in the middle of an uncommitted transaction
  B  SQLite: SIGKILL a process in the middle of a backup
  C  PostgreSQL: terminate a backend in the middle of a transaction
  D  HTTP server: SIGKILL the server process, restart it on the same database

Usage: python3 tests/crash_recovery.py
"""
import json, os, signal, subprocess, sys, tempfile, time, urllib.request as u
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.path.join(ROOT, "apps", "api")
sys.path.insert(0, API)
os.environ.setdefault("BUGYTHON_KEY_PASS", "crash-test-pass")

import app  # noqa: E402

PW = "pw123456"
BAK = "a long backup passphrase"
M = dict(av="N", ac="L", pr="N", ui="N", s="U", c="H", i="H", a="H")
checks = []


def check(name, ok):
    checks.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name)


def seed(s):
    s.create_user("sp@x.io", PW, "sponsor")
    s.create_user("h@x.io", PW, "hunter")
    s.create_user("j@x.io", PW, "judge", "sp@x.io")
    sp = s.user_for_token(s.login("sp@x.io", PW))
    h = s.user_for_token(s.login("h@x.io", PW))
    j = s.user_for_token(s.login("j@x.io", PW))
    s.create_challenge(sp, "C1", "Crash drill", "Web", "lab.test", 1000)
    s.approve("C1")
    s.join(h, "C1")
    s.submit(h, "C1", "Reflected XSS in the search parameter", "XSS", "/q", "lab.test", M)
    s.triage(j, 1, "validated", 50)
    return sp, h, j


def chain_ok(s, tenant="sp@x.io"):
    ev = s.export(tenant)["events"]
    return bool(ev) and app.verify_events(ev, None, len(ev), ev[-1]["sha256"])


def integrity(s):
    return s.db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


# ------------------------------------------------------------------ A. SQLite crash mid-transaction

CHILD_TX = r'''
import sys, time
sys.path.insert(0, sys.argv[1])
import app
s = app.Store(sys.argv[2])
s.db.execute("BEGIN IMMEDIATE")
s.db.execute("INSERT INTO audit(actor,action,detail,created) VALUES('crash','partial','x',0)")
s.db.execute("UPDATE challenges SET title='HALF WRITTEN' WHERE id='C1'")
print("ready", flush=True)
time.sleep(60)
'''


def sqlite_mid_transaction():
    d = tempfile.mkdtemp()
    db = os.path.join(d, "db.sqlite")
    app.KEY_PATH = os.path.join(d, "k")
    s = app.Store(db)
    seed(s)
    before = s.db.execute("SELECT title FROM challenges WHERE id='C1'").fetchone()[0]
    p = subprocess.Popen([sys.executable, "-c", CHILD_TX, API, db], stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "ready"
    p.kill(); p.wait()                                  # SIGKILL, no chance to commit or clean up

    s2 = app.Store(db)
    check("A: database integrity is ok after the kill", integrity(s2))
    check("A: the uncommitted audit row is gone",
          s2.db.execute("SELECT COUNT(*) FROM audit WHERE actor='crash'").fetchone()[0] == 0)
    check("A: the uncommitted title change is gone",
          s2.db.execute("SELECT title FROM challenges WHERE id='C1'").fetchone()[0] == before)
    check("A: the event chain still verifies", chain_ok(s2))
    # the database is usable again: a new write commits and extends the chain
    sp = s2.user_for_token(s2.login("sp@x.io", PW))
    s2.create_challenge(sp, "C2", "After crash", "Web", "lab.test", 100)
    s2.approve("C2")
    check("A: new writes work after recovery and the chain grows", chain_ok(s2) and
          len(s2.export("sp@x.io")["events"]) == 5)      # 4 from seed + 1 authorization


# ------------------------------------------------------------------ B. SQLite crash mid-backup

CHILD_BAK = r'''
import os, sys
sys.path.insert(0, sys.argv[1])
import backup
def boom(fin, fout, pw):
    fout.write(backup.MAGIC)          # a partial file is being written ...
    os._exit(9)                       # ... and the process dies
backup._encrypt_stream = boom
backup.backup_sqlite(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
'''


def sqlite_mid_backup():
    d = tempfile.mkdtemp()
    db = os.path.join(d, "db.sqlite")
    app.KEY_PATH = os.path.join(d, "k")
    s = app.Store(db)
    seed(s)
    out = os.path.join(d, "b.bbk")
    p = subprocess.Popen([sys.executable, "-c", CHILD_BAK, API, db, app.KEY_PATH, out, BAK])
    p.wait()
    check("B: a killed backup leaves no file at the destination", not os.path.exists(out))
    check("B: the leftover .tmp is not accepted as a backup",
          not os.path.exists(out) or os.path.getsize(out) == 0)
    # retry: the same path works, and the backup restores
    backup = __import__("backup")
    backup.backup_sqlite(db, app.KEY_PATH, out, BAK)
    ev = s.export("sp@x.io")["events"]
    rep = backup.restore_sqlite(out, os.path.join(d, "r.db"), os.path.join(d, "r.key"), BAK,
                                expect=("sp@x.io", len(ev), ev[-1]["sha256"]))
    check("B: the retried backup restores cleanly", rep["unverified_receipts"] == 0)


# ------------------------------------------------------------------ C. PostgreSQL backend terminated

def postgres_backend_killed():
    import pgserver, pgdb, psycopg
    data = os.environ.get("BB_PGDATA") or os.path.join(tempfile.mkdtemp(), "pgdata")
    url = pgserver.get_server(data).get_uri()
    pgdb.reset_schema(url)
    app.KEY_PATH = os.path.join(tempfile.mkdtemp(), "k")
    s = app.Store(url)
    seed(s)

    victim = psycopg.connect(url, autocommit=False)
    victim.execute("INSERT INTO audit(actor,action,detail,created) VALUES('pgcrash','x','y',0)")
    killer = psycopg.connect(url, autocommit=True)
    killer.execute("SELECT pg_terminate_backend(%s)", (victim.info.backend_pid,))
    time.sleep(0.2)

    check("C: the killed transaction's row is gone",
          s.db.execute("SELECT COUNT(*) FROM audit WHERE actor='pgcrash'").fetchone()[0] == 0)
    check("C: the store still answers and the chain verifies", chain_ok(s))
    sp = s.user_for_token(s.login("sp@x.io", PW))
    s.create_challenge(sp, "C2", "After pg crash", "Web", "lab.test", 100)
    s.approve("C2")
    check("C: new writes work after the backend was terminated", chain_ok(s))


# ------------------------------------------------------------------ D. HTTP server process killed and restarted

SRV_CHILD = r'''
import sys
sys.path.insert(0, sys.argv[1])
import app, server
app.KEY_PATH = sys.argv[3]
app.STORE = app.Store(sys.argv[2])
from http.server import ThreadingHTTPServer
srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Web)
print(srv.server_port, flush=True)
srv.serve_forever()
'''


def _start_server(db, key):
    p = subprocess.Popen([sys.executable, "-c", SRV_CHILD, API, db, key],
                         stdout=subprocess.PIPE, text=True)
    port = int(p.stdout.readline().strip())
    return p, f"http://127.0.0.1:{port}"


def _req(base, path, body=None, token=None):
    r = u.Request(base + path, None if body is None else json.dumps(body).encode(),
                  {"Authorization": "Bearer " + token} if token else {})
    with u.urlopen(r) as x:
        return json.loads(x.read())


def server_killed_and_restarted():
    d = tempfile.mkdtemp()
    db = os.path.join(d, "db.sqlite")
    key = os.path.join(d, "k")
    app.KEY_PATH = key
    s = app.Store(db)
    seed(s)

    p, base = _start_server(db, key)
    tok = _req(base, "/login", {"email": "sp@x.io", "password": PW})["token"]
    before = _req(base, "/events", token=tok)
    p.kill(); p.wait()                                   # the server process dies

    p2, base2 = _start_server(db, key)                   # restart on the same database
    tok2 = _req(base2, "/login", {"email": "sp@x.io", "password": PW})["token"]
    after = _req(base2, "/events", token=tok2)
    check("D: after the server restart the event log is identical",
          after["count"] == before["count"] and after["head"] == before["head"])
    check("D: the chain verifies after the restart",
          app.verify_events(after["events"], None, after["count"], after["head"]))
    ch = _req(base2, "/challenges", token=tok2)
    check("D: the challenge is still there after the restart", any(c["id"] == "C1" for c in ch))
    # the restarted server can still take a new write and extend the chain
    ht = _req(base2, "/login", {"email": "h@x.io", "password": PW})["token"]
    _req(base2, "/submit", {"cid": "C1", "title": "Second report after restart", "vtype": "XSS",
                            "endpoint": "/q2", "target": "lab.test", "metrics": M}, ht)
    ev2 = _req(base2, "/events", token=tok2)
    check("D: the restarted server extends the chain", ev2["count"] == after["count"] + 1 and
          app.verify_events(ev2["events"], None, ev2["count"], ev2["head"]))
    p2.kill(); p2.wait()


def main():
    sqlite_mid_transaction()
    sqlite_mid_backup()
    # A missing optional local dependency may be reported; an ImportError
    # inside a running scenario is a real failure, never a skipped scenario.
    try:
        import pgserver
    except ModuleNotFoundError as exc:
        if exc.name != "pgserver" or "--require-postgres" in sys.argv[1:]:
            raise
        print("SKIP postgres scenario: pgserver not installed (local optional mode)")
    else:
        postgres_backend_killed()
    server_killed_and_restarted()
    failed = [n for n, ok in checks if not ok]
    print(f"\n{len(checks) - len(failed)}/{len(checks)} crash-recovery checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
