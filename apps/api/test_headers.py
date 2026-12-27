"""Security headers: CSP, nosniff, frame denial, referrer, permissions, HSTS."""
import json
import os
import unittest
import urllib.request
import test_security as base

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NEEDED = ["Content-Security-Policy", "X-Content-Type-Options", "X-Frame-Options", "Referrer-Policy",
          "Permissions-Policy", "Strict-Transport-Security", "Cross-Origin-Opener-Policy"]


class Headers(base.Sec):
    def raw(self, path):
        import urllib.request as u
        with u.urlopen("http://127.0.0.1:%d%s" % (self.srv.server_port, path)) as r:
            return r.headers

    def test_json_responses_carry_the_headers(self):
        h = self.raw("/health")
        for k in NEEDED:
            self.assertTrue(h.get(k), "missing " + k)
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertEqual(h["X-Frame-Options"], "DENY")
        self.assertIn("frame-ancestors 'none'", h["Content-Security-Policy"])
        self.assertIn("default-src 'self'", h["Content-Security-Policy"])
        self.assertEqual(h["Cache-Control"], "no-store")

    @unittest.skipUnless(os.path.isfile(os.path.join(ROOT, "apps", "web", "dist", "index.html")), "SPA not built")
    def test_the_spa_page_carries_the_headers(self):
        h = self.raw("/")
        for k in NEEDED:
            self.assertTrue(h.get(k), "missing " + k)

    @unittest.skipUnless(os.path.isfile(os.path.join(ROOT, "apps", "web", "dist", "index.html")), "SPA not built")
    def test_public_pwa_manifest_has_correct_mime_type(self):
        with urllib.request.urlopen("http://127.0.0.1:%d/manifest.webmanifest" % self.srv.server_port) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers.get_content_type(), "application/manifest+json")
            manifest = json.loads(response.read())
        self.assertEqual(manifest["name"], "Bugython Ultimate 4.0 MAX PRO")
        self.assertEqual(manifest["display"], "standalone")

    @unittest.skipUnless(os.path.isfile(os.path.join(ROOT, "apps", "web", "dist", "index.html")), "SPA not built")
    def test_csp_allows_the_built_spa(self):
        """script-src 'self' only works if the built page has no inline script."""
        with open(os.path.join(ROOT, "apps", "web", "dist", "index.html"), encoding="utf-8") as page:
            html = page.read()
        self.assertIn("<script", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("javascript:", html)


for _n in [n for n in dir(base.Sec) if n.startswith("test_")]:
    setattr(Headers, _n, None)
