#!/usr/bin/env python3
"""Deterministic CycloneDX 1.6 inventory from pinned source inputs.

Includes the frozen HackaSandbox snapshot BOM and its dependency graph, not
an assertion that newer upstream or external container artifacts are installed.
An absent schema validator is a hard error. No network access is required.
"""
import argparse
import base64
import copy
import hashlib
import json
import re
import uuid
from pathlib import Path
from urllib.parse import quote

from cyclonedx.schema import SchemaVersion
from cyclonedx.validation.json import JsonStrictValidator
from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/sbom.cdx.json"
VENDOR = ROOT / "integrations/hackasandbox"
APP_REF = "bugython-ultimate"
VENDOR_REF = "hackasandbox-sovereign-os"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def validate(bom):
    err = JsonStrictValidator(SchemaVersion.V1_6).validate_str(json.dumps(bom))
    if err is not None:
        raise ValueError("invalid CycloneDX 1.6 SBOM: " + str(err)[:500])


def python_components():
    components = []
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        item = line.strip()
        if not item or item.startswith("#"):
            continue
        req = Requirement(item)
        specs = list(req.specifier)
        if len(specs) != 1 or specs[0].operator != "==" or "*" in specs[0].version:
            raise ValueError("unlocked Python requirement: " + item)
        version = specs[0].version
        name = req.name.lower().replace("_", "-")
        component = {"type": "library", "name": name, "version": version,
                     "purl": "pkg:pypi/" + name + "@" + version,
                     "bom-ref": "python:" + name + "@" + version}
        if req.marker:
            component["scope"] = "optional"
            component["properties"] = [{"name": "bugython:environment-marker", "value": str(req.marker)}]
        components.append(component)
    return components


def npm_components():
    packages = json.loads((ROOT / "apps/web/package-lock.json").read_text())["packages"]
    components = []
    for path, entry in sorted(packages.items()):
        if path == "":
            continue
        if not path.startswith("node_modules/"):
            raise ValueError("unexpected npm lock path: " + path)
        name = entry.get("name", path.rsplit("node_modules/", 1)[-1])
        version = entry["version"]
        match = re.fullmatch(r"(sha(?:256|384|512))-([A-Za-z0-9+/=]+)", entry.get("integrity", ""))
        if not match:
            raise ValueError("missing npm integrity: " + path)
        raw = base64.b64decode(match[2], validate=True)
        if len(raw) != int(match[1][3:]) // 8:
            raise ValueError("invalid npm integrity: " + path)
        component = {"type": "library", "name": name, "version": version,
                     "bom-ref": "web:" + path,
                     "purl": "pkg:npm/" + quote(name, safe="/") + "@" + quote(version, safe=""),
                     "hashes": [{"alg": "SHA-" + match[1][3:], "content": raw.hex()}]}
        if entry.get("dev") or entry.get("optional"):
            component["scope"] = "optional"
        if entry.get("license"):
            component["licenses"] = [{"expression": entry["license"]}]
        components.append(component)
    # Resolve installed dependency names using npm's node_modules ancestry.
    def resolve(path, name):
        parts = path.split("/") if path else []
        while True:
            candidate = "/".join(parts + ["node_modules", name])
            if candidate in packages:
                return "web:" + candidate
            if not parts:
                return None
            # Move from nested package install to containing install root.
            i = len(parts) - 1 - parts[::-1].index("node_modules")
            parts = parts[:i]

    def edges(path, entry, include_dev=False):
        required = dict(entry.get("dependencies", {}))
        if include_dev:
            required.update(entry.get("devDependencies", {}))
        optional = {**entry.get("optionalDependencies", {}), **entry.get("peerDependencies", {})}
        out = []
        for name in sorted(set(required) | set(optional)):
            ref = resolve(path, name)
            if ref:
                out.append(ref)
            elif name in required and name not in optional:
                raise ValueError("locked npm dependency missing: " + name)
        return sorted(set(out))

    return components, edges("", packages[""], True), [
        {"ref": "web:" + path, "dependsOn": edges(path, entry)}
        for path, entry in sorted(packages.items()) if path]


def vendor_inventory():
    manifest_raw = (VENDOR / "source-manifest.json").read_bytes()
    manifest = json.loads(manifest_raw)
    rel = "docs/sbom.cdx.json"
    raw = (VENDOR / "source" / rel).read_bytes()
    if manifest["files"][rel]["sha256"] != sha(raw):
        raise ValueError("vendored BOM does not match frozen source manifest")
    bom = json.loads(raw)
    # Validate the upstream document against its own version before import.
    err = JsonStrictValidator(SchemaVersion.V1_5).validate_str(raw.decode())
    if err is not None:
        raise ValueError("invalid vendored CycloneDX 1.5 SBOM: " + str(err)[:500])
    upstream_root = bom["metadata"]["component"]["bom-ref"]
    refs = {upstream_root: VENDOR_REF}
    children = []
    for component in bom["components"]:
        child = copy.deepcopy(component)
        ref = child["bom-ref"]
        if ref in refs:
            raise ValueError("duplicate vendored BOM reference")
        refs[ref] = "hackasandbox:" + ref
        child["bom-ref"] = refs[ref]
        children.append(child)
    edges = [{"ref": refs[d["ref"]], "dependsOn": [refs[x] for x in d.get("dependsOn", [])]}
             for d in bom["dependencies"]]
    component = {"type": "application", "bom-ref": VENDOR_REF, "name": "hackasandbox-sovereign-os",
                 "version": manifest["commit"], "purl": "pkg:github/CodesbyFebin/HackAsandboX@" + manifest["commit"],
                 "hashes": [{"alg": "SHA-256", "content": sha(manifest_raw)}],
                 "externalReferences": [{"type": "vcs", "url": manifest["repository"]}],
                 "properties": [{"name": "bugython:source-bom-sha256", "value": sha(raw)}],
                 "components": children}
    return component, edges


