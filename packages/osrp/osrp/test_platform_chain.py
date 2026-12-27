import copy
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

from osrp.receipt import canonical, ed25519_public_key, ed25519_sign, ed25519_verify, make_receipt, verify_receipt, keygen, evaluate_scope
from osrp.platform_chain import verify_export, load_json
from osrp.trust import TrustStore, rotation_receipt, merkle_root

class PlatformChain(unittest.TestCase):
    def setUp(self):
        self.old = b'A' * 32
        self.new = b'B' * 32
        self.pins = [ed25519_public_key(k).hex() for k in (self.old,self.new)]
        self.tenant = "fixture-tenant"
        self.events = []

    def sign(self, payload, seed):
        payload = dict(payload,v=2,kid=ed25519_public_key(seed).hex()[:16])
        raw = canonical(payload)
        return {"payload":payload,"sha256":hashlib.sha256(raw).hexdigest(),"signature":ed25519_sign(seed,raw).hex(),"signing":"Ed25519"}

    def event(self, kind, seed, **fields):
        r=self.sign(dict(fields,type=kind,tenant=self.tenant,seq=len(self.events)+1,
            prev_event=self.events[-1]["sha256"] if self.events else "GENESIS"),seed)
        self.events.append(r)
        return r

    def checkpoint(self, **fields):
        p={"type":"checkpoint","tenant":self.tenant,"count":len(self.events),
           "head":self.events[-1]["sha256"] if self.events else "GENESIS","created":100}
        p.update(fields)
        return self.sign(p,self.new)

    def populated(self):
        self.event("program_created",self.old,event_schema="bugython.event.v1",actor_id=1,challenge="fixture",subject_sha256="a"*64)
        a=self.event("authorization",self.old,challenge="fixture")
        r=self.event("submission",self.new,authorization_sha256=a["sha256"])
        self.event("decision",self.new,submission_sha256=r["sha256"])
        return self.checkpoint(merkle_root=merkle_root([r["sha256"] for r in self.events]))

    def check(self, checkpoint, events=None, keys=None, tenant=None):
        return verify_export({"events":self.events if events is None else events},
            checkpoint,self.pins if keys is None else keys,self.tenant if tenant is None else tenant)

    def test_rotation_and_merkle_and_legacy_checkpoint(self):
        cp=self.populated()
        result=self.check(cp)
        self.assertTrue(result["valid"],result)
        self.assertTrue(result["merkle_bound"])
        self.assertFalse(result["independent_custody_verified"])
        old=self.check(self.checkpoint())
        self.assertTrue(old["valid"])
        self.assertFalse(old["merkle_bound"])

    def test_truncation_reordering_and_tampering(self):
        cp=self.populated()
        for events in (self.events[:-1],list(reversed(self.events)),self.events+[self.events[-1]]):
            self.assertFalse(self.check(cp,events)["valid"])
        changed=copy.deepcopy(self.events); changed[1]["payload"]["challenge"]="changed"
        self.assertFalse(self.check(cp,changed)["valid"])
        self.assertFalse(self.check(self.checkpoint(merkle_root="a"*64))["valid"])

    def test_unknown_trust_wrong_tenant_and_empty_snapshot(self):
        self.assertTrue(self.check(self.checkpoint())["valid"])
        cp=self.populated()
        for keys in ([],[self.pins[1]],[self.pins[0]],self.pins+self.pins):
            self.assertFalse(self.check(cp,keys=keys)["valid"])
        self.assertFalse(self.check(cp,tenant="another")["valid"])

    def test_unknown_event_schema_and_relationship(self):
        self.event("program_created",self.old,event_schema="unknown",actor_id=1,challenge="fixture",subject_sha256="a"*64)
        self.assertFalse(self.check(self.checkpoint())["valid"])
        self.events.clear()
        self.event("submission",self.old,authorization_sha256="a"*64)
        self.assertFalse(self.check(self.checkpoint())["valid"])

    def test_cli_and_input_validation(self):
        cp=self.populated()
        with tempfile.TemporaryDirectory() as d:
            d=pathlib.Path(d)
            for name,value in (("export",{"events":self.events}),("checkpoint",cp),("keys",self.pins)):
                (d/name).write_text(json.dumps(value))
            cmd=[sys.executable,str(pathlib.Path(__file__).with_name("cli.py")),"verify-platform-export",
                 str(d/"export"),str(d/"checkpoint"),str(d/"keys"),"--tenant",self.tenant]
            run=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertTrue(json.loads(run.stdout)["valid"])
            (d/"export").write_text('{"events":[],"events":[]}')
            with self.assertRaises(ValueError): load_json(d/"export")
            run=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(run.returncode,1)

    def test_reference_signature_rejects_malformed_points_and_algorithm(self):
        msg=b"harmless verification fixture"
        pub=ed25519_public_key(self.old); sig=ed25519_sign(self.old,msg)
        self.assertTrue(ed25519_verify(pub,msg,sig))
        self.assertFalse(ed25519_verify(bytes(32),msg,sig))
        self.assertFalse(ed25519_verify(pub,msg,bytes(32)+sig[32:]))
        r=make_receipt("checkpoint",self.old.hex(),{},issued_at=1)
        r["payload"]["issuer"]["algorithm"]="unknown"
        raw=canonical(r["payload"]); r["receipt_hash"]=hashlib.sha256(raw).hexdigest()
        r["signature_hex"]=ed25519_sign(self.old,raw).hex()
        self.assertFalse(verify_receipt(r)[0])

    def test_revocation_and_rotation_cannot_reset_trust_history(self):
        store=TrustStore(); a=store.trust(self.pins[0]); store.revoke(a,20)
        self.assertEqual(store.trust(self.pins[0]),a)
        self.assertEqual(store.keys[a]["revoked_at"],20)
        self.assertFalse(store.apply_rotation(rotation_receipt(self.old.hex(),self.pins[1],issued_at=10))[0])
        store=TrustStore(); store.trust(self.pins[0])
        rot=rotation_receipt(self.old.hex(),self.pins[1],issued_at=20)
        self.assertTrue(store.apply_rotation(rot)[0])
        self.assertFalse(store.apply_rotation(rot)[0])
        self.assertFalse(store.apply_rotation(rotation_receipt(self.new.hex(),self.pins[0],issued_at=30))[0])

    def test_read_only_policy_requires_well_formed_inputs(self):
        policy={"allowed_domains":["fixture.invalid"],"allowed_path_prefixes":["/docs"],
                "allowed_methods":["GET"],"prohibited_actions":[],"not_before":0,"not_after":100}
        self.assertTrue(evaluate_scope(policy,"https://fixture.invalid/docs/read","GET",now=50)["allowed"])
        self.assertFalse(evaluate_scope(policy,"https://fixture.invalid/documents","GET",now=50)["allowed"])
        for bad in (None,[],dict(policy,allowed_domains="fixture.invalid"),dict(policy,not_after="100")):
            self.assertFalse(evaluate_scope(bad,"https://fixture.invalid/docs/read","GET",now=50)["allowed"])
        self.assertFalse(evaluate_scope(policy,"file:///docs",now=50)["allowed"])

    def test_legacy_agentgit_receipt_remains_verifiable(self):
        self.event("agentgit_merge",self.old,repo_id="local-fixture",commit="a"*40,actor=1)
        self.assertTrue(self.check(self.checkpoint())["valid"])
