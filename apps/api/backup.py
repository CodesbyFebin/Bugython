"""Encrypted backup and verified restore.

Two backends:

* SQLite — one encrypted file. A consistent snapshot (sqlite3 backup API) plus
  the encrypted keyring are streamed through AES-256-GCM in fixed-size chunks
  with a scrypt-derived key (BUGYTHON_BACKUP_PASS, min 12 chars). Restore
  decrypts into a temp directory, checks everything (integrity, foreign keys,
  every tenant's event chain, the supplied checkpoint(s), every historical
  receipt), and only then installs the database + keyring.
* PostgreSQL — pg_dump custom format + the keyring + a SHA-256 manifest.

Findings closed here (G-series from the backup review):
  G01 checkpoint is REQUIRED unless the caller passes require_checkpoint=False
  G02 unverified historical receipts block the restore unless allow_unverified=True
  G03 install is rollback-safe: a failure between the two renames leaves nothing behind
  G04 any number of tenant checkpoints can be supplied
  G05 files are streamed in 1 MiB chunks, never read whole into memory
"""
import glob, hashlib, hmac, io, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, time
from urllib.parse import urlsplit, urlunsplit

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

import app, keys

MAGIC = b"BBBK2"        # chunked stream (current)
MAGIC_V1 = b"BBBK1"     # original single-blob backup (still restorable)
CHUNK = 1 << 20         # 1 MiB
MAX_FRAME = (1 << 20) + 16  # authenticated frame, including the GCM tag
MAX_KEYRING = 16 << 20


def _cipher(pw, salt):
    if len(pw) < 12:
        raise ValueError("backup passphrase needs at least 12 characters")
    return AESGCM(Scrypt(salt=salt, length=32, n=2 ** 15, r=8, p=1).derive(pw.encode()))


def _keys(pw, salt):
    """64 bytes from scrypt: 32 for AES-GCM, 32 for the manifest HMAC."""
    if len(pw) < 12:
        raise ValueError("backup passphrase needs at least 12 characters")
    k = Scrypt(salt=salt, length=64, n=2 ** 15, r=8, p=1).derive(pw.encode())
    return AESGCM(k[:32]), k[32:]


def _mac(mac_key, m):
    body = json.dumps({k: v for k, v in m.items() if k != "mac"}, sort_keys=True).encode()
    return hmac.new(mac_key, body, hashlib.sha256).hexdigest()


# ------------------------------------------------------------------ stream crypto

def _encrypt_stream(fin, fout, pw):
    salt = os.urandom(16)
    aead = _cipher(pw, salt)
    fout.write(MAGIC + salt)
    i = 0
    while True:
        chunk = fin.read(CHUNK)
        nonce = os.urandom(12)
        ct = aead.encrypt(nonce, chunk, MAGIC + salt + i.to_bytes(8, "big"))
        fout.write(nonce + len(ct).to_bytes(4, "big") + ct)
        if not chunk:                       # empty final chunk = end marker
            break
        i += 1


def _decrypt_stream(fin, fout, pw):
    magic = fin.read(5)
    salt = fin.read(16)
    if magic != MAGIC or len(salt) < 16:
        raise ValueError("damaged backup")
    aead = _cipher(pw, salt)
    i = 0
    while True:
        nonce = fin.read(12)
        ln_b = fin.read(4)
        if len(nonce) < 12 or len(ln_b) < 4:
            raise ValueError("damaged backup")
        ln = int.from_bytes(ln_b, "big")
        if not 16 <= ln <= MAX_FRAME:
            raise ValueError("invalid encrypted frame size")
        ct = fin.read(ln)
        if len(ct) != ln:
            raise ValueError("damaged backup")
        try:
            pt = aead.decrypt(nonce, ct, magic + salt + i.to_bytes(8, "big"))
        except Exception:
            raise ValueError("wrong passphrase or damaged backup")
        if not pt:
            if fin.read(1):
                raise ValueError("trailing bytes after authenticated backup terminator")
            break
        fout.write(pt)
        i += 1


