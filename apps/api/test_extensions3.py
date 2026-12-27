"""HTTP-level tests for module pack 3 (extensions3.py) — the last 4 modules."""
import json
import app as app_mod
import test_security as base


class Ext3(base.Sec):
    # ---- SecurityKnowledgeGraph
    def test_graph_is_derived_from_real_rows(self):
        self.report("xss one")
        st, g = self.q("/graph", t=self.j)
        self.assertEqual(st, 200)
        ids = {n["id"] for n in g["nodes"]}
        self.assertIn("challenge:A", ids)
        self.assertIn("submission:1", ids)
        self.assertIn("vtype:XSS", ids)
        self.assertTrue(any(i.startswith("hunter:hunter-") for i in ids))
        self.assertTrue(any(e["rel"] == "typed_as" for e in g["edges"]))
        # a second hunter with no reports sees an empty graph
        self.s.create_user("h2@x.io", base.PW, "hunter")
        h2 = self.s.login("h2@x.io", base.PW)
        self.assertEqual(self.q("/graph", t=h2)[1]["counts"]["nodes"], 0)
        st, q = self.q("/graph/query", {"q": "xss"}, self.j)
        self.assertEqual(st, 200)
        self.assertTrue(all("xss" in n["label"].lower() or "xss" in n["kind"] for n in q["nodes"]))

    # ---- ThreatIntelligence
    def test_indicator_store_and_matching(self):
        self.assertEqual(self.q("/threatintel", t=self.h)[0], 403)
        st, i = self.q("/threatintel", {"kind": "domain", "value": "lab.test", "confidence": 80,
                                        "source": "own notes", "license": "internal"}, self.sp)
        self.assertEqual(st, 201)
        self.q("/threatintel", {"kind": "domain", "value": "unrelated.example", "confidence": 20}, self.sp)
        body = self.q("/threatintel", t=self.sp)[1]
        self.assertEqual(body["feed"], "local-only")
        self.assertEqual(len(body["indicators"]), 2)
        self.assertEqual(len(body["matches"]), 1)
        self.assertEqual(body["matches"][0]["matches"][0]["type"], "challenge")
        self.assertEqual(self.q("/threatintel", {"kind": "bogus", "value": "x"}, self.sp)[0], 400)

    # ---- BenchmarkHub
    def test_benchmark_report_and_reproduction(self):
        run = self.q("/bench/run", {}, self.h)[1]
        st, rep = self.q("/benchmarkhub", {"title": "Baseline v1", "run_id": run["id"]}, self.sp)
        self.assertEqual(st, 201)
        body = self.q("/benchmarkhub", t=self.sp)[1]
        self.assertEqual(len(body["reports"]), 1)
        self.assertEqual(body["reports"][0]["metrics"]["n"], 200)
        st, v = self.q("/benchmarkhub/verify", {"id": rep["id"]}, self.sp)
        self.assertEqual(st, 200)
        self.assertTrue(v["reproduced"])
        self.assertTrue(v["digest_matches"])
        self.assertEqual(self.q("/benchmarkhub", t=self.h)[0], 403)

    # ---- FederationHub
    def test_federation_peer_and_pinned_key_verification(self):
        out = self.report("xss one")
        receipt = out["receipt"]
        self.assertEqual(self.q("/federation", t=self.h)[0], 403)
        self.assertEqual(self.q("/federation/peer", {"name": "P", "endpoint": "https://p.example", "pubkey": "zz"}, self.sp)[0], 400)
        st, peer = self.q("/federation/peer", {"name": "Peer One", "endpoint": "https://p.example",
                                               "pubkey": app_mod.public_hex()}, self.sp)
        self.assertEqual(st, 201)
        st, v = self.q("/federation/verify", {"peer_id": peer["id"], "receipt": receipt}, self.sp)
        self.assertEqual(st, 200)
        self.assertTrue(v["verified"])
        bad = json.loads(json.dumps(receipt)); bad["payload"]["title"] = "tampered"
        self.assertFalse(self.q("/federation/verify", {"peer_id": peer["id"], "receipt": bad}, self.sp)[1]["verified"])
        # a receipt signed by an unrelated key is not trusted through this peer
        other = self.q("/federation/peer", {"name": "Peer Two", "endpoint": "https://q.example",
                                            "pubkey": "11" * 32}, self.sp)[1]
        self.assertFalse(self.q("/federation/verify", {"peer_id": other["id"], "receipt": receipt}, self.sp)[1]["verified"])
        exp = self.q("/federation/export", {}, self.sp)[1]
        self.assertEqual(exp["count"], len(exp["events"]))
        self.assertGreater(exp["count"], 0)


for _name in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Ext3, _name, None)  # do not rerun inherited tests
