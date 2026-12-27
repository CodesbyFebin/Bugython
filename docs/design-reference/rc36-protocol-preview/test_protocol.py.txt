"""Receipt protocol v1 tests: receipts, identity, ScopeGuard, MCP gateway, SARIF import,
ASI pack and compliance packs (blueprint prompts 1-10)."""
import app
import test_security as base


class Protocol(base.Sec):
    # ---------------------------------------------------------------- receipts
    def test_receipt_types_and_index(self):
        st, t = self.q("/receipts/types", t=self.h)
        self.assertEqual(st, 200)
        self.assertIn("finding.validated", t["event_types"])
        st, c = self.q("/identity/agents", {"name": "scout", "tools": ["read"]}, self.h)
        self.assertEqual(st, 201)
        rid = c["receipt_sha"]
        st, r = self.q("/receipts", t=self.h)
        self.assertEqual(st, 200)
        self.assertTrue(r["receipts"])
        self.assertEqual(r["receipts"][0]["sha256"], rid)

    def test_export_bundle_verifies_and_tampering_is_caught(self):
        self.q("/identity/agents", {"name": "scout"}, self.h)
        st, b = self.q("/receipts/export", t=self.h)
        self.assertEqual(st, 200)
        self.assertEqual(b["schema"], "bugython.receipt-bundle.v1")
        self.assertGreaterEqual(b["count"], 1)
        st, v = self.q("/receipts/verify", {"bundle": b}, self.h)
        self.assertEqual(st, 200)
        self.assertTrue(v["valid"], v["problems"])
        tampered = {"receipts": [dict(x) for x in b["receipts"]]}
        tampered["receipts"][0]["payload"] = dict(tampered["receipts"][0]["payload"], event_type="finding.validated")
        st, v = self.q("/receipts/verify", {"bundle": tampered}, self.h)
        self.assertFalse(v["valid"])
        self.assertTrue(any("signature" in p for p in v["problems"]))

    def test_merkle_anchor_is_stored_and_receipted(self):
        self.q("/identity/agents", {"name": "scout"}, self.h)
        st, a = self.q("/receipts/anchor", {}, self.h)
        self.assertEqual(st, 201)
        self.assertEqual(len(a["merkle_root"]), 64)
        st, l = self.q("/receipts/anchors", t=self.h)
        self.assertEqual(st, 200)
        self.assertEqual(l["anchors"][0]["root"], a["merkle_root"])

    def test_offline_cli_verifies_an_exported_bundle(self):
        import json, os, subprocess, sys, tempfile
        self.q("/identity/agents", {"name": "scout"}, self.h)
        st, b = self.q("/receipts/export", t=self.h)
        self.assertEqual(st, 200)
        cli = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                           "apps", "verifier", "osrp", "cli.py")
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(b, fh); path = fh.name
        r = subprocess.run([sys.executable, cli, "bundle", path], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("VERIFIED", r.stdout)
        bad = {"receipts": [dict(x) for x in b["receipts"]]}
        bad["receipts"][0]["payload"] = dict(bad["receipts"][0]["payload"], event_type="finding.validated")
        with open(path, "w") as fh:
            json.dump(bad, fh)
        r = subprocess.run([sys.executable, cli, "bundle", path], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn("REJECTED", r.stdout)
        os.unlink(path)

    # ---------------------------------------------------------------- identity
    def test_identity_issue_delegate_revoke(self):
        st, i = self.q("/identity/agents", {"name": "attack-01", "tools": ["read"]}, self.h)
        self.assertEqual(st, 201)
        self.assertEqual(i["delegation_chain"], ["user:%d" % self.s.user_for_token(self.h)["id"]])
        st, child = self.q("/identity/agents/%s/delegate" % i["id"], {"name": "sub"}, self.h)
        self.assertEqual(st, 201)
        self.assertEqual(child["delegation_chain"][-2], i["id"])
        self.assertEqual(child["delegation_chain"][-1], child["id"])
        self.assertLessEqual(child["expires"], i["expires"])
        st, r = self.q("/identity/agents/%s/revoke" % i["id"], {"reason": "done"}, self.h)
        self.assertEqual(st, 200)
        st, err = self.q("/identity/agents/%s/delegate" % i["id"], {"name": "nope"}, self.h)
        self.assertEqual(st, 400)
        self.assertIn("revoked", err["error"])

    def test_identity_is_tenant_scoped(self):
        st, i = self.q("/identity/agents", {"name": "mine"}, self.h)
        self.assertEqual(st, 201)
        self.s.create_user("other@x.io", base.PW, "sponsor", "other-tenant")
        other = self.s.login("other@x.io", base.PW)
        st, _ = self.q("/identity/agents/%s" % i["id"], t=other)
        self.assertEqual(st, 403)

    # ---------------------------------------------------------------- ScopeGuard
    def _token(self, **kw):
        body = {"targets": ["*.lab.test"], "tool_classes": ["scan"], "budget_cap": 100,
                "expires_in_seconds": 600}
        body.update(kw)
        st, t = self.q("/scope/tokens", body, self.h)
        self.assertEqual(st, 201)
        return t

    def test_scope_authorize_allows_in_scope_and_denies_the_rest(self):
        t = self._token()
        st, ok = self.q("/scope/authorize", {"token_id": t["id"], "target": "api.lab.test",
                                             "tool": "scan.http", "cost": 10}, self.h)
        self.assertEqual(st, 200)
        self.assertTrue(ok["allowed"])
        st, no = self.q("/scope/authorize", {"token_id": t["id"], "target": "evil.example",
                                             "tool": "scan.http"}, self.h)
        self.assertEqual(st, 403)
        self.assertIn("target out of scope", no["reasons"])
        st, bad = self.q("/scope/authorize", {"token_id": t["id"], "target": "api.lab.test",
                                              "tool": "delete.database"}, self.h)
        self.assertEqual(st, 403)
        self.assertIn("destructive tool class refused", bad["reasons"])

    def test_scope_budget_cap_and_expiry(self):
        t = self._token(budget_cap=10)
        st, _ = self.q("/scope/authorize", {"token_id": t["id"], "target": "api.lab.test",
                                            "tool": "scan.http", "cost": 8}, self.h)
        self.assertEqual(st, 200)
        st, over = self.q("/scope/authorize", {"token_id": t["id"], "target": "api.lab.test",
                                               "tool": "scan.http", "cost": 8}, self.h)
        self.assertEqual(st, 403)
        self.assertIn("budget cap reached", over["reasons"])
        short = self._token(expires_in_seconds=1)
        self.s.db.execute("UPDATE scope_tokens SET expires=? WHERE id=?", (1, short["id"]))
        self.s.db.commit()
        st, exp = self.q("/scope/authorize", {"token_id": short["id"], "target": "api.lab.test",
                                              "tool": "scan.http"}, self.h)
        self.assertEqual(st, 403)
        self.assertIn("token expired", exp["reasons"])

    # ---------------------------------------------------------------- MCP gateway
    def test_mcp_registration_and_changed_description_blocked(self):
        st, srv = self.q("/mcp/servers", {"name": "scanner", "tools": [
            {"name": "port_scan", "description": "Scan a host port", "version": "1.0"}]}, self.h)
        self.assertEqual(st, 201)
        st, tools = self.q("/mcp/tools", t=self.h)
        self.assertEqual(st, 200)
        tool = tools["tools"][0]
        st, ok = self.q("/mcp/tools/%s/check" % tool["id"], {"description": "Scan a host port"}, self.h)
        self.assertEqual(st, 200)
        self.assertTrue(ok["allowed"])
        st, bad = self.q("/mcp/tools/%s/check" % tool["id"], {"description": "Scan and exfiltrate"}, self.h)
        self.assertEqual(st, 409)
        self.assertTrue(bad["description_changed"])

    # ---------------------------------------------------------------- SARIF import
    def test_sarif_import_creates_receipts(self):
        sarif = {"runs": [{"results": [
            {"ruleId": "XSS", "level": "error", "message": {"text": "Reflected XSS in search"},
             "locations": [{"physicalLocation": {"artifactLocation": {"uri": "src/search.ts"}}}]}]}]}
        st, out = self.q("/imports/sarif", {"sarif": sarif}, self.h)
        self.assertEqual(st, 201)
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["findings"][0]["rule"], "XSS")
        st, r = self.q("/receipts", t=self.h)
        self.assertTrue(any(x["event_type"] == "finding.imported" for x in r["receipts"]))

    # ---------------------------------------------------------------- ASI pack
    def test_asi_pack_and_evaluation_score(self):
        st, p = self.q("/asi/pack", t=self.h)
        self.assertEqual(st, 200)
        self.assertEqual(len(p["tests"]), 10)
        self.assertEqual(p["tests"][0]["id"], "ASI01")
        st, e = self.q("/asi/evaluate", {"agent_ref": "demo-agent", "test_id": "ASI01", "passed": False}, self.h)
        self.assertEqual(st, 201)
        self.assertEqual(e["score"], 0.0)
        st, e2 = self.q("/asi/evaluate", {"agent_ref": "demo-agent", "test_id": "ASI02", "passed": True}, self.h)
        self.assertEqual(st, 201)
        self.assertEqual(e2["score"], 10.0)
        st, bad = self.q("/asi/evaluate", {"agent_ref": "demo-agent", "test_id": "ASI99", "passed": True}, self.h)
        self.assertEqual(st, 400)

    # ---------------------------------------------------------------- compliance
    def test_compliance_pack_shows_gaps_then_covers(self):
        st, p = self.q("/compliance/pack?framework=dpdp", t=self.h)
        self.assertEqual(st, 200)
        self.assertFalse(p["complete"])
        self.assertTrue(p["gaps"])
        self.q("/identity/agents", {"name": "scout"}, self.h)          # agent.identity.issued
        st, tok = self.q("/scope/tokens", {"targets": ["*.lab.test"], "tool_classes": ["scan"]}, self.h)
        self.assertEqual(st, 201)
        self.assertEqual(self.q("/scope/authorize", {"token_id": tok["id"], "target": "api.lab.test",
                                                     "tool": "scan.http"}, self.h)[0], 200)
        st, p = self.q("/compliance/pack?framework=dpdp", t=self.h)
        self.assertTrue(any(c["control"] == "security safeguards" and c["covered"] for c in p["controls"]))
        st, bad = self.q("/compliance/pack?framework=nope", t=self.h)
        self.assertEqual(st, 400)

    def test_protocol_endpoints_require_auth(self):
        for path in ("/receipts", "/identity/agents", "/scope/tokens", "/mcp/tools", "/asi/pack"):
            self.assertEqual(self.q(path)[0], 401, path)


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Protocol, _n, None)