def _decrypt_v1(blob, pw):
    """Original single-blob format: MAGIC | salt | nonce | ciphertext."""
    salt, nonce, ct = blob[5:21], blob[21:33], blob[33:]
    try:
        return _cipher(pw, salt).decrypt(nonce, ct, MAGIC_V1)
    except Exception:
        raise ValueError("wrong passphrase or damaged backup")


# ------------------------------------------------------------------ check

def _normalise_expect(expect):
    """Accept one checkpoint, a list of them, or {tenant: [count, head]}."""
    if not expect:
        return []
    if isinstance(expect, dict):
        return [(t, v[0], v[1]) for t, v in expect.items()]
    if isinstance(expect[0], (list, tuple)):
        return [(e[0], e[1], e[2]) for e in expect]
    return [(expect[0], expect[1], expect[2])]


def _verify(db, ring, expect=None, allow_unverified=False, every=False):
    """Shared verification over an open connection (sqlite3 or the PostgreSQL shim)."""
    allkeys = ",".join(k["pub"] for k in ring["keys"].values())   # revoked keys still prove old bytes
    chains = {}
    for r in db.execute("SELECT tenant,seq,sha,receipt FROM events ORDER BY tenant,seq").fetchall():
        tenant, seq, sha, raw = r[0], r[1], r[2], r[3]
        chain = chains.setdefault(tenant, [])
        receipt = json.loads(raw)
        if (seq != len(chain) + 1 or receipt.get("sha256") != sha
                or receipt.get("payload", {}).get("tenant") != tenant):
            raise ValueError("event storage metadata mismatch for " + tenant)
        chain.append(receipt)
    for t, ev in chains.items():
        if not app.verify_events(ev, allkeys, len(ev), ev[-1]["sha256"]):
            raise ValueError("event log broken for " + t)
    covered = {str(e[0]).lower() for e in _normalise_expect(expect)}
    if every and set(chains) - covered:                   # I04
        raise ValueError("no checkpoint for: " + ", ".join(sorted(set(chains) - covered)))
    for tenant, count, head in _normalise_expect(expect):
        ev = chains.get(str(tenant).lower(), [])
        if not 0 < int(count) <= len(ev) or ev[int(count) - 1]["sha256"] != head:
            raise ValueError("backup is older than or differs from the checkpoint for " + str(tenant))
    receipts = [json.loads(r[0]) for q in ("SELECT receipt FROM submissions", "SELECT receipt FROM decisions")
                for r in db.execute(q).fetchall()]
    unverified = sum(not app.verify_receipt(r, allkeys) for r in receipts)
    if unverified and not allow_unverified:
        raise ValueError("%d historical receipt(s) do not verify; restore refused" % unverified)
    return {"events": {t: [len(e), e[-1]["sha256"]] for t, e in chains.items()},
            "receipts": len(receipts), "unverified_receipts": unverified,
            "rewards_inr": db.execute("SELECT COALESCE(SUM(amount_inr),0) FROM ledger").fetchone()[0],
            "revoked_keys": sum(k["revoked"] for k in ring["keys"].values())}


