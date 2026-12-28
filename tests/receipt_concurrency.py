#!/usr/bin/env python3
"""Deterministic benign receipt-chain concurrency drill; disposable database only.

The optional --postgres mode starts a fresh local pgserver database. Never
connects to an application or accepts an external database URL.
"""
import argparse
import concurrent.futures
import os
import pathlib
import sys
import tempfile
import threading
import time
import json

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))
import app

def run(count, workers, postgres=False):
    with tempfile.TemporaryDirectory(prefix="bugython-receipt-drill-") as tmp:
        app.KEY_PATH = str(pathlib.Path(tmp) / "receipt.key")
        os.environ["BUGYTHON_KEY_PASS"] = "disposable-drill-key-passphrase"
        backend = "postgresql" if postgres else "sqlite"
        server = None
        if postgres:
            import pgserver
            # pgserver manages its own lifecycle at process exit; keep the
            # disposable data directory outside our temporary key directory.
            server = pgserver.get_server(tempfile.mkdtemp(prefix="bugython-receipt-pg-"))
            target = server.get_uri()
        else:
            target = str(pathlib.Path(tmp) / "drill.db")
        initial = app.Store(target)
        app.public_hex()
        initial.db.commit()
        # Every worker owns a connection. The barrier starts independent
        # transactions against the same previously empty tenant.
        barrier = threading.Barrier(workers, timeout=60)
        tenant = "receipt-drill.invalid"
        setup_lock = threading.Lock()
        def worker(index):
            # Store initializes schema; serialize this one-time setup only.
            with setup_lock:
                db = app.Store(target)
            if not postgres:
                db.db.execute("PRAGMA busy_timeout=60000")
            db.db.commit()
            barrier.wait()
            written = 0
            for n in range(index, count, workers):
                with db.db:
                    db.db.execute("BEGIN IMMEDIATE")
                    db.emit(tenant, {"type":"program_created","event_schema":"bugython.event.v1",
                        "challenge":"fixture-%d"%n,"actor_id":1,"subject_sha256":app.hashlib.sha256(str(n).encode()).hexdigest(),
                        "receipt_id":f"{n:032x}", "actor_type":"human", "delegation_chain":[],
                        "timestamp":int(time.time()), "hash_alg":"sha256", "evidence_refs":[],
                        "scope_token_hash":None, "policy_decision":"pending_scope_review"})
                written += 1
            return written
        start = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            committed = sum(pool.map(worker, range(workers)))
        elapsed = time.perf_counter() - start
        actual, head = initial.event_head(tenant)
        valid = app.verify_events_iter(initial.iter_events(tenant), app.public_hex(), actual, head, expected_tenant=tenant)
        distinct = initial.db.execute("SELECT COUNT(DISTINCT sha) FROM events WHERE tenant=?", (tenant,)).fetchone()[0]
        if committed != count or actual != count or distinct != count or not valid:
            raise RuntimeError("receipt concurrency qualification failed")
        return {"backend":backend,"requested":count,"committed":committed,"distinct":distinct,
                "workers":workers,"seconds":round(elapsed,3),"events_per_second":round(count/elapsed,2),
                "valid_chain":valid,"fixture_only":True}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", type=int, default=1000)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--postgres", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.workers <= min(32, args.events) or not 1 <= args.events <= 10000:
        parser.error("invalid bounded drill size")
    print(json.dumps(run(args.events,args.workers,args.postgres),sort_keys=True))
