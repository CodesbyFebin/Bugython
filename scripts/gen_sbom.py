#!/usr/bin/env python3
"""Generate docs/sbom.cdx.json — one CycloneDX 1.6 SBOM for the whole app.

Python dependencies come from `cyclonedx-py requirements requirements.txt`,
the web dependencies from `@cyclonedx/cyclonedx-npm` over apps/web/package-lock.json.
Both are merged, then validated against the official CycloneDX 1.6 JSON schema
with the `cyclonedx` validator.

Needs: pip install cyclonedx-bom ; npm/npx with network for @cyclonedx/cyclonedx-npm
Usage: python3 scripts/gen_sbom.py
"""
import json, os, subprocess, sys, tempfile, uuid
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "sbom.cdx.json")


def _run(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("command failed: %s\n%s" % (" ".join(cmd), (p.stderr or p.stdout)[-800:]))


def main():
    tmp = tempfile.mkdtemp()
    py = os.path.join(tmp, "py.cdx.json")
    npm = os.path.join(tmp, "npm.cdx.json")
    _run(["cyclonedx-py", "requirements", os.path.join(ROOT, "requirements.txt"),
          "--of", "JSON", "-o", py, "--sv", "1.6"])
    _run(["npx", "--yes", "@cyclonedx/cyclonedx-npm", "--output-file", npm,
          "--spec-version", "1.6", "--package-lock-only"], cwd=os.path.join(ROOT, "apps", "web"))

    a = json.load(open(py, encoding="utf-8"))
    b = json.load(open(npm, encoding="utf-8"))
    comps, seen = [], set()
    for c in a.get("components", []) + b.get("components", []):
        key = (c.get("name"), c.get("version"), (c.get("purl") or "").split("?")[0])
        if key in seen:
            continue
        seen.add(key)
        comps.append(c)

    # the vendored HackaSandbox source snapshot is part of the distribution too
    hsx_manifest = os.path.join(ROOT, "integrations", "hackasandbox", "source-manifest.json")
    if os.path.exists(hsx_manifest):
        import hashlib
        raw = open(hsx_manifest, "rb").read()
        doc = json.loads(raw)
        comps.append({
            "type": "application", "bom-ref": "hackasandbox-sovereign-os",
            "name": "hackasandbox-sovereign-os", "version": doc.get("commit", "")[:12],
            "purl": "pkg:github/CodesbyFebin/HackAsandboX@" + doc.get("commit", ""),
            "description": "Vendored HackaSandbox Sovereign OS source snapshot (%d files, per-file SHA-256 manifest)"
                           % len(doc.get("files", {})),
            "hashes": [{"alg": "SHA-256", "content": hashlib.sha256(raw).hexdigest()}],
            "externalReferences": [{"type": "vcs", "url": doc.get("repository", "https://github.com/CodesbyFebin/HackAsandboX")}],
            "licenses": [{"license": {"id": "MIT"}}],
        })

    # HackaSandbox (vendored source) dependencies from its pnpm lockfile
    hsx_lock = os.path.join(ROOT, "integrations", "hackasandbox", "source", "pnpm-lock.yaml")
    if os.path.exists(hsx_lock):
        try:
            import yaml
            doc = yaml.safe_load(open(hsx_lock, encoding="utf-8")) or {}
            seen_purls = {(c.get("purl") or "") for c in comps}    # the npm SBOM spells scoped names differently
            for key in sorted((doc.get("packages") or {}).keys()):
                base = str(key).split("(")[0]                      # drop the peer suffix
                at = base.find("@", 1) if base.startswith("@") else base.find("@")
                if at <= 0:
                    continue
                name, version = base[:at], base[at + 1:]
                purl = "pkg:npm/" + name.replace("@", "%40") + "@" + version
                if purl in seen_purls:
                    continue
                seen_purls.add(purl)
                comps.append({"type": "library", "bom-ref": "hackasandbox-vendored|%s@%s" % (name, version),
                              "name": name, "version": version, "purl": purl,
                              "properties": [{"name": "bugython:component-source",
                                              "value": "hackasandbox-vendored pnpm-lock.yaml"}]})
            print("HackaSandbox lockfile packages added:", len(doc.get("packages") or {}))
        except Exception as e:                                  # the SBOM must still build without PyYAML
            print("skipping the HackaSandbox lockfile:", e)

    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "serialNumber": "urn:uuid:" + str(uuid.uuid4()),
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tools": {"components": [{"type": "application", "name": "cyclonedx-py + @cyclonedx/cyclonedx-npm"}]},
            "component": {
                "type": "application",
                "bom-ref": "bugython-ultimate",
                "name": "bugython-ultimate-max-pro",
                "version": "4.0.0-maxpro",
                "description": "Bugython Ultimate 4.0 MAX PRO — the Verifiable Cybersecurity OS",
                "licenses": [{"license": {"id": "MIT"}}],
            },
        },
        "components": comps,
    }

    try:
        from cyclonedx.validation.json import JsonStrictValidator
        from cyclonedx.schema import SchemaVersion
        err = JsonStrictValidator(SchemaVersion.V1_6).validate_str(json.dumps(bom))
        if err is not None:
            sys.exit("SBOM does not validate against the CycloneDX 1.6 schema: %s" % str(err)[:500])
        print("validated against the CycloneDX 1.6 schema")
    except ImportError:
        print("cyclonedx validator not installed — skipping schema validation")

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(bom, fh, indent=1)
        fh.write("\n")
    print("wrote", OUT, "-", len(comps), "components")


if __name__ == "__main__":
    main()
