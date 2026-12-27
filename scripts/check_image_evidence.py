#!/usr/bin/env python3
"""Fail closed on invalid/incomplete installed-image SBOMs and report scan results."""
import argparse
import json
from collections import Counter
from pathlib import Path

from cyclonedx.schema import SchemaVersion
from cyclonedx.validation.json import JsonStrictValidator


def summarize_bom(bom, role):
    if bom.get("bomFormat") != "CycloneDX" or bom.get("specVersion") != "1.6":
        raise ValueError("expected CycloneDX 1.6 image SBOM")
    error = JsonStrictValidator(SchemaVersion.V1_6).validate_str(json.dumps(bom))
    if error is not None:
        raise ValueError("invalid image SBOM: " + str(error)[:500])
    components = bom.get("components", [])
    if not components:
        raise ValueError("empty installed-image inventory")
    names = {c.get("name") for c in components}
    expected = {"web-build": {"react", "vite"}, "application-runtime": {"cryptography", "psycopg", "psycopg-binary"}}[role]
    if not expected.issubset(names):
        raise ValueError("missing installed application packages: " + str(expected - names))
    ecosystems = Counter()
    license_missing = []
    for component in components:
        purl = component.get("purl", "")
        ecosystems[purl[4:].split("/", 1)[0] if purl.startswith("pkg:") else "other"] += 1
        if not component.get("licenses"):
            license_missing.append({"name": component["name"], "version": component.get("version", ""),
                                    "purl": purl})
    if not ecosystems.get("deb") or not ecosystems.get("npm" if role == "web-build" else "pypi"):
        raise ValueError("missing OS or application package ecosystem")
    return {"components": len(components), "ecosystems": dict(sorted(ecosystems.items())),
            "license_metadata_missing": license_missing,
            "license_review_complete": False}


def summarize_scan(report):
    matches = report.get("matches")
    if not isinstance(matches, list) or not isinstance(report.get("descriptor"), dict):
        raise ValueError("invalid or truncated vulnerability report")
    counts = Counter()
    for match in matches:
        severity = match["vulnerability"]["severity"].lower()
        if severity not in {"critical", "high", "medium", "low", "negligible", "unknown"}:
            raise ValueError("unrecognized vulnerability severity: " + severity)
        counts[severity] += 1
    return {"matches": len(matches), "severity_counts": dict(sorted(counts.items())),
            "high_or_critical": counts["high"] + counts["critical"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    root = args.directory
    result = {}
    for role in ("web-build", "application-runtime"):
        bom = json.loads((root / (role + ".cdx.json")).read_text())
        scan = json.loads((root / (role + ".vulnerabilities.json")).read_text())
        result[role] = {"inventory": summarize_bom(bom, role), "vulnerabilities": summarize_scan(scan)}
        summary = result[role]
        print(role, "components", summary["inventory"]["components"],
              "license metadata missing", len(summary["inventory"]["license_metadata_missing"]),
              "vulnerabilities", summary["vulnerabilities"]["severity_counts"])
    (root / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    if any(s["vulnerabilities"]["high_or_critical"] for s in result.values()):
        raise SystemExit("high/critical installed-image vulnerability gate failed")


if __name__ == "__main__":
    main()
