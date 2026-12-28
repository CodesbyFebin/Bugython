"""Static pin and installed-image report validation regressions (no live workload)."""
import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from verify_container_pins import validate_pins, verify_manifest
from check_image_evidence import summarize_bom, summarize_scan


class ImagePins(unittest.TestCase):
    def setUp(self):
        self.pins = json.loads((ROOT / "docs/container-images.json").read_text())
        self.dockerfile = (ROOT / "Dockerfile").read_text()

    def test_pins_match_dockerfile_and_platforms(self):
        roles = validate_pins(self.pins, self.dockerfile)
        self.assertEqual(len(roles), 4)
        self.assertIn("COPY database/migrations ./database/migrations", self.dockerfile)

    def test_exact_apk_corrections_and_standalone_pnpm(self):
        tools = json.loads((ROOT / "docs/container-build-tools.json").read_text())
        for name, version in tools["alpineCorrections"].items():
            self.assertIn(name + "=" + version, self.dockerfile)
        self.assertIn("rm -rf /usr/local/lib/node_modules/npm", self.dockerfile)
        self.assertNotIn("RUN npm ", self.dockerfile)
        self.assertIn("pnpm install --frozen-lockfile", self.dockerfile)
        bom = json.loads((ROOT / "docs/sbom.cdx.json").read_text())
        refs = {c["bom-ref"] for c in bom["components"]}
        self.assertIn("build-tool:pnpm:linux-x64-musl", refs)
        self.assertIn("build-tool:pnpm:linux-arm64-musl", refs)
        self.assertTrue(all("image-apk:" + name in refs for name in tools["alpineCorrections"]))

    def test_sqlite_backport_is_explicit_and_gate_unchanged(self):
        from sqlite_backport import PATCHES, POST_PATCH, SOURCE, stable_context, REGRESSIONS, REGRESSION_COUNTS
        self.assertEqual({row[0] for row in PATCHES}, {"CVE-2026-154739", "CVE-2026-154740"})
        self.assertEqual(len(POST_PATCH), 5)
        self.assertEqual(len(REGRESSIONS), 3)
        self.assertEqual(sum(REGRESSION_COUNTS.values()), 184)
        self.assertIn("tcl-dev", self.dockerfile)
        self.assertIn("sqlite-backport-regression.log", (ROOT / "scripts/qualify_images.sh").read_text())
        fixture = b"       bBadkey = 1;\n+      new code;\n-      old code;\n"
        adapted = stable_context(fixture)
        self.assertEqual(adapted, b"       *pbBadkey = 1;\n+      new code;\n-      old code;\n")
        with self.assertRaises(ValueError):
            stable_context(b"unexpected context")
        self.assertIn("sqlite-libs=3.54.1-r1", self.dockerfile)
        self.assertIn("sqlite_backport.py verify", self.dockerfile)
        script = (ROOT / "scripts/qualify_images.sh").read_text()
        self.assertIn("--fail-on high", script)
        self.assertIn("sqlite-backport-runtime-verification.json", script)
        bom = json.loads((ROOT / "docs/sbom.cdx.json").read_text())
        source = next(c for c in bom["components"] if c["bom-ref"] == "image-source:sqlite-backport")
        self.assertEqual(source["hashes"][0]["content"], SOURCE[1])
        self.assertEqual(source["scope"], "required")

    def test_mutable_tag_or_wrong_digest_rejected(self):
        for image in self.pins["images"][:2]:
            for replacement in ("", "@sha256:" + "0" * 64):
                with self.subTest(image=image["role"], replacement=replacement):
                    with self.assertRaises(ValueError):
                        validate_pins(self.pins, self.dockerfile.replace("@" + image["index_digest"], replacement))

    def test_missing_platform_and_duplicate_role_rejected(self):
        bad = copy.deepcopy(self.pins)
        del bad["images"][0]["linux_platforms"]["linux/arm64"]
        with self.assertRaises(ValueError):
            validate_pins(bad, self.dockerfile)
        bad = copy.deepcopy(self.pins)
        bad["images"][1]["role"] = bad["images"][0]["role"]
        with self.assertRaises(ValueError):
            validate_pins(bad, self.dockerfile)

    def test_manifest_bytes_and_child_digest_verified(self):
        # Synthetic byte fixture exercises the verifier, not registry qualification.
        digest = "sha256:" + "1" * 64
        raw = json.dumps({"schemaVersion": 2, "manifests": [{"digest": digest,
            "platform": {"os": "linux", "architecture": "amd64"}}]}).encode()
        identity = "sha256:" + hashlib.sha256(raw).hexdigest()
        image = {"role": "test", "index_digest": identity, "linux_platforms": {"linux/amd64": digest}}
        verify_manifest(image, raw, identity)
        with self.assertRaises(ValueError):
            verify_manifest(image, raw + b" ", identity)
        with self.assertRaises(ValueError):
            verify_manifest(image, raw, "sha256:" + "0" * 64)
        with self.assertRaises(ValueError):
            verify_manifest({**image, "linux_platforms": {"linux/amd64": "sha256:" + "0" * 64}}, raw, identity)

    def test_source_sbom_records_pins_and_separate_scanners(self):
        bom = json.loads((ROOT / "docs/sbom.cdx.json").read_text())
        components = {c["bom-ref"]: c for c in bom["components"]}
        graph = {d["ref"]: set(d["dependsOn"]) for d in bom["dependencies"]}
        roles = validate_pins(self.pins, self.dockerfile)
        for role in ("web-build", "application-runtime"):
            image = roles[role]
            ref = "container:" + image["repository"].removeprefix("library/") + ":" + image["tag_at_resolution"]
            self.assertEqual(components[ref]["hashes"][0]["content"], image["index_digest"].removeprefix("sha256:"))
            self.assertIn(ref, graph["bugython-ultimate"])
        excluded = {"image-qualification:sbom-scanner", "image-qualification:vulnerability-scanner"}
        self.assertEqual(graph["external:bugython-image-qualification"], excluded)
        self.assertTrue(excluded.isdisjoint(graph["bugython-ultimate"]))
        self.assertTrue(all(components[ref]["scope"] == "excluded" for ref in excluded))


