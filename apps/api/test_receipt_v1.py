"""Additive receipt events and signed checkpoints; real platform keyring."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import app
import test_security as base

class ReceiptEvents(base.Sec):
    def checkpoint(self):
        st, cp = self.q("/checkpoints", {}, self.sp)
        self.assertEqual(st, 201, cp)
        return cp

    def test_versioned_creation_opt_in_and_offline_verification(self):
        before = self.s.export("sp@x.io")["events"]
        sp = self.s.user_for_token(self.sp)
        with patch.dict(os.environ, {"BUGYTHON_RECEIPT_EVENTS_V1": "1"}):
            self.s.create_challenge(sp, "receipt-fixture", "Harmless fixture", "Web", "lab.test", 0)
        ev = self.s.export("sp@x.io")["events"]
        self.assertEqual(ev[:-1], before)
        self.assertEqual(ev[-1]["payload"]["type"], "program_created")
        self.assertEqual(ev[-1]["payload"]["event_schema"], "bugython.event.v1")
        self.assertNotIn("scope", ev[-1]["payload"])
        self.assertTrue(app.verify_events(ev, None, len(ev), ev[-1]["sha256"]))
        app.rotate_key()
        cp = self.checkpoint()
        self.assertIn("merkle_root", cp["receipt"]["payload"])
        pins = [k["pub"] for k in app.keys.load(app.KEY_PATH)["keys"].values() if not k["revoked"]]
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            for name,value in (("export",{"events":ev}),("checkpoint",cp["receipt"]),("keys",pins)):
                (d/name).write_text(json.dumps(value))
            cli = pathlib.Path(__file__).resolve().parents[1]/"verifier"/"osrp"/"cli.py"
            run = subprocess.run([sys.executable,str(cli),"verify-platform-export",str(d/"export"),str(d/"checkpoint"),
                                str(d/"keys"),"--tenant","sp@x.io"],capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertTrue(json.loads(run.stdout)["merkle_bound"])

    def test_v1_human_intake_and_decision_are_bound_to_scope_and_subject(self):
        with patch.dict(os.environ, {"BUGYTHON_RECEIPT_EVENTS_V1": "1"}):
            report=self.report("v1 harmless report")
            st, decision=self.decide(report["id"],0)
            self.assertEqual(st,200,decision)
        ev=self.s.export("sp@x.io")["events"]
        submission, verdict=ev[-2:]
        a,b=submission["payload"],verdict["payload"]
        self.assertEqual(a["event_schema"],"bugython.event.v1")
        self.assertEqual(b["event_schema"],"bugython.event.v1")
        self.assertEqual(a["scope_token_hash"],a["authorization_sha256"])
        self.assertEqual(b["scope_token_hash"],a["scope_token_hash"])
        self.assertEqual(b["evidence_refs"],[submission["sha256"]])
        self.assertEqual(b["policy_decision"],"human_validated")
        self.assertNotEqual(a["receipt_id"],b["receipt_id"])
        self.assertTrue(app.verify_events(ev,None,len(ev),ev[-1]["sha256"]))
        cp=self.checkpoint()
        pins=[k["pub"] for k in app.keys.load(app.KEY_PATH)["keys"].values() if not k["revoked"]]
        with tempfile.TemporaryDirectory() as d:
            d=pathlib.Path(d)
            for name,value in (("export",{"events":ev}),("checkpoint",cp["receipt"]),("keys",pins)):
                (d/name).write_text(json.dumps(value))
            cli=pathlib.Path(__file__).resolve().parents[1]/"verifier"/"osrp"/"cli.py"
            run=subprocess.run([sys.executable,str(cli),"verify-platform-export",str(d/"export"),str(d/"checkpoint"),
                                str(d/"keys"),"--tenant","sp@x.io"],capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        # Re-sign a wrong decision scope: signature validity is not enough.
        bad=dict(b,scope_token_hash="f"*64)
        dig,sig=app.sign(bad)
        self.assertFalse(app.verify_events(ev[:-1]+[{"payload":bad,"sha256":dig,"signature":sig,"signing":"Ed25519"}],
                                          None,len(ev),dig))

    def test_checkpoint_rejects_earlier_corruption_even_if_head_unchanged(self):
        self.report("test fixture")
        cp=self.checkpoint()
        raw=self.s.db.execute("SELECT receipt FROM events WHERE tenant=? AND seq=1",("sp@x.io",)).fetchone()[0]
        r=json.loads(raw); r["payload"]["challenge"]="changed"
        self.s.db.execute("UPDATE events SET receipt=? WHERE tenant=? AND seq=1",(json.dumps(r),"sp@x.io"))
        self.s.db.commit()
        st,v=self.q("/checkpoints/%d/verify"%cp["id"],{},self.sp)
        self.assertEqual(st,200)
        self.assertFalse(v["valid"])
        self.assertEqual(self.q("/checkpoints",{},self.sp)[0],400)

    def test_unknown_event_schema_rejected(self):
        with self.s.db:
            self.s.db.execute("BEGIN IMMEDIATE")
            self.s.emit("sp@x.io",{"type":"program_created","event_schema":"unknown","actor_id":1,"challenge":"fixture","subject_sha256":"b"*64})
        ev=self.s.export("sp@x.io")["events"]
        self.assertFalse(app.verify_events(ev,None,len(ev),ev[-1]["sha256"]))

# Do not duplicate the inherited security suite.
for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(ReceiptEvents,_n,None)