def runtime_components():
    """Container base images and the pinned HackaSandbox runtime pieces (model, llama.cpp)."""
    return [
        {"type": "container", "bom-ref": "docker:python:3.12-slim", "name": "python", "version": "3.12-slim",
         "purl": "pkg:docker/python@3.12-slim",
         "properties": [{"name": "bugython:component-source",
                         "value": "Dockerfile stage 2 — tag, not digest-pinned"}]},
        {"type": "container", "bom-ref": "docker:node:20-slim", "name": "node", "version": "20-slim",
         "purl": "pkg:docker/node@20-slim",
         "properties": [{"name": "bugython:component-source",
                         "value": "Dockerfile stage 1 (web build) — tag, not digest-pinned"}]},
        {"type": "container", "bom-ref": "docker:node:24-bookworm-slim", "name": "node", "version": "24-bookworm-slim",
         "purl": "pkg:docker/node@24-bookworm-slim",
         "properties": [{"name": "bugython:component-source",
                         "value": "HackaSandbox rootless worker image; its qualification workflow resolves the digest at run time (SOVEREIGN_IMAGE)"}]},
        {"type": "machine-learning-model", "bom-ref": "huggingface:bartowski/SmolLM2-135M-Instruct-GGUF",
         "name": "SmolLM2-135M-Instruct-Q4_K_M.gguf", "version": "09816acd5d99df7be770d85ea30822623dab342c",
         "purl": "pkg:huggingface/bartowski/SmolLM2-135M-Instruct-GGUF@09816acd5d99df7be770d85ea30822623dab342c",
         "hashes": [{"alg": "SHA-256", "content": "2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d"}],
         "properties": [{"name": "bugython:component-source",
                         "value": "pinned by HackaSandbox .github/workflows/qualification.yml (gguf job); downloaded there, not bundled here"}]},
        {"type": "application", "bom-ref": "llama.cpp@b13717", "name": "llama.cpp", "version": "b13717",
         "purl": "pkg:github/ggml-org/llama.cpp@b13717",
         "hashes": [{"alg": "SHA-256", "content": "913894b59a774649742eb0bb846e5e084fe16cefec3803824768a3c9ae0dad81"}],
         "properties": [{"name": "bugython:component-source",
                         "value": "pinned llama.cpp build (llama-b13717-bin-ubuntu-x64.tar.gz) used by the HackaSandbox gguf qualification job"}]},
    ]


def generate():
    vendor, dependencies = vendor_inventory()
    python = python_components()
    web, web_direct, web_edges = npm_components()
    local = python + web
    bom = {"bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
           "metadata": {"timestamp": "1970-01-01T00:00:00Z",
                        "tools": {"components": [{"type": "application", "name": "Bugython gen_sbom.py"}]},
                        "properties": [{"name": "bugython:timestamp-purpose", "value": "fixed reproducibility epoch; not a trusted timestamp"},
                                       {"name": "bugython:scope", "value": "pinned source dependencies; installed binaries and external runtime images not attested"}],
                        "component": {"type": "application", "bom-ref": APP_REF,
                                      "name": "bugython-ultimate-max-pro", "version": "4.0.0-maxpro",
                                      "licenses": [{"license": {"id": "MIT"}}]}},
           "components": local + [vendor] + runtime_components(),
           "dependencies": [{"ref": APP_REF, "dependsOn": sorted([VENDOR_REF] + web_direct +
                             [c["bom-ref"] for c in python])}] +
                           [{"ref": c["bom-ref"], "dependsOn": [
                               other["bom-ref"] for other in python
                               if other["name"] in {"cryptography": {"cffi"}, "cffi": {"pycparser"},
                                                   "psycopg": {"psycopg-binary", "typing-extensions", "tzdata"}}
                               .get(c["name"], set())]} for c in python] +
                           web_edges + dependencies}
    bom["serialNumber"] = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, sha(json.dumps(bom, sort_keys=True).encode())))
    validate(bom)
    return json.dumps(bom, indent=1, ensure_ascii=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = generate()
    if args.check:
        if OUT.read_text() != result:
            raise SystemExit("SBOM is stale: run scripts/gen_sbom.py")
    else:
        OUT.write_text(result)
    print("Combined deterministic source SBOM validated against official CycloneDX schemas")


if __name__ == "__main__":
    main()
