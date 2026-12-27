"""RC28: the 40 product modules reconciled with the reference's 60-module registry."""
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class ModuleReconciliation(unittest.TestCase):
    def load(self):
        with open(os.path.join(ROOT, "docs", "module-reconciliation.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_the_reconciliation_file_is_current(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "gen_module_reconciliation.py"), "--check"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr or r.stdout)

    def test_all_forty_product_modules_match_the_reference(self):
        d = self.load()
        self.assertEqual(d["schema"], "bugython.module-reconciliation.v1")
        self.assertEqual(d["product"]["modules"], 40)
        self.assertEqual(len(d["matched"]), 40)
        self.assertEqual(d["suite_mismatches"], [])
        self.assertEqual(d["missing_from_reference"], [])

    def test_the_twenty_reference_only_modules_are_not_declared(self):
        d = self.load()
        self.assertEqual(len(d["reference_only"]), 20)
        matched = {m["name"] for m in d["matched"]}
        extra = {m["name"] for m in d["reference_only"]}
        self.assertFalse(matched & extra)
        self.assertEqual(sorted({m["suite"] for m in d["reference_only"]}),
                         ["Bugython AgentGit", "Bugython Boards", "Bugython Compete", "Bugython Kali"])

    def test_pillars_and_reference_identity(self):
        import hashlib
        from pathlib import Path
        d = self.load()
        self.assertEqual(d["product"]["pillars"], ["AGENT", "ATTACK", "DEFEND", "SECURE"])
        self.assertEqual(d["reference"]["pillars"], ["AGENT", "ATTACK", "COLLAB", "DEFEND", "SECURE", "TOOLING"])
        self.assertEqual(d["pillar_mismatches"], [])
        self.assertEqual(d["reference"]["modules"], 60)
        self.assertEqual(d["reference"]["suites"], 12)
        self.assertEqual(d["product"]["suites"], 8)
        self.assertEqual(d["reference"]["sha256"], hashlib.sha256(
            (Path(ROOT) / d["reference"]["file"]).read_bytes()).hexdigest())

    def test_parser_rejects_ambiguous_or_unparsed_entries(self):
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location("module_reconciliation", Path(ROOT) / "scripts/gen_module_reconciliation.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        ref = mod.REFERENCE.read_text()
        for invalid in (
            ref.replace('["DuplicateIQ",', '["Hackbot AI",', 1),
            ref.replace('pillar:"AGENT",modules:', 'other:"AGENT",modules:', 1),
        ):
            with self.assertRaises(ValueError):
                mod.reference_modules(invalid)
        prod = (Path(ROOT) / "apps/web/src/modules.ts").read_text()
        for invalid in (
            prod.replace('route: "challengehub"', 'route: "arena"', 1),
            prod.replace('suites: ["Bugython AI", "Bugython Intel"]', 'suites: ["Bugython AI", "Bugython Guard"]'),
        ):
            with self.assertRaises(ValueError):
                mod.product_modules(invalid)
