import unittest
from unittest.mock import patch
import sandbox_bridge as bridge

class ScopeTests(unittest.TestCase):
    def test_not_configured(self):
        with patch.object(bridge.app, "env", return_value=None):
            status, data = bridge.get(None, {"role": "sponsor", "tenant": "a"}, "/execution-center")
            self.assertEqual(status, 200)
            self.assertFalse(data["executionEnabled"])

    def test_hunter_denied(self):
        with self.assertRaises(PermissionError):
            bridge.get(None, {"role": "hunter", "tenant": "a"}, "/execution-center")

    def test_tenant_denied(self):
        with patch.object(bridge.app, "env", return_value="different"):
            with self.assertRaises(PermissionError):
                bridge.get(None, {"role": "admin", "tenant": "a"}, "/execution-center")

    def test_no_receipt(self):
        self.assertEqual(bridge.check_receipt({"receipt": None}, b"", []), "not_recorded")


class EvidenceByteTests(unittest.TestCase):
    def test_exact_bytes_required(self):
        import hashlib
        raw = "harmless evidence".encode()
        manifest = {"artifacts": [{"name": "fixture.txt", "bytes": len(raw),
                                   "sha256": hashlib.sha256(raw).hexdigest()}]}
        self.assertTrue(bridge.verify_artifacts(manifest, 
                                                [{"name": "fixture.txt", "content": raw.decode()}]))
        self.assertFalse(bridge.verify_artifacts(manifest, [{"name": "fixture.txt", "content": "altered"}]))
        self.assertFalse(bridge.verify_artifacts(manifest, [{"name": "fixture.txt", "content": raw.decode()},
                                                              {"name": "extra", "content": "x"}]))
        self.assertFalse(bridge.verify_artifacts(manifest, [{"name": "fixture.txt", "content": 1}]))
        self.assertFalse(bridge.verify_artifacts({"artifacts": []}, [{"name": "x", "content": "x"}]))
        self.assertFalse(bridge.verify_artifacts({"artifacts": [manifest["artifacts"][0], manifest["artifacts"][0]]}, [{"name": "fixture.txt", "content": raw.decode()}]))