def _verify_and_quarantine_preflights(db, ring, *, postgres=False):
    """Historical evidence is preserved; restored preflight authority is never live.

    This does not depend on the optional historical-receipt override. A previous
    snapshot cannot establish that an authorization is still unused or unrevoked.
    """
    table = ("SELECT 1 FROM information_schema.tables WHERE table_schema=current_schema() "
             "AND table_name='execution_approvals'" if postgres else
             "SELECT 1 FROM sqlite_master WHERE type='table' AND name='execution_approvals'")
    if not db.execute(table).fetchone():
        return {"preflight_records_verified": 0, "preflight_recovery_revoked": 0}
    trusted = ",".join(key["pub"] for key in ring["keys"].values())
    checked = 0
    for rid, tenant, request_json, state, receipt_json, revoked_at in db.execute(
            "SELECT id,tenant,request_json,state,receipt,revoked_at FROM execution_approvals"):
        try:
            req = json.loads(request_json)
            p = req["payload"]
            version = p["schema"].rsplit(".", 1)[-1]
            if (p["schema"] not in ("bugython.workload-request.v1", "bugython.workload-request.v2")
                    or req.get("signing") != "Ed25519" or not app.verify_receipt(req, trusted)
                    or p["id"] != rid or p["tenant"] != tenant
                    or state not in ("pending", "approved", "revoked")
                    or (state == "revoked") != (revoked_at is not None)
                    or (state == "pending" and receipt_json is not None)
                    or (state == "approved" and receipt_json is None)):
                raise ValueError("invalid preflight record")
            if receipt_json is not None:
                receipt = json.loads(receipt_json)
                a = receipt["payload"]
                if (receipt.get("signing") != "Ed25519" or not app.verify_receipt(receipt, trusted)
                        or a["schema"] != "bugython.workload-approval." + version
                        or a["type"] != "workload_authorization"
                        or a["purpose"] != "authorization_preflight_only" or a["executionEnabled"] is not False
                        or a["id"] != rid or a["tenant"] != tenant or a["request_sha256"] != req["sha256"]
                        or a["binding"] != p["binding"] or a["requester_id"] != p["requester_id"]
                        or a["approver_id"] == p["requester_id"]):
                    raise ValueError("invalid preflight receipt linkage")
            checked += 1
        except (TypeError, KeyError, ValueError, AttributeError) as exc:
            raise ValueError("preflight evidence verification failed; restore refused") from exc
    revoked = db.execute("UPDATE execution_approvals SET state='revoked',revoked_at=? "
                         "WHERE state IN ('pending','approved')", (int(time.time()),)).rowcount
    return {"preflight_records_verified": checked, "preflight_recovery_revoked": revoked}


def _quarantine_collaboration_leases(db, *, postgres=False):
    """Restored workflow metadata cannot resurrect a previously consumed lease."""
    table = ("SELECT 1 FROM information_schema.tables WHERE table_schema=current_schema() "
             "AND table_name='bb_task_leases'" if postgres else
             "SELECT 1 FROM sqlite_master WHERE type='table' AND name='bb_task_leases'")
    if not db.execute(table).fetchone():
        return {"collaboration_recovery_revoked": 0}
    now = time.time()
    db.execute("UPDATE bb_tasks SET state='blocked',updated=? WHERE state='in_progress'", (now,))
    revoked = db.execute("UPDATE bb_task_leases SET token_hash='',expires=0,updated=? "
                         "WHERE token_hash<>''", (now,)).rowcount
    return {"collaboration_recovery_revoked": revoked}


def check(db_path, ring, expect=None, allow_unverified=False, every=False):
    """Integrity of a restored SQLite database. Raises ValueError; returns a report."""
    db = sqlite3.connect(db_path)
    try:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("database integrity check failed")
        report = _verify(db, ring, expect, allow_unverified, every)
        with db:                                          # old logins and approvals must not come back
            report.update(_verify_and_quarantine_preflights(db, ring))
            report.update(_quarantine_collaboration_leases(db))
            db.execute("DELETE FROM sessions")
        return report
    finally:
        db.close()


# ------------------------------------------------------------------ SQLite backup

def backup_sqlite(db_path, key_base, out, pw):
    """Write one encrypted backup file (0600, never overwrites)."""
    if not os.path.exists(db_path) or not os.path.exists(key_base + ".ring"):
        raise ValueError("database or keyring not found")
    with tempfile.TemporaryDirectory() as d:
        snap = os.path.join(d, "snap")
        src, dst = sqlite3.connect(db_path), sqlite3.connect(snap)
        try:
            src.backup(dst)                               # consistent snapshot while the server runs
        finally:
            src.close(); dst.close()
        with keys.locked(key_base), open(key_base + ".ring", "rb") as f:
            ring = f.read()                               # read after the DB: has every signing key
        plain = os.path.join(d, "plain")
        with open(plain, "wb") as fout:
            fout.write(len(ring).to_bytes(4, "big"))
            fout.write(ring)
            with open(snap, "rb") as fin:                 # streamed, not loaded whole
                shutil.copyfileobj(fin, fout, CHUNK)
        if os.path.exists(out):
            raise FileExistsError(out)
        tmp = out + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as fout, open(plain, "rb") as fin:
            _encrypt_stream(fin, fout, pw)
            fout.flush(); os.fsync(fout.fileno())
        os.replace(tmp, out)          # a crash mid-backup never leaves a partial file at `out`
    return {"file": out, "bytes": os.path.getsize(out), "sha256": _sha256(out)}


