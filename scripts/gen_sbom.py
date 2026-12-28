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
from verify_container_pins import validate_pins
from sqlite_backport import SOURCE as SQLITE_SOURCE, PATCHES as SQLITE_FIXES, VERSION as SQLITE_VERSION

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


def external_components():
    """Container images read from the files that use them, plus hash-pinned native and model artifacts."""
    out = []
    pins = validate_pins(json.loads((ROOT / "docs/container-images.json").read_text()),
                         (ROOT / "Dockerfile").read_text())
    for path, pattern, use in (("Dockerfile", r"(?m)^FROM\s+(\S+)", "required"),
                               (".github/workflows/ci.yml", r"(?m)^\s+image:\s*(\S+)", "excluded")):
        file = ROOT / path
        for ref in sorted(set(re.findall(pattern, file.read_text()))) if file.exists() else []:
            image, _, digest = ref.partition("@sha256:")
            name, _, tag = image.partition(":")
            if path == "Dockerfile" and not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError("Dockerfile base requires an immutable SHA-256 digest: " + ref)
            item = {"type": "container", "name": name, "version": tag or "latest", "bom-ref": "container:" + image,
                    "purl": "pkg:docker/" + name + "@" + (tag or "latest"),
                    "scope": use, "properties": [{"name": "bugython:declared-in", "value": path},
                                                 {"name": "bugython:digest-pinned", "value": str(bool(digest)).lower()}]}
            if path == "Dockerfile":
                role = "web-build" if name == "node" else "application-runtime"
                item["properties"].append({"name": "bugython:image-role", "value": role})
                for platform, child in sorted(pins[role]["linux_platforms"].items()):
                    item["properties"].append({"name": "bugython:platform-index:" + platform, "value": child})
            if digest:
                item["hashes"] = [{"alg": "SHA-256", "content": digest}]
            out.append(item)
    build_tools = json.loads((ROOT / "docs/container-build-tools.json").read_text())
    if build_tools["schema"] != "bugython.container-build-tools.v1":
        raise ValueError("invalid build tool pins")
    for platform in ("linux-x64-musl", "linux-arm64-musl"):
        tool = build_tools["pnpm"][platform]
        integrity = tool["integrity"]
        if not integrity.startswith("sha512-"):
            raise ValueError("invalid build tool integrity")
        digest = base64.b64decode(integrity.removeprefix("sha512-"), validate=True)
        if len(digest) != 64:
            raise ValueError("invalid build tool digest")
        version = build_tools["pnpm"]["version"]
        out.append({"type": "application", "name": "@pnpm/exe." + platform,
                    "version": version, "bom-ref": "build-tool:pnpm:" + platform,
                    "purl": "pkg:npm/%40pnpm/exe." + platform + "@" + version,
                    "scope": "required", "hashes": [{"alg": "SHA-512", "content": digest.hex()}],
                    "externalReferences": [{"type": "distribution", "url": tool["url"]}],
                    "properties": [{"name": "bugython:role", "value": "web image build only; not shipped in application runtime"}]})
    for name, version in sorted(build_tools["alpineCorrections"].items()):
        out.append({"type": "library", "name": name, "version": version,
                    "bom-ref": "image-apk:" + name, "purl": "pkg:apk/alpine/" + name + "@" + version,
                    "scope": "required", "properties": [{"name": "bugython:role", "value": "declared exact Alpine image correction; installed scan required"}]})
    # Record source and patch inputs separately from installed APK metadata.
    out.append({"type": "library", "name": "sqlite-backport-source", "version": SQLITE_VERSION,
                "bom-ref": "image-source:sqlite-backport", "scope": "required",
                "purl": "pkg:generic/sqlite@" + SQLITE_VERSION,
                "hashes": [{"alg": "SHA-256", "content": SQLITE_SOURCE[1]}],
                "externalReferences": [{"type": "distribution", "url": SQLITE_SOURCE[0]}] +
                    [{"type": "vcs", "url": "https://github.com/sqlite/sqlite/commit/" + commit}
                     for _, commit, _ in SQLITE_FIXES],
                "properties": [{"name": "bugython:role", "value": "source archive hash; installed binary hash retained separately; no scanner exception"}] +
                    [{"name": "bugython:upstream-patch-sha256:" + cve, "value": digest}
                     for cve, _, digest in SQLITE_FIXES]})
    manifest = json.loads((ROOT / "docs/external-artifacts.json").read_text())
    qualification = manifest["qualification"]
    if not re.fullmatch(r"[0-9a-f]{40}", qualification["commit"]):
        raise ValueError("invalid qualification commit")
    qual_ref = "external:hackasandbox-qualification"
    workflow = {"type": "application", "name": "HackaSandbox standalone qualification",
                "version": qualification["commit"], "bom-ref": qual_ref,
                "purl": "pkg:github/CodesbyFebin/HackAsandboX@" + qualification["commit"],
                "scope": "excluded",
                "externalReferences": [{"type": "vcs", "url": qualification["workflow"]},
                                       {"type": "build-system", "url": qualification["run"]}],
                "properties": [{"name": "bugython:role", "value": "external CI evidence only; not a shipped or enabled runtime"}]}
    artifact_refs = []
    for a in manifest["artifacts"]:
        if not re.fullmatch(r"[0-9a-f]{64}", a["sha256"]):
            raise ValueError("unpinned external artifact: " + a["name"])
        artifact_refs.append("external:" + a["name"])
        out.append({"type": a["type"], "name": a["name"], "version": a["version"], "bom-ref": "external:" + a["name"],
                    "purl": a.get("purl", ""),
                    "scope": "excluded", "hashes": [{"alg": "SHA-256", "content": a["sha256"]}],
                    "externalReferences": [{"type": "distribution", "url": a["url"]}],
                    "properties": [{"name": "bugython:identity-kind", "value": a["identity_kind"]},
                                   {"name": "bugython:qualification-run", "value": qualification["run"]}]})
    out.append(workflow)
    scanner_refs = []
    for role in ("sbom-scanner", "vulnerability-scanner"):
        item = pins[role]
        ref = "image-qualification:" + role
        scanner_refs.append(ref)
        out.append({"type": "container", "name": item["repository"], "version": item["index_digest"],
                    "bom-ref": ref, "scope": "excluded",
                    "purl": "pkg:docker/" + item["repository"] + "@" + quote(item["index_digest"], safe=""),
                    "hashes": [{"alg": "SHA-256", "content": item["index_digest"].removeprefix("sha256:")}],
                    "properties": [{"name": "bugython:image-role", "value": role},
                                   {"name": "bugython:role", "value": "qualification tool; not shipped"}]})
    image_qual_ref = "external:bugython-image-qualification"
    out.append({"type": "application", "name": "Bugython installed-image qualification", "version": "v1",
                "bom-ref": image_qual_ref, "scope": "excluded",
                "purl": "pkg:generic/bugython-image-qualification@v1",
                "properties": [{"name": "bugython:workflow", "value": ".github/workflows/image-qualification.yml"}]})
    return out, [{"ref": c["bom-ref"], "dependsOn": sorted(artifact_refs) if c["bom-ref"] == qual_ref else
                  sorted(scanner_refs) if c["bom-ref"] == image_qual_ref else []} for c in out]


