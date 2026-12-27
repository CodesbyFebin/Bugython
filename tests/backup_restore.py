#!/usr/bin/env python3
"""Backup and restore test — SQLite (encrypted single file) and PostgreSQL.

Covers the G-series findings from the backup review:
  G01 checkpoint required on restore
  G02 unverified historical receipts block the restore
  G03 failed install rolls back (no half-installed database/keyring)
  G04 several tenant checkpoints in one restore
  G05 streaming: a database larger than one chunk round-trips

Usage: python3 tests/backup_restore.py
"""
import json, os, shutil, sqlite3, subprocess, sys, tempfile, time
from pathlib import Path
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "apps", "api"))
os.environ.setdefault("BUGYTHON_KEY_PASS", "backup-test-pass")

import app, backup, authx, extensions4, execution_authorization as ea, workloads, agentgit  # noqa: E402

PW = "pw123456"
BAK = "a long backup passphrase"
M = dict(av="N", ac="L", pr="N", ui="N", s="U", c="H", i="H", a="H")
checks = []


def check(name, ok):
    checks.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name)


def ledger_sum(s):
    return s.db.execute("SELECT COALESCE(SUM(amount_inr),0) FROM ledger").fetchone()[0]


def build_state(s):
    """A full lifecycle so there is real data to lose."""
    for e, r in (("sp@x.io", "sponsor"), ("h@x.io", "hunter")):
        s.create_user(e, PW, r)
    s.create_user("j@x.io", PW, "judge", "sp@x.io")
    sp = s.user_for_token(s.login("sp@x.io", PW))
    h = s.user_for_token(s.login("h@x.io", PW))
    j = s.user_for_token(s.login("j@x.io", PW))
    s.create_challenge(sp, "B1", "Backup sprint", "Web", "lab.test", 1000)
    s.approve("B1")
    s.join(h, "B1")
    out = s.submit(h, "B1", "Reflected XSS in the search parameter", "XSS", "/q", "lab.test", M)
    s.triage(j, 1, "validated", 50)
    s.stage(sp, "fix", 1, commit="abc1234")
    s.stage(j, "retest", 1, passed=True)
    cred = s.stage(h, "credential", 1)
    return {"submission": out["receipt"], "credential": cred,
            "decision": json.loads(s.db.execute("SELECT receipt FROM decisions WHERE submission_id=1").fetchone()[0])}