def _install(tmp_db, ring_bytes, db_path, ring_path):
    """Install ring + db; if the second rename fails, remove the first (G03)."""
    fd, tmp_ring = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(ring_path)), suffix=".ring.tmp")
    with os.fdopen(fd, "wb") as f:
        f.write(ring_bytes); f.flush(); os.fsync(f.fileno())
    os.chmod(tmp_ring, 0o600)
    os.chmod(tmp_db, 0o600)
    installed = []
    marker = db_path + ".restoring"                       # I03: survives a kill between the renames
    with open(marker, "x") as f:
        f.write(os.path.abspath(ring_path)); f.flush(); os.fsync(f.fileno())
    try:
        os.replace(tmp_ring, ring_path); installed.append(ring_path)
        os.replace(tmp_db, db_path); installed.append(db_path)
        os.remove(marker)
    except Exception:
        for p in installed:                               # roll back whatever was already moved
            try: os.remove(p)
            except OSError: pass
        try: os.remove(tmp_ring)
        except OSError: pass
        os.remove(marker)
        raise


def _recover(db_path, ring_path):
    """Undo a restore that was killed part-way. Only removes files that restore itself was installing."""
    parent, name = os.path.split(os.path.abspath(db_path))
    for stale in glob.glob(os.path.join(glob.escape(parent), glob.escape(".bbrestore-" + name + "-") + "*")):
        shutil.rmtree(stale)                              # may hold a decrypted snapshot
    marker = db_path + ".restoring"
    if os.path.exists(marker):
        with open(marker) as f:
            if f.read() not in ("", os.path.abspath(ring_path)):
                raise ValueError("an interrupted restore used a different key path")
        for p in (db_path, ring_path, marker):
            if os.path.exists(p):
                os.remove(p)


def restore_sqlite(src, db_path, key_base, pw, expect=None,
                   require_checkpoint=True, allow_unverified=False):
    """Decrypt, verify, then install into a fresh location. Returns a report."""
    with keys.locked(key_base):                           # released by the OS if we die
        _recover(db_path, key_base + ".ring")
        return _restore_sqlite(src, db_path, key_base, pw, expect, require_checkpoint, allow_unverified)


def _restore_sqlite(src, db_path, key_base, pw, expect, require_checkpoint, allow_unverified):
    ring_path = key_base + ".ring"
    if os.path.exists(db_path) or os.path.exists(ring_path):
        raise ValueError("refusing to overwrite an existing database or keyring")
    if require_checkpoint and not expect:
        raise ValueError("an independent checkpoint (tenant, count, head) is required "
                         "(pass require_checkpoint=False to skip it explicitly)")
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(db_path)),
                                     prefix=".bbrestore-" + os.path.basename(db_path) + "-") as d:
        plain = os.path.join(d, "plain")
        with open(src, "rb") as fin, open(plain, "wb") as fout:
            magic = fin.read(5)
            if magic == MAGIC:
                fin.seek(0)
                _decrypt_stream(fin, fout, pw)
            elif magic == MAGIC_V1:                       # legacy single-blob backup
                fout.write(_decrypt_v1(magic + fin.read(), pw))
            else:
                raise ValueError("not a backup file")
        with open(plain, "rb") as fin:
            size = fin.read(4)
            n = int.from_bytes(size, "big")
            if len(size) != 4 or not 0 < n <= MAX_KEYRING:
                raise ValueError("invalid backup keyring size")
            raw_ring = fin.read(n)
            if len(raw_ring) != n:
                raise ValueError("truncated backup keyring")
            ring = json.loads(raw_ring)
            db_tmp = os.path.join(d, "s")
            with open(db_tmp, "wb") as fout:              # stream the rest (the database)
                shutil.copyfileobj(fin, fout, CHUNK)
        report = check(db_tmp, ring, expect, allow_unverified, require_checkpoint)   # before install
        _install(db_tmp, json.dumps(ring).encode(), db_path, ring_path)
        return report


