"""The BugBountython → Bugython rebrand must not break old names."""
import importlib, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "packages", "sdk", "python"))


class RebrandCompat(unittest.TestCase):
    def test_env_reads_new_name_then_legacy_name(self):
        import app
        os.environ.pop("BUGYTHON_ZZZ", None); os.environ["BUGBOUNTYTHON_ZZZ"] = "old"
        self.assertEqual(app.env("ZZZ"), "old")
        os.environ["BUGYTHON_ZZZ"] = "new"
        self.assertEqual(app.env("ZZZ"), "new")
        os.environ.pop("BUGYTHON_ZZZ"); os.environ.pop("BUGBOUNTYTHON_ZZZ")

    def test_key_pass_accepts_both_names(self):
        import keys
        os.environ.pop("BUGYTHON_KEY_PASS", None)
        os.environ["BUGBOUNTYTHON_KEY_PASS"] = "legacy-pass"
        self.assertEqual(keys._pass(), b"legacy-pass")
        os.environ["BUGYTHON_KEY_PASS"] = "new-pass"
        self.assertEqual(keys._pass(), b"new-pass")
        os.environ.pop("BUGYTHON_KEY_PASS")

    def test_sdk_old_and_new_import_paths_work(self):
        import bugython_sdk, bugbountython_sdk
        self.assertIs(bugbountython_sdk.BugBountythonClient, bugython_sdk.BugythonClient)
        self.assertIs(bugython_sdk.BugBountythonClient, bugython_sdk.BugythonClient)

    def test_old_hunter_cli_path_still_exists(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, "hunter", "bugython.py")))
        self.assertTrue(os.path.exists(os.path.join(ROOT, "hunter", "bugbountython.py")))

    def test_brand_strings_are_the_new_ones(self):
        import json
        spec = json.load(open(os.path.join(ROOT, "docs", "openapi.json")))
        self.assertIn("Bugython", spec["info"]["title"])
        self.assertNotIn("BugBountython", spec["info"]["title"])
        self.assertEqual(spec["info"]["version"], "3.1.0-maxpro")


if __name__ == "__main__":
    unittest.main()
