#!/usr/bin/env python3
"""Reconcile the 40 product modules (apps/web/src/modules.ts) with the 60-module
registry of the design reference (docs/design-reference/variants/unified-platform).

Writes docs/module-reconciliation.json and prints a summary. Deterministic: the same
inputs produce the same file. `--check` fails when the file is stale.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/module-reconciliation.json"
REFERENCE = ROOT / "docs/design-reference/variants/unified-platform/bugython-unified-platform-4.html.txt"


def distinct(rows, key, label):
    values = [row[key] for row in rows]
    if not values or len(values) != len(set(values)):
        raise ValueError(f"empty or duplicate {label}")


def reference_modules(source=None):
    # Parse the static registry, never run the uploaded JavaScript. Require every
    # registry row and module tuple to match; silently dropping a row is unsafe.
    s = REFERENCE.read_text(encoding="utf-8") if source is None else source
    registry = re.findall(r"(?ms)^const SUITES=\[\s*(.*?)^\];", s)
    if len(registry) != 1:
        raise ValueError("expected exactly one reference suite registry")
    suite_pat = re.compile(r'\s*\{suite:"([^"]+)",pillar:"([^"]+)",modules:(\[.*?\])\},')
    remaining = registry[0]
    out, suites = [], []
    while remaining.strip():
        m = suite_pat.match(remaining)
        if not m:
            raise ValueError("unparsed reference suite")
        suite, pillar, raw = m.groups()
        modules = json.loads(raw)
        if (not isinstance(modules, list) or not modules or
                any(not isinstance(row, list) or len(row) != 2 or
                    any(not isinstance(v, str) or not v for v in row) for row in modules)):
            raise ValueError("invalid reference modules")
        suites.append({"suite": suite})
        out.extend({"name": name, "suite": suite, "pillar": pillar, "desc": desc}
                   for name, desc in modules)
        remaining = remaining[m.end():]
    distinct(suites, "suite", "reference suites")
    distinct(out, "name", "reference modules")
    return out


def product_modules(source=None):
    src = (ROOT / "apps/web/src/modules.ts").read_text(encoding="utf-8") if source is None else source
    registry = re.findall(r"(?ms)^export const MODULES: ModuleDef\[\] = \[\s*(.*?)^\];", src)
    if len(registry) != 1:
        raise ValueError("expected exactly one product module registry")
    row_pat = re.compile(r'\s*\{ id: "([^"]+)", name: "([^"]+)", suite: "([^"]+)", route: "([^"]+)", '
                         r'status: "([^"]+)", what: "([^"]*)" \},')
    remaining, rows = registry[0], []
    while remaining.strip():
        m = row_pat.match(remaining)
        if not m:
            raise ValueError("unparsed product module")
        rows.append(dict(zip(("id", "name", "suite", "route", "status", "what"), m.groups())))
        remaining = remaining[m.end():]
    for key in ("id", "name", "route"):
        distinct(rows, key, f"product module {key}")
    pillars = re.findall(r"(?ms)^export const PILLARS:.*?= \[\s*(.*?)^\];", src)
    if len(pillars) != 1:
        raise ValueError("expected exactly one product pillar registry")
    pillar_pat = re.compile(r'\s*\{ name: "([^"]+)", suites: (\[[^\]]+\]) \},')
    remaining, by_suite, names = pillars[0], {}, []
    while remaining.strip():
        m = pillar_pat.match(remaining)
        if not m:
            raise ValueError("unparsed product pillar")
        pillar, suites = m.groups()
        names.append({"name": pillar})
        for suite in json.loads(suites):
            if suite in by_suite:
                raise ValueError("duplicate suite in product pillars")
            by_suite[suite] = pillar
        remaining = remaining[m.end():]
    distinct(names, "name", "product pillars")
    if set(by_suite) != {r["suite"] for r in rows}:
        raise ValueError("product pillars do not cover exact declared suites")
    for row in rows:
        row["pillar"] = by_suite[row["suite"]]
    return rows


def build():
    ref = reference_modules()
    prod = product_modules()
    by_name = {m["name"]: m for m in ref}
    matched, missing = [], []
    for p in prod:
        r = by_name.get(p["name"])
        if not r:
            missing.append(p["name"])
            continue
        matched.append({
            "name": p["name"], "suite": p["suite"], "route": p["route"], "status": p["status"],
            "product_says": p["what"],
            "reference_suite": r["suite"], "reference_pillar": r["pillar"], "reference_desc": r["desc"],
            "suite_matches": r["suite"] == p["suite"],
            "product_pillar": p["pillar"], "pillar_matches": r["pillar"] == p["pillar"],
        })
    prod_names = {p["name"] for p in prod}
    reference_only = [m for m in ref if m["name"] not in prod_names]
    pillars = sorted({m["pillar"] for m in ref})
    doc = {
        "schema": "bugython.module-reconciliation.v1",
        "reference": {
            "file": str(REFERENCE.relative_to(ROOT)),
            "sha256": hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
            "modules": len(ref), "suites": len({m["suite"] for m in ref}), "pillars": pillars,
        },
        "product": {
            "file": "apps/web/src/modules.ts",
            "modules": len(prod), "suites": len({p["suite"] for p in prod}),
            "pillars": sorted({p["pillar"] for p in prod}),
        },
        "matched": matched,
        "missing_from_reference": missing,
        "suite_mismatches": [m["name"] for m in matched if not m["suite_matches"]],
        "pillar_mismatches": [m["name"] for m in matched if not m["pillar_matches"]],
        "reference_only": reference_only,
        "notes": [
            "Name, suite and pillar comparisons are static inventory evidence, not functional tests.",
            "Reference-only modules are not declared or routed in the product registry.",
            "Historical combined reference is retained separately; this is the user-supplied fourth revision.",
        ],
    }
    return json.dumps(doc, indent=1, ensure_ascii=False) + "\n"


def main():
    result = build()
    if "--check" in sys.argv:
        if OUT.read_text(encoding="utf-8") != result:
            raise SystemExit("module reconciliation is stale: run scripts/gen_module_reconciliation.py")
        print("module reconciliation in sync")
        return
    OUT.write_text(result, encoding="utf-8")
    doc = json.loads(result)
    print("wrote %s — %d product modules, %d matched, %d suite mismatches, %d reference-only"
          % (OUT.relative_to(ROOT), doc["product"]["modules"], len(doc["matched"]),
             len(doc["suite_mismatches"]), len(doc["reference_only"])))


if __name__ == "__main__":
    main()