# ------------------------------------------------------------------ PostgreSQL (encrypted dump + signed manifest)

MANIFEST = "manifest.json"


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def _pg_bin(name):
    try:
        import pgserver
        p = os.path.join(os.path.dirname(pgserver.__file__), "pginstall", "bin", name)
        if os.path.exists(p):
            return p
    except Exception:
        pass
    return name


def _with_db(url, dbname):
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, "/" + dbname, parts.query, parts.fragment))


def verify_backup(backup_dir, pw):
    """Authenticate the manifest (HMAC), then re-hash every file it names."""
    with open(os.path.join(backup_dir, MANIFEST), encoding="utf-8") as fh:
        m = json.load(fh)
    formats = {"bb-backup-v2": "keyring.ring", "bb-backup-v3": "keyring.enc"}
    if m.get("format") not in formats or m.get("kind") != "postgres":
        raise ValueError("unknown backup format")
    if set(m.get("files", {})) != {"db.dump.enc", formats[m["format"]]}:
        raise ValueError("invalid backup file inventory")
    _, mac_key = _keys(pw, bytes.fromhex(m["salt"]))
    if not hmac.compare_digest(_mac(mac_key, m), str(m.get("mac"))):
        raise ValueError("manifest authentication failed (wrong passphrase or altered manifest)")
    for name, meta in m["files"].items():
        path = os.path.join(backup_dir, name)
        if not os.path.isfile(path) or os.path.islink(path) or os.path.getsize(path) != meta["bytes"] or _sha256(path) != meta["sha256"]:
            raise ValueError("backup file changed or missing: " + name)
    return m


