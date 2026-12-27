"""Test shell orchestration with temporary fixtures, not application mocks.

The actual web build and application suites run separately in CI. The command
fixtures here only make ordering and failure propagation observable.
"""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(shutil.which("bash"), "requires bash")
class VerificationScriptTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.log = self.root / "commands.log"
        for rel in ("scripts", "apps/api", "apps/web", "apps/verifier",
                    "packages/osrp", "bin"):
            (self.root / rel).mkdir(parents=True)
        self.env = {
            **os.environ,
            "PATH": str(self.root / "bin") + os.pathsep + os.environ["PATH"],
            "COMMAND_LOG": str(self.log),
            "BUILD_EXIT": "0",
            "NPM_CI_EXIT": "0",
        }

    def write_executable(self, rel, content):
        file = self.root / rel
        file.write_text(content)
        file.chmod(0o755)

    def commands(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def run_script(self, name):
        # Deliberately execute outside the fixture checkout.
        return subprocess.run(
            ["bash", str(self.root / "scripts" / name)],
            cwd=self.root / "bin", env=self.env, capture_output=True,
            text=True, timeout=15,
        )

    def setup_verify_all(self):
        shutil.copyfile(ROOT / "scripts/verify_all.sh",
                        self.root / "scripts/verify_all.sh")
        self.write_executable("scripts/build_web.sh", """#!/usr/bin/env bash
set -eu
echo build >> "$COMMAND_LOG"
[ "$BUILD_EXIT" = 0 ] || exit "$BUILD_EXIT"
cd "$(dirname "$0")/../apps/web"
mkdir -p dist
echo fresh > dist/index.html
""")
        self.write_executable("bin/python3", """#!/usr/bin/env bash
set -eu
echo python >> "$COMMAND_LOG"
[ "$(cat "$(dirname "$COMMAND_LOG")/apps/web/dist/index.html")" = fresh ]
# Simulate optional Playwright not installed.
if [ "${1:-}" = -c ]; then exit 1; fi
""")

    def test_clean_checkout_builds_before_any_suite(self):
        self.setup_verify_all()
        result = self.run_script("verify_all.sh")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.commands(), ["build"] + ["python"] * 7)

    def test_existing_dist_is_rebuilt_before_tests(self):
        self.setup_verify_all()
        dist = self.root / "apps/web/dist"
        dist.mkdir()
        (dist / "index.html").write_text("stale\n")
        result = self.run_script("verify_all.sh")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.commands()[0], "build")
        self.assertEqual((dist / "index.html").read_text(), "fresh\n")

    def test_failed_build_stops_all_suites(self):
        self.setup_verify_all()
        self.env["BUILD_EXIT"] = "23"
        result = self.run_script("verify_all.sh")
        self.assertEqual(result.returncode, 23, result.stdout + result.stderr)
        self.assertEqual(self.commands(), ["build"])

    def setup_build_web(self):
        shutil.copyfile(ROOT / "scripts/build_web.sh",
                        self.root / "scripts/build_web.sh")
        self.write_executable("bin/npm", """#!/usr/bin/env bash
set -eu
[ "$PWD" = "$(dirname "$COMMAND_LOG")/apps/web" ]
printf '%s\n' "$*" >> "$COMMAND_LOG"
if [ "$1" = ci ]; then exit "$NPM_CI_EXIT"; fi
""")

    def test_build_uses_lockfile_install_then_build(self):
        self.setup_build_web()
        result = self.run_script("build_web.sh")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.commands(), ["ci --no-audit --no-fund", "run build"])

    def test_failed_lockfile_install_stops_build(self):
        self.setup_build_web()
        self.env["NPM_CI_EXIT"] = "17"
        result = self.run_script("build_web.sh")
        self.assertEqual(result.returncode, 17, result.stdout + result.stderr)
        self.assertEqual(self.commands(), ["ci --no-audit --no-fund"])
