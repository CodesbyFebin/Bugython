"""ReceiptChain regressions: real database transactions and historical receipts."""
import concurrent.futures
import json
import os
import tempfile
import threading
import unittest

import app
import backup
import checkpoints


class ReceiptChain(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "db")
        self.old_key = app.KEY_PATH
        app.KEY_PATH = self.path + ".key"
        self.addCleanup(setattr, app, "KEY_PATH", self.old_key)
        os.environ.setdefault("BUGYTHON_KEY_PASS", "receipt-chain-test")
        self.s = app.Store(self.path)
        self.addCleanup(self.s.db.close)
        self.tenant = "receipt-chain@example.test"
        self.user = {"id": 1, "tenant": self.tenant, "role": "sponsor"}

    def append(self, n=1, tenant=None):
        with self.s.db:
            self.s.db.execute("BEGIN IMMEDIATE")
            for i in range(n):
                self.s.emit(tenant or self.tenant, {"type": "authorization", "challenge": str(i)})

    def checkpoint(self):
        status, c = checkpoints.create(self.s, self.user, {})
        self.assertEqual(status, 201)
        return c

    def verdict(self, c):
        return checkpoints.verify(self.s, self.user, c["id"])[1]

    def test_1000_concurrent_appends_from_independent_connections(self):
        # Open connections sequentially before the race (the suite prepares
        # schema on construction). Each worker starts its own transaction.
        stores = [app.Store(self.path) for _ in range(8)]
        for store in stores:
            self.addCleanup(store.db.close)
        barrier = threading.Barrier(len(stores))

        def worker(index):
            db = stores[index]
            barrier.wait(timeout=30)
            for i in range(125):
                with db.db:
                    db.db.execute("BEGIN IMMEDIATE")
                    db.emit(self.tenant, {"type": "authorization", "challenge": f"{index}:{i}"})

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(worker, range(8)))
        events = list(self.s.iter_events(self.tenant))
        self.assertEqual(len(events), 1000)
        self.assertEqual(len({r["payload"]["challenge"] for r in events}), 1000)
        self.assertTrue(app.verify_events(events, None, 1000, events[-1]["sha256"]))
        self.assertEqual(self.s.event_head(self.tenant), (1000, events[-1]["sha256"]))

    def test_rollback_releases_append_and_preserves_other_tenant(self):
        self.append(1)
        self.append(1, "other@example.test")
        old = self.s.event_head(self.tenant)
        with self.assertRaises(RuntimeError):
            with self.s.db:
                self.s.db.execute("BEGIN IMMEDIATE")
                self.s.emit(self.tenant, {"type": "authorization", "challenge": "rolled-back"})
                raise RuntimeError("rollback fixture")
        self.assertEqual(self.s.event_head(self.tenant), old)
        self.append(1)
        self.assertEqual(self.s.event_head(self.tenant)[0], 2)
        self.assertEqual(self.s.event_head("other@example.test")[0], 1)

    def test_old_receipts_verify_after_key_rotation(self):
        self.append()
        first = self.checkpoint()
        old = self.s.event_head(self.tenant)[1]
        app.rotate_key()
        self.append()
        events = list(self.s.iter_events(self.tenant))
        self.assertEqual(events[0]["sha256"], old)
        self.assertNotEqual(events[0]["payload"]["kid"], events[1]["payload"]["kid"])
        self.assertTrue(app.verify_events(events, None, 2, events[-1]["sha256"]))
        self.assertTrue(self.verdict(first)["valid"])

    def test_checkpoint_detects_earlier_payload_tampering_without_head_change(self):
        self.append(3)
        c = self.checkpoint()
        old = self.s.event_head(self.tenant)
        rec = next(self.s.iter_events(self.tenant))
        rec["payload"]["challenge"] = "altered"
        with self.s.db:
            self.s.db.execute("UPDATE events SET receipt=? WHERE tenant=? AND seq=1",
                              (json.dumps(rec), self.tenant))
        self.assertEqual(self.s.event_head(self.tenant), old)
        self.assertFalse(self.verdict(c)["valid"])
        with self.assertRaises(ValueError):
            self.checkpoint()

    def test_checkpoint_detects_storage_digest_mismatch_and_gap(self):
        self.append(3)
        c = self.checkpoint()
        with self.s.db:
            self.s.db.execute("UPDATE events SET sha=? WHERE tenant=? AND seq=1",
                              ("f" * 64, self.tenant))
        self.assertFalse(self.verdict(c)["valid"])
        with self.s.db:
            self.s.db.execute("DELETE FROM events WHERE tenant=? AND seq=1", (self.tenant,))
        self.assertFalse(self.verdict(c)["valid"])

    def test_backup_rejects_storage_metadata_mismatch(self):
        self.append(2)
        ring = app.keys.load(app.KEY_PATH)
        self.assertEqual(backup._verify(self.s.db, ring)["events"][self.tenant][0], 2)
        with self.s.db:
            self.s.db.execute("UPDATE events SET sha=? WHERE tenant=? AND seq=1",
                              ("0" * 64, self.tenant))
        with self.assertRaisesRegex(ValueError, "storage metadata mismatch"):
            backup._verify(self.s.db, ring)

    def test_malformed_checkpoint_json_fails_closed(self):
        self.append()
        c = self.checkpoint()
        with self.s.db:
            self.s.db.execute("UPDATE checkpoints SET receipt=? WHERE id=?", ("{", c["id"]))
        self.assertFalse(self.verdict(c)["valid"])

    def test_empty_checkpoint_and_agentgit_history(self):
        empty = self.checkpoint()
        self.assertTrue(self.verdict(empty)["valid"])
        # Existing local-Git event type emitted by agentgit.py, not execution.
        with self.s.db:
            self.s.db.execute("BEGIN IMMEDIATE")
            rec = self.s.emit(self.tenant, {"type": "agentgit_merge", "pull_id": "test",
                             "repo_id": "test", "commit": "a" * 40, "strategy": "merge", "actor": 1})
        self.assertTrue(app.verify_events([rec], None, 1, rec["sha256"]))
        self.assertTrue(self.verdict(empty)["valid"])
        self.assertTrue(self.verdict(self.checkpoint())["valid"])

    def test_signed_wrong_type_checkpoint_rejected(self):
        self.append()
        c = self.checkpoint()
        rec = c["receipt"]
        rec["payload"]["type"] = "authorization"
        dig, sig = app.sign(rec["payload"])
        rec.update(sha256=dig, signature=sig)
        with self.s.db:
            self.s.db.execute("UPDATE checkpoints SET receipt=? WHERE id=?", (json.dumps(rec), c["id"]))
        self.assertFalse(self.verdict(c)["valid"])