def create_preflight(s, directory):
    """Issue actual signed approvals through production governance functions."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    pin = Path(directory) / "runtime-test.pem"
    pin.write_bytes(Ed25519PrivateKey.generate().public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo))
    sp = s.user_for_token(s.login("sp@x.io", PW))
    j = s.user_for_token(s.login("j@x.io", PW))
    s.create_user("admin@x.io", PW, "admin")
    admin = s.user_for_token(s.login("admin@x.io", PW))
    s.create_challenge(sp, "EDU-DR", "Educational fixture", "Web", ea.SCOPE, 0)
    ea._ready(s)
    extensions4.post_scopeguard_policy(s, sp, {"challenge_id": "EDU-DR", "scope": ea.SCOPE})
    extensions4.post_scopeguard_approve(s, admin, {"challenge_id": "EDU-DR"})
    clock = [int(time.time() // 30) * 30]
    env = {"BUGYTHON_SANDBOX_TENANT": sp["tenant"], "BUGYTHON_SANDBOX_PROJECT": "bugython-dr",
           "BUGYTHON_SANDBOX_PUBLIC_KEY": str(pin)}
    with patch.dict(os.environ, env), patch.object(authx, "_now", lambda: clock[0]):
        secrets = {}
        for user in (sp, j):
            status, enrolled = authx.post_mfa_enroll(s, user, {})
            assert status == 201
            secrets[user["id"]] = enrolled["secret"]
            assert authx.post_mfa_activate(s, user, {"code": authx.totp_at(enrolled["secret"], clock[0] // 30)})[0] == 200
        clock[0] += 30
        chosen = workloads.workload("idor-invoice")
        def request():
            return ea.request(s, sp, {"challenge_id": "EDU-DR", "workload_id": chosen["id"],
                "catalog_sha256": workloads.CATALOG_DIGEST, "source_digest": chosen["source_digest"],
                "execution_policy_sha256": ea._sha(ea._policy(chosen)),
                "mfa_code": authx.totp_at(secrets[sp["id"]], clock[0] // 30)})
        status, r = request(); assert status == 201
        status, a = ea.approve(s, j, {"id": r["id"], "request_sha256": r["request_sha256"],
                                      "mfa_code": authx.totp_at(secrets[j["id"]], clock[0] // 30)})
        assert status == 200
        clock[0] += 30
        status, pending = request(); assert status == 201
        return {"approved": a, "pending": pending, "sponsor": sp, "env": env}


def verify_quarantined(store, preflight, report, label):
    rows = {r["id"]: r for r in store.db.execute("SELECT * FROM execution_approvals")}
    a, p = preflight["approved"], preflight["pending"]
    check(label + ": restored preflight records verified and recovery-revoked",
          report["preflight_records_verified"] == 2 and report["preflight_recovery_revoked"] == 2
          and rows[a["id"]]["state"] == rows[p["id"]]["state"] == "revoked")
    check(label + ": exact historical signed approval retained",
          json.loads(rows[a["id"]]["receipt"]) == a["receipt"] and app.verify_receipt(a["receipt"]))
    check(label + ": stale snapshot cannot validate restored approval",
          _expect_raises(lambda: ea.validate(store, preflight["sponsor"],
                         {"id": a["id"], "receipt_sha256": a["receipt"]["sha256"]}), PermissionError))


def second_tenant(s):
    """A second tenant, so there are two event chains to checkpoint."""
    s.create_user("sp2@x.io", PW, "sponsor")
    s.create_user("h2@x.io", PW, "hunter")
    s.create_user("j2@x.io", PW, "judge", "sp2@x.io")
    sp2 = s.user_for_token(s.login("sp2@x.io", PW))
    h2 = s.user_for_token(s.login("h2@x.io", PW))
    j2 = s.user_for_token(s.login("j2@x.io", PW))
    s.create_challenge(sp2, "C2", "Second tenant sprint", "API", "lab2.test", 500)
    s.approve("C2")
    s.join(h2, "C2")
    s.submit(h2, "C2", "IDOR on the invoice download endpoint", "IDOR", "/api/invoices/1", "lab2.test", M)
    s.triage(j2, 2, "validated", 25)
    return "sp2@x.io"


def record(s, evidence):
    ev = s.export("sp@x.io")["events"]
    evidence.update(count=len(ev), head=ev[-1]["sha256"], ledger=ledger_sum(s),
                    kid=app.keys.active(app.KEY_PATH)[0])
    return evidence


def verify_restored(s, evidence, label):
    check(label + ": submission receipt still verifies", app.verify_receipt(evidence["submission"]))
    check(label + ": decision receipt still verifies", app.verify_receipt(evidence["decision"]))
    check(label + ": credential receipt still verifies", app.verify_receipt(evidence["credential"]))
    ev = s.export("sp@x.io")["events"]
    check(label + ": event chain verifies at the recorded count + head",
          len(ev) == evidence["count"] and app.verify_events(ev, None, evidence["count"], evidence["head"]))
    check(label + ": ledger balance preserved", ledger_sum(s) == evidence["ledger"])
    check(label + ": user can still log in", bool(s.login("h@x.io", PW)))
    role = s.db.execute("SELECT role FROM users WHERE email='j@x.io'").fetchone()[0]
    check(label + ": roles preserved", role == "judge")
    ch = s.db.execute("SELECT * FROM challenges WHERE id='B1'").fetchone()
    check(label + ": authorization receipt still valid", bool(s.authorized(ch)))
    check(label + ": signing key restored (same active kid)", app.keys.active(app.KEY_PATH)[0] == evidence["kid"])
    token = s.login("sp@x.io", PW)
    if isinstance(token, dict):
        # The new recovery fixture enrolled sponsor MFA. Exercise fresh MFA on
        # the restored database rather than disable it to continue the chain.
        m = s.db.execute("SELECT secret,last_step FROM mfa WHERE user_id=(SELECT id FROM users WHERE email=?)",
                         ("sp@x.io",)).fetchone()
        step = max(int(time.time() // 30), m["last_step"] + 1)
        with patch.object(authx, "_now", lambda: step * 30):
            status, result = authx.post_login_mfa(s, None, {"mfa_token": token["mfa_token"],
                                                "code": authx.totp_at(m["secret"], step)})
        assert status == 200
        token = result["token"]
    sp = s.user_for_token(token)
    s.create_challenge(sp, "B2", "After restore", "Web", "lab.test", 100)
    s.approve("B2")
    ev2 = s.export("sp@x.io")["events"]
    check(label + ": chain continues after restore",
          len(ev2) == evidence["count"] + 1 and app.verify_events(ev2, None, len(ev2), ev2[-1]["sha256"]))


def _expect_raises(fn, exc=ValueError):
    try:
        fn()
        return False
    except exc:
        return True


# ------------------------------------------------------------------ SQLite

def sqlite_scenario():
    d = tempfile.mkdtemp()
    db = os.path.join(d, "db.sqlite")
    app.KEY_PATH = os.path.join(d, "k")
    s = app.Store(db)
    evidence = build_state(s)
    preflight = create_preflight(s, d)
    ev = record(s, evidence)
    old_token = s.login("h@x.io", PW)                       # a live session before the backup

    # G05: make the database larger than one 1 MiB chunk
    for i in range(600):
        s.db.execute("INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)", ("x", "blob", "y" * 4000, 0))
    s.db.commit()
    check("G05: database is larger than one chunk", os.path.getsize(db) > backup.CHUNK)

    bak = os.path.join(d, "b1.bbk")
    man = backup.backup_sqlite(db, app.KEY_PATH, bak, BAK)
    raw = open(bak, "rb").read()
    check("sqlite: encrypted backup file written", os.path.exists(bak) and man["bytes"] > 1000)
    check("sqlite: backup file has no plaintext email", b"sp@x.io" not in raw and b"h@x.io" not in raw)
    check("sqlite: backup file is 0600", (os.stat(bak).st_mode & 0o777) == 0o600)
    check("sqlite: backup starts with the chunked magic", raw[:5] == backup.MAGIC)

    # G01: the checkpoint is required
    check("G01: restore without a checkpoint is refused",
          _expect_raises(lambda: backup.restore_sqlite(bak, d + "/nochk.db", d + "/nochk.key", BAK))
          and not os.path.exists(d + "/nochk.db"))

    # Revocation after the snapshot: restoring older bytes must not resurrect it.
    ea.revoke(s, preflight["sponsor"], {"id": preflight["approved"]["id"]})
    # simulated loss of the originals
    os.remove(db); os.remove(app.KEY_PATH + ".ring")
    check("sqlite: originals gone before restore", not os.path.exists(db))

    rep = backup.restore_sqlite(bak, d + "/r.db", d + "/r.key", BAK, expect=("sp@x.io", ev["count"], ev["head"]))
    check("sqlite: restore report is clean", rep["unverified_receipts"] == 0 and rep["rewards_inr"] == 50)
    app.KEY_PATH = d + "/r.key"
    s2 = app.Store(d + "/r.db")
    check("sqlite: old session token is not valid after restore", s2.user_for_token(old_token) is None)
    verify_quarantined(s2, preflight, rep, "sqlite")
    # Even the explicit historical-receipt override must not bypass preflight integrity.
    damaged = d + "/damaged-preflight.db"
    with sqlite3.connect(d + "/r.db") as original, sqlite3.connect(damaged) as copy:
        original.backup(copy)
        receipt = json.loads(copy.execute("SELECT receipt FROM execution_approvals WHERE id=?",
                                         (preflight["approved"]["id"],)).fetchone()[0])
        receipt["payload"]["executionEnabled"] = True
        copy.execute("UPDATE execution_approvals SET receipt=? WHERE id=?",
                     (json.dumps(receipt), preflight["approved"]["id"]))
    damaged_bak = d + "/damaged-preflight.bbk"
    backup.backup_sqlite(damaged, app.KEY_PATH, damaged_bak, BAK)
    refused = False
    try:
        backup.restore_sqlite(damaged_bak, d + "/damaged-out.db", d + "/damaged-out.key", BAK,
                              expect=("sp@x.io", ev["count"], ev["head"]), allow_unverified=True)
    except ValueError as exc:
        refused = "preflight evidence verification failed" in str(exc)
    check("sqlite: altered preflight refuses restore even with historical override",
          refused and not os.path.exists(d + "/damaged-out.db"))
    verify_restored(s2, ev, "sqlite")

    # a checkpoint that is ahead of the backup (stale backup) is refused
    check("sqlite: stale backup fails the checkpoint",
          _expect_raises(lambda: backup.restore_sqlite(bak, d + "/stale.db", d + "/stale.key", BAK,
                                                       expect=("sp@x.io", ev["count"] + 1, "0" * 64))))
    # wrong passphrase / tampered file
    check("sqlite: wrong passphrase refused",
          _expect_raises(lambda: backup.restore_sqlite(bak, d + "/w.db", d + "/w.key", "wrong passphrase!!",
                                                       expect=("sp@x.io", ev["count"], ev["head"]))))
    bad = os.path.join(d, "bad.bbk")
    b = bytearray(raw); b[-1] ^= 1; open(bad, "wb").write(bytes(b))
    check("sqlite: tampered backup refused",
          _expect_raises(lambda: backup.restore_sqlite(bad, d + "/t.db", d + "/t.key", BAK,
                                                       expect=("sp@x.io", ev["count"], ev["head"])))
          and not os.path.exists(d + "/t.db"))

    # G02: a tampered historical receipt blocks the restore unless explicitly allowed
    tdb = d + "/tamper.db"
    shutil.copy2(d + "/r.db", tdb)
    c = sqlite3.connect(tdb)
    r = json.loads(c.execute("SELECT receipt FROM submissions WHERE id=1").fetchone()[0])
    r["payload"]["score"] = 1.0
    c.execute("UPDATE submissions SET receipt=? WHERE id=1", (json.dumps(r),)); c.commit(); c.close()
    tbak = d + "/tamper.bbk"
    backup.backup_sqlite(tdb, app.KEY_PATH, tbak, BAK)
    check("G02: unverified historical receipt blocks restore",
          _expect_raises(lambda: backup.restore_sqlite(tbak, d + "/u.db", d + "/u.key", BAK,
                                                       expect=("sp@x.io", ev["count"], ev["head"]))))
    rep2 = backup.restore_sqlite(tbak, d + "/u2.db", d + "/u2.key", BAK,
                                 expect=("sp@x.io", ev["count"], ev["head"]), allow_unverified=True)
    check("G02: allow_unverified=True restores and reports the count", rep2["unverified_receipts"] >= 1)

    # G03: a failure between the two installs leaves nothing behind
    orig_replace = os.replace
    calls = {"n": 0}

    def flaky(a, b):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("simulated failure between the two installs")
        return orig_replace(a, b)

    os.replace = flaky
    try:
        failed = _expect_raises(lambda: backup.restore_sqlite(bak, d + "/x.db", d + "/x.key", BAK,
                                                              expect=("sp@x.io", ev["count"], ev["head"])), OSError)
    finally:
        os.replace = orig_replace
    check("G03: failed install rolls back — no half-installed files",
          failed and not os.path.exists(d + "/x.db") and not os.path.exists(d + "/x.key.ring"))

    # a missing event breaks the chain and blocks the restore
    mdb = d + "/missing.db"
    shutil.copy2(d + "/r.db", mdb)
    c = sqlite3.connect(mdb); c.execute("DELETE FROM events WHERE seq=2"); c.commit(); c.close()
    mbak = d + "/missing.bbk"
    backup.backup_sqlite(mdb, app.KEY_PATH, mbak, BAK)
    check("sqlite: missing event blocks restore",
          _expect_raises(lambda: backup.restore_sqlite(mbak, d + "/m.db", d + "/m.key", BAK,
                                                       expect=("sp@x.io", ev["count"], ev["head"]))))

    # the legacy single-blob format (BBBK1) still restores
    snap = d + "/v1snap"
    sqlite3.connect(d + "/r.db").backup(sqlite3.connect(snap))
    ring = open(app.KEY_PATH + ".ring", "rb").read()
    data = len(ring).to_bytes(4, "big") + ring + open(snap, "rb").read()
    salt, nonce = os.urandom(16), os.urandom(12)
    v1 = backup.MAGIC_V1 + salt + nonce + backup._cipher(BAK, salt).encrypt(nonce, data, backup.MAGIC_V1)
    open(d + "/v1.bbk", "wb").write(v1)
    ok = True
    try:
        backup.restore_sqlite(d + "/v1.bbk", d + "/v1.db", d + "/v1.key", BAK, expect=("sp@x.io", ev["count"], ev["head"]))
    except Exception:
        ok = False
    check("sqlite: legacy BBBK1 backup still restores", ok)


def multi_tenant_scenario():
    """G04: several tenant checkpoints in one restore."""
    d = tempfile.mkdtemp()
    db = d + "/db.sqlite"
    app.KEY_PATH = d + "/k"
    s = app.Store(db)
    build_state(s)
    t2 = second_tenant(s)
    e1 = s.export("sp@x.io")["events"]; e2 = s.export(t2)["events"]
    bak = d + "/b.bbk"
    backup.backup_sqlite(db, app.KEY_PATH, bak, BAK)
    rep = backup.restore_sqlite(bak, d + "/r.db", d + "/r.key", BAK, expect=[
        ("sp@x.io", len(e1), e1[-1]["sha256"]), (t2, len(e2), e2[-1]["sha256"])])
    check("G04: restore validates two tenant checkpoints at once",
          len(rep["events"]) == 2 and rep["events"][t2][0] == len(e2))
    check("G04: a wrong second checkpoint blocks the restore",
          _expect_raises(lambda: backup.restore_sqlite(bak, d + "/r2.db", d + "/r2.key", BAK, expect=[
              ("sp@x.io", len(e1), e1[-1]["sha256"]), (t2, len(e2), "0" * 64)])))


# ------------------------------------------------------------------ PostgreSQL

def postgres_scenario():
    import pgserver, pgdb, psycopg
    data = os.environ.get("BB_PGDATA") or os.path.join(tempfile.mkdtemp(), "pgdata")
    srv = pgserver.get_server(data)
    url = srv.get_uri()
    pgdb.reset_schema(url)
    d = tempfile.mkdtemp()
    app.KEY_PATH = os.path.join(d, "k")
    s = app.Store(url)
    evidence = build_state(s)
    preflight = create_preflight(s, d)
    ev = record(s, evidence)

    # Combined PostgreSQL + AgentGit disaster-recovery fixture: the repository
    # row stores an absolute path, so the Git volume must be restored to the
    # exact same configured mount path as the database backup records.
    old_git_root = agentgit.ROOT
    agentgit.ROOT = os.path.join(d, "agentgit-volume")
    agentgit._ensure(s)
    repo_status, repo = agentgit._create_repo(s, preflight["sponsor"],
                                               {"name":"combined-dr-repo","description":"paired database and Git recovery"})
    assert repo_status == 201
    repo_row = agentgit._repo(s, preflight["sponsor"], repo["id"], write=True)
    agentgit._create_branch(s, preflight["sponsor"], repo_row, {"name":"feature-dr","from":"main"})
    commit_status, git_commit = agentgit._write_file(s, preflight["sponsor"], repo_row,
        {"branch":"feature-dr","path":"proof.txt","content":"postgres-and-git-volume-recovered\n",
         "message":"Add combined recovery proof"})
    assert commit_status == 201
    git_archive = os.path.join(d, "agentgit-volume.tar.gz")
    git_backup_script = os.path.join(ROOT, "scripts", "git_storage_backup.py")
    subprocess.run([sys.executable, git_backup_script, "backup", "--root", agentgit.ROOT,
                    "--out", git_archive], check=True, capture_output=True, text=True)
    subprocess.run([sys.executable, git_backup_script, "verify", "--archive", git_archive],
                   check=True, capture_output=True, text=True)

    out = os.path.join(d, "backup")
    manifest = backup.backup_postgres(url, app.KEY_PATH, out, BAK)
    check("postgres: backup manifest covers encrypted dump + keyring",
          set(manifest["files"]) == {"db.dump.enc", "keyring.enc"} and manifest["kind"] == "postgres"
          and manifest["format"] == "bb-backup-v3")
    check("postgres: the dump is encrypted, not a plain pg_dump archive",
          b"submissions" not in open(os.path.join(out, "db.dump.enc"), "rb").read())
    check("postgres: manifest carries an HMAC", bool(manifest.get("mac")))
    raw_ring = open(app.KEY_PATH + ".ring", "rb").read()
    sealed_ring = open(os.path.join(out, "keyring.enc"), "rb").read()
    check("postgres: signing keyring encrypted and exact round trip",
          sealed_ring.startswith(backup.MAGIC) and raw_ring not in sealed_ring
          and not os.path.exists(os.path.join(out, "keyring.ring"))
          and backup._read_pg_keyring(out, manifest, BAK) == raw_ring)

    # an altered manifest is caught by the HMAC
    man = os.path.join(out, "manifest.json")
    original = open(man, encoding="utf-8").read()
    m = json.loads(original); m["kind"] = "sqlite"; open(man, "w", encoding="utf-8").write(json.dumps(m))
    check("postgres: altered manifest rejected", _expect_raises(lambda: backup.verify_backup(out, BAK)))
    open(man, "w", encoding="utf-8").write(original)

    # Backend-specific counterparts to the SQLite-only encrypted-file tests.
    cp = ("sp@x.io", ev["count"], ev["head"])
    check("postgres: wrong passphrase rejected before DB creation",
          _expect_raises(lambda: backup.restore_postgres(url, out, "bb_badpw", "incorrect passphrase",
                                                         expect=cp, key_base=os.path.join(d, "badpw-key"))))
    corrupt = os.path.join(d, "corrupt")
    shutil.copytree(out, corrupt)
    with open(os.path.join(corrupt, "db.dump.enc"), "r+b") as damaged:
        damaged.truncate(64)
    check("postgres: truncated encrypted dump rejected before DB creation",
          _expect_raises(lambda: backup.restore_postgres(url, corrupt, "bb_corrupt", BAK,
                                                         expect=cp, key_base=os.path.join(d, "corrupt-key"))))
    with psycopg.connect(backup._with_db(url, "postgres")) as c:
        absent = c.execute("SELECT COUNT(*) FROM pg_database WHERE datname IN ('bb_badpw','bb_corrupt')").fetchone()[0]
    check("postgres: invalid encrypted inputs leave no target database", absent == 0)
    check("postgres: bad database name rejected",
          _expect_raises(lambda: backup.restore_postgres(url, out, "a; DROP DATABASE x", BAK)))
    # I01 / I02: a PostgreSQL restore needs a checkpoint and a keyring target
    check("I01: postgres restore without a checkpoint is refused",
          _expect_raises(lambda: backup.restore_postgres(url, out, "bb_nocp", BAK,
                                                         key_base=os.path.join(d, "nokey"))))
    check("I02: postgres restore without a keyring target is refused",
          _expect_raises(lambda: backup.restore_postgres(url, out, "bb_nokey", BAK,
                                                         expect=("sp@x.io", ev["count"], ev["head"]))))

    ea.revoke(s, preflight["sponsor"], {"id": preflight["approved"]["id"]})
    # Remove the Git volume after both backup artifacts are sealed. Restore it
    # only after the database backup is installed into the new PostgreSQL DB.
    shutil.rmtree(agentgit.ROOT)
    rkey = os.path.join(d, "rkey")
    rep = backup.restore_postgres(url, out, "bb_restore", BAK,
                                  expect=("sp@x.io", ev["count"], ev["head"]), key_base=rkey)
    check("postgres: restore report is clean", rep["unverified_receipts"] == 0 and rep["rewards_inr"] == 50)
    check("I02: the archived signing keyring is installed by the restore", os.path.exists(rkey + ".ring"))
    s2 = app.Store(backup._with_db(url, "bb_restore"))
    app.KEY_PATH = rkey
    subprocess.run([sys.executable, git_backup_script, "restore", "--archive", git_archive,
                    "--root", agentgit.ROOT], check=True, capture_output=True, text=True)
    subprocess.run([sys.executable, git_backup_script, "verify", "--archive", git_archive],
                   check=True, capture_output=True, text=True)
    s2._ag_ready = False
    restored_repo = agentgit._repo(s2, preflight["sponsor"], repo["id"])
    branch_status, restored_branches = agentgit._branches(restored_repo)
    file_status, restored_file = agentgit._read_file(restored_repo, "feature-dr", "proof.txt")
    chain_status, restored_chain = agentgit._verify_events(s2, preflight["sponsor"], restored_repo)
    check("postgres + Git: repository metadata and feature branch restored together",
          branch_status == 200 and "feature-dr" in restored_branches["branches"])
    check("postgres + Git: committed file and exact commit survive paired restore",
          file_status == 200 and restored_file["content"] == "postgres-and-git-volume-recovered\n"
          and git_commit["commit"] in [x["sha"] for x in agentgit._log(restored_repo, "feature-dr")[1]["commits"]])
    check("postgres + Git: restored repository event chain verifies",
          chain_status == 200 and restored_chain["valid"])
    verify_quarantined(s2, preflight, rep, "postgres")
    verify_restored(s2, ev, "postgres")
    before_overwrite = s2.export("sp@x.io")["events"]
    check("postgres: restore refuses to replace an existing database",
          _expect_raises(lambda: backup.restore_postgres(url, out, "bb_restore", BAK,
                                                         expect=cp, key_base=os.path.join(d, "overwrite-key")),
                         subprocess.CalledProcessError))
    after_overwrite = s2.export("sp@x.io")["events"]
    check("postgres: refused overwrite preserves restored signed chain",
          after_overwrite == before_overwrite and app.verify_events(after_overwrite, None,
          len(before_overwrite), before_overwrite[-1]["sha256"]))

    # a failed restore drops the database it created (no half-restored database left behind)
    check("postgres: failed restore raises",
          _expect_raises(lambda: backup.restore_postgres(url, out, "bb_fail", BAK,
                                                         expect=("sp@x.io", ev["count"] + 1, "0" * 64),
                                                         key_base=os.path.join(d, "fkey"))))
    with psycopg.connect(backup._with_db(url, "postgres")) as c:
        left = c.execute("SELECT COUNT(*) FROM pg_database WHERE datname='bb_fail'").fetchone()[0]
    check("postgres: failed restore drops the database it created", left == 0)

    s3 = app.Store(url)
    check("postgres: restore went into a separate database (original intact)",
          s3.db.execute("SELECT COUNT(*) FROM challenges").fetchone()[0] == 2)
    agentgit.ROOT = old_git_root


def main():
    sqlite_scenario()
    multi_tenant_scenario()
    # A missing optional local dependency may be reported; an ImportError
    # inside a running scenario is a real failure, never a skipped scenario.
    try:
        import pgserver
    except ModuleNotFoundError as exc:
        if exc.name != "pgserver" or "--require-postgres" in sys.argv[1:]:
            raise
        print("SKIP postgres scenario: pgserver not installed (local optional mode)")
    else:
        postgres_scenario()
    failed = [n for n, ok in checks if not ok]
    print(f"\n{len(checks) - len(failed)}/{len(checks)} backup/restore checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
