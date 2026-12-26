"""The SBOM in docs/sbom.cdx.json must be a valid CycloneDX 1.6 document."""
import json, os, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SBOM = os.path.join(ROOT, "docs", "sbom.cdx.json")


class Sbom(unittest.TestCase):
    def setUp(self):
        with open(SBOM, encoding="utf-8") as fh:
            self.bom = json.load(fh)

    def test_is_cyclonedx_16_with_a_main_component(self):
        self.assertEqual(self.bom["bomFormat"], "CycloneDX")
        self.assertEqual(self.bom["specVersion"], "1.6")
        self.assertEqual(self.bom["metadata"]["component"]["name"], "bugython-ultimate-max-pro")
        self.assertTrue(self.bom["serialNumber"].startswith("urn:uuid:"))
        self.assertIn("timestamp", self.bom["metadata"])

    def test_lists_python_and_web_dependencies(self):
        names = {c["name"] for c in self.bom["components"]}
        for expected in ("cryptography", "psycopg", "react", "vite", "typescript"):
            self.assertIn(expected, names)
        self.assertGreaterEqual(len(self.bom["components"]), 50)

    def test_every_component_has_name_and_version(self):
        for c in self.bom["components"]:
            self.assertTrue(c.get("name"), c)
            self.assertTrue(c.get("version"), c)
            self.assertTrue(c.get("purl", "").startswith("pkg:"), c["name"])

    def test_validates_against_the_official_schema(self):
        try:
            from cyclonedx.validation.json import JsonStrictValidator
            from cyclonedx.schema import SchemaVersion
        except ImportError:
            self.skipTest("cyclonedx validator not installed (pip install cyclonedx-bom)")
        err = JsonStrictValidator(SchemaVersion.V1_6).validate_str(json.dumps(self.bom))
        self.assertIsNone(err, str(err)[:300])


if __name__ == "__main__":
    unittest.main()
