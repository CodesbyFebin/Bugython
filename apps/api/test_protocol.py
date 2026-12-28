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

    def test_bundle_verifies_against_an_expected_checkpoint(self):
        self.q("/identity/agents", {"name": "scout"}, self.h)
        st, b = self.q("/receipts/export", t=self.h)
        self.assertEqual(st, 200)
        head = b["receipts"][-1]["sha256"]
        st, ok = self.q("/receipts/verify", {"bundle": b, "expected": {"count": b["count"], "head": head}}, self.h)
        self.assertEqual(st, 200)
        self.assertTrue(ok["valid"], ok["problems"])
        st, bad = self.q("/receipts/verify", {"bundle": b, "expected": {"count": b["count"], "head": "0" * 64}}, self.h)
        self.assertFalse(bad["valid"])
        self.assertTrue(any("expected checkpoint" in p for p in bad["problems"]))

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
        body = {"targets": ["*.lab.test"], "tool_classes": ["scan.http"], "budget_cap": 100,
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
        st, tok = self.q("/scope/tokens", {"targets": ["*.lab.test"], "tool_classes": ["scan.http"]}, self.h)
        self.assertEqual(st, 201)
        self.assertEqual(self.q("/scope/authorize", {"token_id": tok["id"], "target": "api.lab.test",
                                                     "tool": "scan.http"}, self.h)[0], 200)
        st, p = self.q("/compliance/pack?framework=dpdp", t=self.h)
        self.assertTrue(any(c["control"] == "security safeguards" and c["covered"] for c in p["controls"]))
        st, bad = self.q("/compliance/pack?framework=nope", t=self.h)
        self.assertEqual(st, 400)

    # ---------------------------------------------------------------- prompts 6, 8, 11, 12
    def test_guardian_kill_revokes_identity_and_delegates(self):
        st, i = self.q("/identity/agents", {"name": "attack-01"}, self.sp)
        self.assertEqual(st, 201)
        st, child = self.q("/identity/agents/%s/delegate" % i["id"], {"name": "sub"}, self.sp)
        self.assertEqual(st, 201)
        st, k = self.q("/guardian/kill", {"identity_id": i["id"], "reason": "runaway loop"}, self.sp)
        self.assertEqual(st, 200)
        self.assertIn(i["id"], k["killed"])
        self.assertIn(child["id"], k["killed"])
        st, child_state = self.q("/identity/agents/%s" % child["id"], t=self.sp)
        self.assertTrue(child_state["revoked"])
        st, r = self.q("/receipts", t=self.sp)
        self.assertTrue(any(x["event_type"] == "agent.killed" for x in r["receipts"]))

    def test_retest_and_escrow_release_requires_the_condition(self):
        sub = self.report("xss one")
        sid = str(sub["id"])
        st, e = self.q("/escrows", {"subject": sid, "amount": 500, "condition": "retest.passed"}, self.sp)
        self.assertEqual(st, 201)
        st, blocked = self.q("/escrows/%s/release" % e["id"], {}, self.sp)
        self.assertEqual(st, 403)
        self.assertIn("condition not met", blocked["error"])
        st, failed = self.q("/retests", {"submission_id": int(sid), "result": "failed", "commit": "abc"}, self.sp)
        self.assertEqual(st, 201)
        st, still = self.q("/escrows/%s/release" % e["id"], {}, self.sp)
        self.assertEqual(st, 403)
        st, passed = self.q("/retests", {"submission_id": int(sid), "result": "passed", "commit": "def"}, self.sp)
        self.assertEqual(st, 201)
        st, rel = self.q("/escrows/%s/release" % e["id"], {}, self.sp)
        self.assertEqual(st, 200)
        self.assertEqual(rel["state"], "released")
        st, again = self.q("/escrows/%s/release" % e["id"], {}, self.sp)
        self.assertEqual(st, 400)
        st, list_retests = self.q("/retests", t=self.sp)
        self.assertGreaterEqual(len(list_retests["retests"]), 2)

    def test_credential_issue_verify_revoke(self):
        st, c = self.q("/credentials", {"subject": "h@x.io", "claims": ["2 validated findings"]}, self.sp)
        self.assertEqual(st, 201)
        self.assertTrue(app.verify_receipt(c["receipt"]))
        st, v = self.q("/credentials/%s/verify" % c["id"], {}, self.sp)
        self.assertEqual(st, 200)
        self.assertTrue(v["valid"])
        st, rv = self.q("/credentials/%s/revoke" % c["id"], {"reason": "claim withdrawn"}, self.sp)
        self.assertEqual(st, 200)
        st, v2 = self.q("/credentials/%s/verify" % c["id"], {}, self.sp)
        self.assertFalse(v2["valid"])
        self.assertTrue(v2["revoked"])

    # ---------------------------------------------------------------- RC36 blocker regressions
    def test_delegation_cannot_escalate_and_revoked_ancestor_blocks(self):
        st, i = self.q("/identity/agents", {"name": "parent", "tools": ["read", "scan"]}, self.sp)
        self.assertEqual(st, 201)
        st, child = self.q("/identity/agents/%s/delegate" % i["id"], {"name": "c", "tools": ["read"]}, self.sp)
        self.assertEqual(st, 201)
        st, esc = self.q("/identity/agents/%s/delegate" % i["id"], {"name": "e", "tools": ["write"]}, self.sp)
        self.assertEqual(st, 400)
        self.assertIn("cannot hold tools", esc["error"])
        st, _ = self.q("/identity/agents/%s/revoke" % i["id"], {}, self.sp)
        self.assertEqual(st, 200)
        st, grand = self.q("/identity/agents/%s/delegate" % child["id"], {"name": "g"}, self.sp)
        self.assertEqual(st, 400)
        self.assertIn("revoked", grand["error"])

    def test_rate_limit_and_kill_condition(self):
        st, t = self.q("/scope/tokens", {"targets": ["*.lab.test"], "tool_classes": ["scan.http"],
                                         "rate_limit": 2, "kill_conditions": ["forbidden.lab.test"]}, self.h)
        self.assertEqual(st, 201)
        for _ in range(2):
            self.assertEqual(self.q("/scope/authorize", {"token_id": t["id"], "target": "api.lab.test",
                                                         "tool": "scan.http"}, self.h)[0], 200)
        st, blocked = self.q("/scope/authorize", {"token_id": t["id"], "target": "api.lab.test",
                                                  "tool": "scan.http"}, self.h)
        self.assertEqual(st, 403)
        self.assertIn("rate limit exceeded", blocked["reasons"])
        st, t2 = self.q("/scope/tokens", {"targets": ["*.lab.test"], "tool_classes": ["scan.http"],
                                          "kill_conditions": ["forbidden.lab.test"]}, self.h)
        self.assertEqual(st, 201)
        st, killed = self.q("/scope/authorize", {"token_id": t2["id"], "target": "forbidden.lab.test",
                                                 "tool": "scan.http"}, self.h)
        self.assertEqual(st, 403)
        self.assertIn("kill condition met", killed["reasons"])

    def test_other_tenant_admin_cannot_read_protocol_records(self):
        st, c = self.q("/credentials", {"subject": "h@x.io", "claims": ["one finding"]}, self.sp)
        self.assertEqual(st, 201)
        self.s.create_user("adm@x.io", base.PW, "admin", "other-tenant")
        other = self.s.login("adm@x.io", base.PW)
        st, _ = self.q("/credentials/%s" % c["id"], t=other)
        self.assertEqual(st, 403)

    def test_sandbox_egress_allowlist_follows_the_scope_token(self):
        st, t = self.q("/scope/tokens", {"targets": ["*.lab.test"], "tool_classes": ["scan.http"]}, self.h)
        self.assertEqual(st, 201)
        st, v = self.q("/sandbox/egress?token_id=%s" % t["id"], t=self.h)
        self.assertEqual(st, 200)
        self.assertEqual(v["allowed_hosts"], ["*.lab.test"])
        st, ok = self.q("/sandbox/egress", {"token_id": t["id"], "host": "api.lab.test"}, self.h)
        self.assertEqual(st, 200)
        self.assertTrue(ok["allowed"])
        st, no = self.q("/sandbox/egress", {"token_id": t["id"], "host": "evil.example"}, self.h)
        self.assertEqual(st, 403)
        self.assertFalse(no["allowed"])
        st, r = self.q("/receipts", t=self.h)
        self.assertTrue(any(x["event_type"] == "egress.denied" for x in r["receipts"]))

    def test_benchmarklab_publish_and_public_read(self):
        st, run = self.q("/bench/run", {}, self.sp)
        self.assertEqual(st, 201)
        st, rep = self.q("/benchmarkhub", {"title": "E2E benchmark", "run_id": run["id"]}, self.sp)
        self.assertEqual(st, 201)
        st, pub = self.q("/benchmarklab/publish", {"report_id": rep["id"]}, self.sp)
        self.assertEqual(st, 201)
        st, page = self.q("/benchmarklab")                      # public, no token
        self.assertEqual(st, 200)
        self.assertEqual(page["schema"], "bugython.benchmarklab.v1")
        mine = [r for r in page["reports"] if r["id"] == pub["id"]]
        self.assertEqual(len(mine), 1)
        self.assertIn("false_positive_rate", mine[0])
        self.assertEqual(mine[0]["digest"], pub["digest"])
        self.assertTrue(mine[0]["receipt_sha"])
        st, denied = self.q("/benchmarklab/publish", {"report_id": rep["id"]}, self.h)
        self.assertEqual(st, 403)

    def test_model_routing_by_configuration(self):
        st, r = self.q("/models/routing", {"task": "recon", "model": "local-small", "provider": "local"}, self.sp)
        self.assertEqual(st, 201)
        self.assertEqual(r["task"], "recon")
        st, r2 = self.q("/models/routing", {"task": "recon", "model": "frontier-x", "provider": "frontier"}, self.sp)
        self.assertEqual(st, 201)
        st, l = self.q("/models/routing", t=self.sp)
        self.assertEqual(st, 200)
        self.assertEqual([x["model"] for x in l["routing"] if x["task"] == "recon"], ["frontier-x"])
        st, bad = self.q("/models/routing", {"task": "recon", "model": "m", "provider": "cloud"}, self.sp)
        self.assertEqual(st, 400)
        st, denied = self.q("/models/routing", {"task": "recon", "model": "m", "provider": "local"}, self.h)
        self.assertEqual(st, 403)

    def test_secrets_broker_never_returns_the_value(self):
        st, b = self.q("/secrets/broker", {"name": "kaggle-token", "value": "super-secret-value"}, self.sp)
        self.assertEqual(st, 201)
        self.assertNotIn("value", b)
        self.assertFalse(b["value_returned"])
        self.assertEqual(len(b["value_sha256"]), 64)
        st, lst = self.q("/secrets/broker", t=self.sp)
        self.assertEqual(st, 200)
        self.assertTrue(all("ciphertext" not in h and "value" not in h for h in lst["handles"]))
        st, inj = self.q("/secrets/broker/%s/inject" % b["handle"], {"target": "sandbox-1"}, self.sp)
        self.assertEqual(st, 200)
        self.assertTrue(inj["injected"])
        self.assertNotIn("value", inj)
        st, rv = self.q("/secrets/broker/%s/revoke" % b["handle"], {"reason": "done"}, self.sp)
        self.assertEqual(st, 200)
        st, dead = self.q("/secrets/broker/%s/inject" % b["handle"], {"target": "sandbox-1"}, self.sp)
        self.assertEqual(st, 403)
        st, denied = self.q("/secrets/broker", {"name": "x", "value": "y"}, self.h)
        self.assertEqual(st, 403)

    def test_deployment_facts(self):
        st, d = self.q("/deployment", t=self.h)
        self.assertEqual(st, 200)
        self.assertIn("region", d)
        self.assertFalse(d["execution_enabled"])
        self.assertIn(d["storage"], ("sqlite", "postgresql"))
        self.assertEqual(self.q("/deployment")[0], 401)

    def test_protocol_endpoints_require_auth(self):
        for path in ("/receipts", "/identity/agents", "/scope/tokens", "/mcp/tools", "/asi/pack"):
            self.assertEqual(self.q(path)[0], 401, path)


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Protocol, _n, None)
