"""The OpenAPI spec must match the routes the server actually dispatches."""
import json, os, unittest

import protocol, extensions, extensions2, extensions3, extensions4, authx, emailverify, oidc, execution_authorization

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPEC = os.path.join(ROOT, "docs", "openapi.json")

CORE_GET = {"/health", "/pubkey", "/leaderboard", "/me", "/challenges", "/submissions",
            "/stats", "/ledger", "/audit", "/events", "/",
            "/execution-center", "/exec/runtime", "/exec/jobs", "/exec/evidence",
            "/workloads", "/execution-admission", "/checkpoints", "/notebooks", "/notebooks/catalog"}      # prefix-dispatched (hacksandbox, workloads)
CORE_POST = {"/register", "/login", "/verify", "/logout", "/challenges", "/join", "/submit",
             "/triage", "/fix", "/retest", "/credential", "/exec/jobs", "/execution-admission/admit", "/execution-admission/sweep", "/checkpoints", "/notebooks"}


class OpenApi(unittest.TestCase):
    def setUp(self):
        with open(SPEC, encoding="utf-8") as fh:
            self.spec = json.load(fh)
        self.paths = self.spec["paths"]

    def test_document_is_openapi_31_with_bearer_auth(self):
        self.assertEqual(self.spec["openapi"], "3.1.0")
        self.assertEqual(self.spec["components"]["securitySchemes"]["bearerAuth"]["scheme"], "bearer")
        self.assertTrue(self.spec["info"]["title"])

    def test_covers_every_extension_route(self):
        for mod in (extensions, extensions2, extensions3, extensions4, authx, emailverify, oidc, execution_authorization, protocol):
            for p in mod.GET_PATHS:
                self.assertIn("get", self.paths.get(p, {}), "missing GET " + p)
            for p in mod.POST_PATHS:
                self.assertIn("post", self.paths.get(p, {}), "missing POST " + p)

    def test_covers_every_core_route(self):
        for p in CORE_GET:
            self.assertIn("get", self.paths.get(p, {}), "missing GET " + p)
        for p in CORE_POST:
            self.assertIn("post", self.paths.get(p, {}), "missing POST " + p)

    def test_no_spec_route_that_the_server_does_not_have(self):
        real_get = CORE_GET | {p for m in (extensions, extensions2, extensions3, extensions4, authx, emailverify, oidc, execution_authorization, protocol) for p in m.GET_PATHS}
        real_post = CORE_POST | {p for m in (extensions, extensions2, extensions3, extensions4, authx, emailverify, oidc, execution_authorization, protocol) for p in m.POST_PATHS}
        for path, item in self.paths.items():
            if (path.startswith("/exec/jobs/{id}") or path.startswith("/execution-admission/{id}")
                    or path.startswith("/checkpoints/{id}") or path.startswith("/notebooks/{id}")
                    or path.startswith("/blackboard/") or path.startswith("/agentgit/")):
                continue                                # prefix-dispatched (hacksandbox, workloads, notebooks, blackboard, agentgit)
            for method in item:
                if method == "get":
                    self.assertIn(path, real_get, "spec has GET " + path)
                elif method == "post":
                    self.assertIn(path, real_post, "spec has POST " + path)

    def test_every_operation_has_summary_responses_and_body(self):
        for path, item in self.paths.items():
            for method, op in item.items():
                self.assertTrue(op.get("summary"), f"{method} {path}")
                self.assertIn("responses", op, f"{method} {path}")
                self.assertIn("200", op["responses"], f"{method} {path}")
                if method == "post":
                    self.assertIn("requestBody", op, f"{method} {path}")
                    sch = op["requestBody"]["content"]["application/json"]["schema"]
                    self.assertEqual(sch["type"], "object")

    def test_post_bodies_declare_their_required_fields(self):
        for path in ("/login", "/register", "/submit", "/triage", "/join", "/vault", "/federation/peer"):
            sch = self.paths[path]["post"]["requestBody"]["content"]["application/json"]["schema"]
            self.assertTrue(sch.get("required"), path)

    def test_preflight_request_requires_exact_catalog_source_and_policy(self):
        schema = self.paths["/execution-authorization/request"]["post"]["requestBody"]["content"]["application/json"]["schema"]
        self.assertEqual(set(schema["required"]), {"challenge_id", "workload_id", "catalog_sha256",
                                                  "source_digest", "execution_policy_sha256", "mfa_code"})
        self.assertEqual(set(schema["properties"]), set(schema["required"]))

    def test_public_routes_have_no_security(self):
        self.assertEqual(self.paths["/health"]["get"]["security"], [])
        self.assertEqual(self.paths["/login"]["post"]["security"], [])
        self.assertNotIn("security", self.paths["/me"]["get"])   # inherits global bearerAuth


if __name__ == "__main__":
    unittest.main()
