"""The generated SDK must match docs/openapi.json (spec digest + one method per operation)."""
import ast, hashlib, json, os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPEC = os.path.join(ROOT, "docs", "openapi.json")
PY_SDK = os.path.join(ROOT, "packages", "sdk", "python", "bugython_sdk.py")
TS_SDK = os.path.join(ROOT, "packages", "sdk", "typescript", "index.ts")


def camel(s):
    parts = s.split("_")
    return parts[0] + "".join(p[:1].upper() + p[1:] for p in parts[1:])


class Sdk(unittest.TestCase):
    def setUp(self):
        with open(SPEC, "rb") as fh:
            raw = fh.read()
        self.digest = hashlib.sha256(raw).hexdigest()
        self.spec = json.loads(raw)
        self.py = open(PY_SDK, encoding="utf-8").read()
        self.ts = open(TS_SDK, encoding="utf-8").read()
        self.ops = [op["operationId"] for item in self.spec["paths"].values()
                    for m, op in item.items() if m in ("get", "post")]

    def test_python_sdk_parses(self):
        ast.parse(self.py)

    def test_sdk_was_generated_from_this_spec(self):
        self.assertIn('SPEC_SHA256 = "%s"' % self.digest, self.py)
        self.assertIn('SPEC_SHA256 = "%s"' % self.digest, self.ts)

    def test_every_operation_has_a_python_method(self):
        missing = [o for o in self.ops if ("    def %s(" % o) not in self.py]
        self.assertEqual(missing, [])

    def test_every_operation_has_a_typescript_method(self):
        missing = [o for o in self.ops if ("  async %s(" % camel(o)) not in self.ts]
        self.assertEqual(missing, [])

    def test_no_extra_methods_beyond_the_spec(self):
        methods = set(re.findall(r"^    def (\w+)\(", self.py, re.M))
        allowed = set(self.ops) | {"__init__", "_request"}
        self.assertEqual(methods - allowed, set())

    def test_login_captures_the_token(self):
        self.assertIn("self.token = out[\"token\"]", self.py)


if __name__ == "__main__":
    unittest.main()