def backup_postgres(url, key_base, out_dir, pw):
    """Encrypted pg_dump + keyring + HMAC-signed manifest."""
    os.makedirs(out_dir, mode=0o700, exist_ok=True)
    if os.listdir(out_dir):
        raise ValueError("backup directory must be empty")
    with tempfile.TemporaryFile() as err:                 # I05: dump is piped, never written in the clear
        proc = subprocess.Popen([_pg_bin("pg_dump"), "-Fc", url], stdout=subprocess.PIPE, stderr=err)

        class Checked:
            def read(self, n):
                data = proc.stdout.read(n)
                if not data and proc.wait():
                    raise ValueError("pg_dump failed")
                return data
        try:
            with open(os.path.join(out_dir, "db.dump.enc"), "xb") as fout:
                _encrypt_stream(Checked(), fout, pw)
        finally:
            proc.stdout.close(); proc.wait()
    with keys.locked(key_base):
        with open(key_base + ".ring", "rb") as source:
            raw_ring = source.read(MAX_KEYRING + 1)
        if not 0 < len(raw_ring) <= MAX_KEYRING:
            raise ValueError("invalid backup keyring size")
        with os.fdopen(os.open(os.path.join(out_dir, "keyring.enc"),
                              os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as fout:
            _encrypt_stream(io.BytesIO(raw_ring), fout, pw)
    salt = os.urandom(16)
    _, mac_key = _keys(pw, salt)
    m = {"format": "bb-backup-v3", "kind": "postgres", "created": time.time(), "salt": salt.hex(), "files": {}}
    for f in ("db.dump.enc", "keyring.enc"):
        p = os.path.join(out_dir, f)
        m["files"][f] = {"sha256": _sha256(p), "bytes": os.path.getsize(p)}
    m["mac"] = _mac(mac_key, m)
    with open(os.path.join(out_dir, MANIFEST), "x", encoding="utf-8") as fh:
        json.dump(m, fh, indent=1)
    return m


def _read_pg_keyring(directory, manifest, pw):
    # Legacy v2 backups are historical: restore remains supported, but no
    # confidentiality is claimed for their separately stored plaintext ring.
    encrypted = manifest["format"] == "bb-backup-v3"
    path = os.path.join(directory, "keyring.enc" if encrypted else "keyring.ring")
    with open(path, "rb") as fh:
        data = fh.read(MAX_KEYRING + 4097)
    if len(data) > MAX_KEYRING + 4096:
        raise ValueError("backup keyring exceeds size limit")
    if encrypted:
        output = io.BytesIO()
        _decrypt_stream(io.BytesIO(data), output, pw)
        data = output.getvalue()
    if not 0 < len(data) <= MAX_KEYRING:
        raise ValueError("invalid backup keyring size")
    return data


def _check_pg(url, ring, expect=None, allow_unverified=False, every=False):
    store = app.Store(url)
    try:
        report = _verify(store.db, ring, expect, allow_unverified, every)
        with store.db:
            report.update(_verify_and_quarantine_preflights(store.db, ring, postgres=True))
            report.update(_quarantine_collaboration_leases(store.db, postgres=True))
            store.db.execute("DELETE FROM sessions")
        return report
    finally:
        store.db.close()


def restore_postgres(url, backup_dir, new_db, pw, expect=None, allow_unverified=False,
                     key_base=None, require_checkpoint=True):
    """Restore database and keyring into locations that do not exist yet."""
    if not re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", new_db):
        raise ValueError("invalid database name")
    if require_checkpoint and not expect:                 # I01
        raise ValueError("an independent checkpoint is required")
    if not key_base or os.path.exists(key_base + ".ring"):
        raise ValueError("key_base must name a keyring that does not exist yet")   # I02
    manifest = verify_backup(backup_dir, pw)
    raw = _read_pg_keyring(backup_dir, manifest, pw)
    ring = json.loads(raw)

    def psql(sql):
        subprocess.run([_pg_bin("psql"), _with_db(url, "postgres"), "-v", "ON_ERROR_STOP=1", "-c", sql],
                       check=True, capture_output=True, text=True)

    psql("CREATE DATABASE " + new_db)                     # fails if it already exists
    target = _with_db(url, new_db)
    try:
        with tempfile.TemporaryFile() as err:
            proc = subprocess.Popen([_pg_bin("pg_restore"), "--no-owner", "--exit-on-error", "-d", target],
                                    stdin=subprocess.PIPE, stderr=err)
            try:
                with open(os.path.join(backup_dir, "db.dump.enc"), "rb") as fin:
                    _decrypt_stream(fin, proc.stdin, pw)  # I05
                proc.stdin.close()
                if proc.wait():
                    raise ValueError("pg_restore failed")
            finally:
                if proc.poll() is None:
                    proc.kill(); proc.wait()
        report = _check_pg(target, ring, expect, allow_unverified, require_checkpoint)
        report["legacy_plaintext_keyring"] = manifest["format"] == "bb-backup-v2"
        os.makedirs(os.path.dirname(os.path.abspath(key_base)), mode=0o700, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(key_base)), suffix=".ring.tmp")
        with os.fdopen(fd, "wb") as f:
            f.write(raw); f.flush(); os.fsync(f.fileno())
        try:
            os.link(tmp, key_base + ".ring")              # atomic, never overwrites
        finally:
            os.remove(tmp)
        return report
    except BaseException:
        psql("DROP DATABASE " + new_db + " WITH (FORCE)")
        raise


# ------------------------------------------------------------------ CLI
if __name__ == "__main__":
    # backup FILE | restore FILE [TENANT COUNT HEAD]
    try:
        cmd, path, *rest = sys.argv[1:]
        pw = os.environ.get("BUGYTHON_BACKUP_PASS") or os.environ.get("BUGBOUNTYTHON_BACKUP_PASS", "")
        if cmd == "backup" and not rest:
            print(json.dumps(backup_sqlite(app.DB_PATH, app.KEY_PATH, path, pw)))
        elif cmd == "restore" and len(rest) in (0, 3):
            print(json.dumps(restore_sqlite(path, app.DB_PATH, app.KEY_PATH, pw, rest or None), indent=2))
        else:
            raise ValueError(__doc__)
    except (ValueError, OSError) as e:
        sys.exit(str(e))