def generate():
    vendor, dependencies = vendor_inventory()
    python = python_components()
    web, web_direct, web_edges = npm_components()
    external, external_edges = external_components()
    local = python + web + external
    bom = {"bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
           "metadata": {"timestamp": "1970-01-01T00:00:00Z",
                        "tools": {"components": [{"type": "application", "name": "Bugython gen_sbom.py"}]},
                        "properties": [{"name": "bugython:timestamp-purpose", "value": "fixed reproducibility epoch; not a trusted timestamp"},
                                       {"name": "bugython:scope", "value": "pinned source dependencies; installed binaries and external runtime images not attested"}],
                        "component": {"type": "application", "bom-ref": APP_REF,
                                      "name": "bugython-ultimate-max-pro", "version": "4.0.0-maxpro",
                                      "licenses": [{"license": {"id": "MIT"}}]}},
           "components": local + [vendor],
           "dependencies": [{"ref": APP_REF, "dependsOn": sorted([VENDOR_REF] + web_direct +
                             [c["bom-ref"] for c in python] +
                             [c["bom-ref"] for c in external if c.get("scope") == "required"])}] +
                           external_edges +
                           [{"ref": c["bom-ref"], "dependsOn": [
                               other["bom-ref"] for other in python
                               if other["name"] in {"cryptography": {"cffi"}, "cffi": {"pycparser"},
                                                   "psycopg": {"psycopg-binary", "typing-extensions", "tzdata"}}
                               .get(c["name"], set())]} for c in python] +
                           web_edges + dependencies}
    # Every inventoried component has a graph record, and no edge is dangling.
    refs = [APP_REF] + [c["bom-ref"] for c in bom["components"]] + [
        c["bom-ref"] for c in vendor["components"]]
    graph = [d["ref"] for d in bom["dependencies"]]
    if len(set(refs)) != len(refs) or len(set(graph)) != len(graph) or set(refs) != set(graph):
        raise ValueError("incomplete or duplicate SBOM dependency graph")
    if any(set(d["dependsOn"]) - set(refs) for d in bom["dependencies"]):
        raise ValueError("dangling SBOM dependency reference")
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
