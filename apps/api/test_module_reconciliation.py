"""RC28: the product's module registry reconciled with the design reference registry."""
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

    def test_the_reconciliation_files_are_current(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "gen_module_reconciliation.py"), "--check"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr or r.stdout)

    def test_every_product_module_matches_the_reference(self):
        d = self.load()
        self.assertEqual(d["schema"], "bugython.module-reconciliation.v1")
        # matched + product-only modules = the whole product registry
        self.assertEqual(len(d["matched"]) + len(d["missing_from_reference"]), d["product"]["modules"])
        self.assertEqual(d["suite_mismatches"], [])
        self.assertEqual(len({m["name"] for m in d["matched"]} & set(d["missing_from_reference"])), 0)

    def test_reference_only_modules_are_counted_and_not_declared(self):
        d = self.load()
        self.assertEqual(len(d["reference_only"]),
                         d["reference"]["modules"] - len(d["matched"]))
        matched = {m["name"] for m in d["matched"]}
        self.assertFalse(matched & {m["name"] for m in d["reference_only"]})