class Reports(unittest.TestCase):
    def test_vulnerabilities_not_suppressed(self):
        result = summarize_scan({"descriptor": {}, "matches": [
            {"vulnerability": {"severity": "High"}}, {"vulnerability": {"severity": "Critical"}},
            {"vulnerability": {"severity": "Medium"}}]})
        self.assertEqual(result["high_or_critical"], 2)
        self.assertEqual(result["matches"], 3)
        with self.assertRaises(ValueError):
            summarize_scan({})
        with self.assertRaises(ValueError):
            summarize_scan({"descriptor": {}, "matches": [{"vulnerability": {"severity": "not-a-severity"}}]})

    def test_alpine_package_ecosystem_and_license_gaps(self):
        bom = {"bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
               "components": [
                   {"type": "library", "name": "busybox", "version": "1", "purl": "pkg:apk/alpine/busybox@1"},
                   {"type": "library", "name": "react", "version": "19.1.0", "purl": "pkg:npm/react@19.1.0",
                    "licenses": [{"license": {"id": "MIT"}}]},
                   {"type": "library", "name": "vite", "version": "7.3.8", "purl": "pkg:npm/vite@7.3.8"}]}
        result = summarize_bom(bom, "web-build")
        self.assertEqual(result["ecosystems"], {"apk": 1, "npm": 2})
        self.assertEqual(len(result["license_metadata_missing"]), 2)
        self.assertFalse(result["license_review_complete"])
        bom["components"][0]["purl"] = "pkg:deb/debian/busybox@1"
        with self.assertRaises(ValueError):
            summarize_bom(bom, "web-build")

    def test_empty_and_partial_installed_inventory_rejected(self):
        with self.assertRaises(ValueError):
            summarize_bom({"bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1, "components": []}, "web-build")
        with self.assertRaises(ValueError):
            summarize_bom({"bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
                "components": [{"type": "library", "name": "react", "version": "19.1.0"}]}, "web-build")
