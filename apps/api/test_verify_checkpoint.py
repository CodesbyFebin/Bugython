"""Offline checkpoint verification with separately supplied public pins."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import app
import checkpoints
import verify


class OfflineCheckpoint(unittest.TestCase):
    def setUp(self):
        storage = tempfile.TemporaryDirectory()
        self.addCleanup(storage.cleanup)
        self.root = Path(storage.name)
        old_key = app.KEY_PATH
        app.KEY_PATH = str(self.root / "signing")
        self.addCleanup(setattr, app, "KEY_PATH", old_key)
        os.environ.setdefault("BUGYTHON_KEY_PASS", "offline-checkpoint-test")
        self.store = app.Store(str(self.root / "db"))
        self.addCleanup(self.store.db.close)
        self.tenant = "test@example.test"
        self.user = {"id": 1, "tenant": self.tenant, "role": "sponsor"}
        for i in range(2):
            with self.store.db:
                self.store.db.execute("BEGIN IMMEDIATE")
                self.store.emit(self.tenant, {"type": "authorization", "challenge": str(i)})
            if i == 0:
                app.rotate_key()
        self.bundle = {"events": list(self.store.iter_events(self.tenant))}
        self.checkpoint = checkpoints.create(self.store, self.user, {})[1]
        self.keys = {"keys": [{"pub": k["pub"], "revoked": k["revoked"]}
                             for k in app.keys.load(app.KEY_PATH)["keys"].values()]}

    def verify(self, bundle=None, checkpoint=None, keys=None, tenant=None):
        return verify.verify_checkpoint_bundle(self.bundle if bundle is None else bundle,
                                               self.checkpoint if checkpoint is None else checkpoint,
                                               self.keys if keys is None else keys,
                                               self.tenant if tenant is None else tenant)

    def test_rotated_historical_keys_and_checkpoint_receipt(self):
        self.assertTrue(self.verify())
        self.assertTrue(self.verify(checkpoint=self.checkpoint["receipt"]))

    def test_truncation_tampering_and_wrong_tenant(self):
        self.assertFalse(self.verify(bundle={"events": self.bundle["events"][:1]}))
        bad = copy.deepcopy(self.bundle)
        bad["events"][0]["payload"]["challenge"] = "tampered"
        self.assertFalse(self.verify(bundle=bad))
        self.assertFalse(self.verify(tenant="another@example.test"))

    def test_wrong_revoked_and_empty_pins(self):
        for keys in ({"keys": []}, {"keys": [{"pub": "f"*64, "revoked": False}]},
                     {"keys": [dict(k, revoked=True) for k in self.keys["keys"]]}):
            self.assertFalse(self.verify(keys=keys))

    def test_checkpoint_wrapper_binding(self):
        c = copy.deepcopy(self.checkpoint)
        c["count"] = 0
        self.assertFalse(self.verify(checkpoint=c))
        c = copy.deepcopy(self.checkpoint)
        c["receipt"]["signing"] = "unknown"
        self.assertFalse(self.verify(checkpoint=c))
        bad = copy.deepcopy(self.bundle)
        bad["events"][0]["signing"] = "unknown"
        self.assertFalse(self.verify(bundle=bad))

    def test_new_merkle_checkpoint_and_historical_rootless_checkpoint(self):
        self.assertTrue(self.verify())
        c = copy.deepcopy(self.checkpoint["receipt"])
        c["payload"]["merkle_root"] = "0" * 64
        c["sha256"], c["signature"] = app.sign(c["payload"])
        self.assertFalse(self.verify(checkpoint=c))
        del c["payload"]["merkle_root"]
        c["sha256"], c["signature"] = app.sign(c["payload"])
        self.assertFalse(self.verify(checkpoint=c))  # incomplete new anchor
        del c["payload"]["anchor_day"]
        del c["payload"]["merkle_alg"]
        c["sha256"], c["signature"] = app.sign(c["payload"])
        self.assertTrue(self.verify(checkpoint=c))

    def test_cli_is_offline_and_fails_invalid_input(self):
        for name, value in (("bundle", self.bundle), ("checkpoint", self.checkpoint), ("keys", self.keys)):
            (self.root / name).write_text(json.dumps(value))
        command = [sys.executable, str(Path(verify.__file__).resolve()), "checkpoint",
                   "bundle", "checkpoint", "keys", self.tenant]
        # The verifier has no keyring/passphrase dependency; all keys are supplied.
        env = {k: v for k, v in os.environ.items() if k not in ("BUGYTHON_KEY_PASS", "BUGBOUNTYTHON_KEY_PASS")}
        env["BUGYTHON_KEY"] = str(self.root / "nonexistent-keyring")
        result = subprocess.run(command, cwd=self.root, env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout.strip()), (0, "VALID"))
        self.assertFalse((self.root / "nonexistent-keyring.ring").exists())
        (self.root / "bundle").write_text('{"events":[],"events":[]}')
        result = subprocess.run(command, cwd=self.root, env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout.strip()), (1, "INVALID"))
