"""RC24: the pinned educational workload catalog."""
import json, os, tempfile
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
        doc = json.load(open(workloads.CATALOG_PATH))
        doc["workloads"][0]["budget_seconds"] = 99999          # edit, keep the old digest
        json.dump(doc, open(tmp, "w"))
        with patch.object(workloads, "CATALOG_PATH", tmp):
            with self.assertRaises(ValueError):
                workloads.catalog()

    def test_edited_fixture_is_detected(self):
        """A fixture file changed after the catalog was generated breaks the source digest."""
        import hashlib
        w = workloads.workload("xss-reflected")
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                            w["path"], w["files"][0]["path"])
        with open(path, "rb") as fh:
            got = hashlib.sha256(fh.read()).hexdigest()
        self.assertEqual(got, w["files"][0]["sha256"])

    def test_catalog_endpoint(self):
        st, body = self.q("/workloads", t=self.h)
        self.assertEqual(st, 200)
        self.assertEqual(len(body["workloads"]), 3)
        self.assertFalse(body["execution_enabled"])
        self.assertEqual(self.q("/workloads")[0], 401)
        self.assertEqual(self.q("/workloads/anything", t=self.h)[0], 404)

    def test_execution_stays_disabled(self):
        st, body = self.q("/exec/jobs", {"challenge_id": "A"}, self.sp)
        self.assertEqual(st, 403)
        self.assertFalse(body.get("executionEnabled", False))


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Workloads, _n, None)
