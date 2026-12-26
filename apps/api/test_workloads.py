"""RC24: the pinned educational workload catalog."""
import json, os, tempfile, shutil
from pathlib import Path
from unittest.mock import patch

import workloads
import test_security as base


class Workloads(base.Sec):
    def test_catalog_is_pinned_and_complete(self):
        cat = workloads.catalog()
        self.assertEqual(len(cat), 3)
        self.assertEqual({w["id"] for w in cat}, {"idor-invoice", "jwt-alg-confusion", "xss-reflected"})
        for w in cat:
            self.assertEqual(len(w["source_digest"]), 64)
            self.assertEqual(w["network"], "deny")
            self.assertTrue(w["files"])
            self.assertTrue(all(len(f["sha256"]) == 64 for f in w["files"]))

    def test_edited_catalog_is_rejected(self):
        tmp = os.path.join(tempfile.mkdtemp(), "catalog.json")
        doc = json.loads(Path(workloads.CATALOG_PATH).read_text())
        doc["workloads"][0]["budget_seconds"] = 99999          # edit, keep the old digest
        Path(tmp).write_text(json.dumps(doc))
        with patch.object(workloads, "CATALOG_PATH", tmp):
            with self.assertRaises(ValueError):
                workloads.catalog()

    def test_edited_fixture_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fixtures"
            shutil.copytree(workloads.FIXTURE_ROOT, root)
            with patch.object(workloads, "FIXTURE_ROOT", root):
                fixture = root / "xss-reflected" / "index.html"
                fixture.write_bytes(fixture.read_bytes() + b"changed")
                with self.assertRaises(ValueError):
                    workloads.catalog()
                self.assertEqual(self.q("/workloads", t=self.h)[0], 400)

    def test_missing_extra_or_symlinked_fixture_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fixtures"
            shutil.copytree(workloads.FIXTURE_ROOT, root)
            with patch.object(workloads, "FIXTURE_ROOT", root):
                fixture = root / "idor-invoice" / "app.py"
                original = fixture.read_bytes()
                fixture.unlink()
                self.assertEqual(self.q("/workloads", t=self.h)[0], 400)
                fixture.write_bytes(original)
                extra = fixture.with_name("unlisted.txt")
                extra.write_text("extra")
                self.assertEqual(self.q("/workloads", t=self.h)[0], 400)
                extra.unlink()
                outside = Path(tmp) / "app.py"
                outside.write_bytes(original)
                fixture.unlink()
                fixture.symlink_to(outside)
                self.assertEqual(self.q("/workloads", t=self.h)[0], 400)
                fixture.unlink()
                fixture.write_bytes(original)
                self.assertEqual(self.q("/workloads", t=self.h)[0], 200)

    def test_catalog_verification_is_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fixtures"
            shutil.copytree(workloads.FIXTURE_ROOT, root)
            with patch.object(workloads, "FIXTURE_ROOT", root):
                fixture = root / "idor-invoice" / "app.py"
                fixture.write_bytes(b"x" * (workloads.MAX_SOURCE_BYTES + 1))
                with self.assertRaisesRegex(ValueError, "byte limit"):
                    workloads.catalog()
                self.assertEqual(self.q("/workloads", t=self.h)[0], 400)
            invalid = Path(tmp) / "catalog.json"
            invalid.write_text("[]")
            with patch.object(workloads, "CATALOG_PATH", str(invalid)):
                self.assertEqual(self.q("/workloads", t=self.h)[0], 400)

    def test_catalog_endpoint(self):
        st, body = self.q("/workloads", t=self.h)
        self.assertEqual(st, 200)
        self.assertEqual(len(body["workloads"]), 3)
        self.assertFalse(body["execution_enabled"])
        self.assertEqual(body["catalog_sha256"], workloads.CATALOG_DIGEST)
        self.assertEqual(self.q("/workloads")[0], 401)
        self.assertEqual(self.q("/workloads/anything", t=self.h)[0], 404)

    def test_execution_stays_disabled(self):
        st, body = self.q("/exec/jobs", {"challenge_id": "A"}, self.sp)
        self.assertEqual(st, 403)
        self.assertFalse(body.get("executionEnabled", False))


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Workloads, _n, None)
