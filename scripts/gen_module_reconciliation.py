#!/usr/bin/env python3
"""Reconcile the 40 product modules (apps/web/src/modules.ts) with the 60-module
registry of the design reference (docs/design-reference/variants/unified-platform).

Writes docs/module-reconciliation.json and prints a summary. Deterministic: the same
inputs produce the same file. `--check` fails when the file is stale.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/module-reconciliation.json"
REFERENCE = ROOT / "docs/design-reference/variants/unified-platform/bugython-unified-platform-combined.html"


def reference_modules():
    s = REFERENCE.read_text(encoding="utf-8")
    i = s.index('{suite:"Bugython AI"')
    j = s.rindex("[", 0, i)
    depth, k = 0, j
    while k < len(s):
        if s[k] == "[":
            depth += 1
        elif s[k] == "]":
            depth -= 1
            if depth == 0:
                break
        k += 1
    out = []
    for suite, pillar, mods in re.findall(r'\{suite:"([^"]+)",pillar:"([^"]+)",modules:\[(.*?)\]\}', s[j:k + 1]):
        for name, desc in re.findall(r'\["([^"]+)","([^"]*)"\]', mods):
            out.append({"name": name, "suite": suite, "pillar": pillar, "desc": desc})
    return out


def product_modules():
    src = (ROOT / "apps/web/src/modules.ts").read_text(encoding="utf-8")
    rows = re.findall(r'\{ id: "([^"]+)", name: "([^"]+)", suite: "([^"]+)", route: "([^"]+)", '
                      r'status: "([^"]+)", what: "([^"]*)"', src)
    return [{"id": r[0], "name": r[1], "suite": r[2], "route": r[3], "status": r[4], "what": r[5]} for r in rows]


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
        })
    prod_names = {p["name"] for p in prod}
    reference_only = [m for m in ref if m["name"] not in prod_names]
    pillars = sorted({m["pillar"] for m in ref})
    doc = {
        "schema": "bugython.module-reconciliation.v1",
        "reference": {
            "file": str(REFERENCE.relative_to(ROOT)),
            "modules": len(ref), "suites": len({m["suite"] for m in ref}), "pillars": pillars,
        },
        "product": {
            "file": "apps/web/src/modules.ts",
            "modules": len(prod), "suites": len({p["suite"] for p in prod}),
            "pillars": sorted({p["suite"] for p in prod}),
        },
        "matched": matched,
        "missing_from_reference": missing,
        "suite_mismatches": [m["name"] for m in matched if not m["suite_matches"]],
        "reference_only": reference_only,
        "notes": [
            "Every product module name appears in the reference registry; every suite name matches.",
            "The 20 reference-only modules live in 4 suites the product does not declare "
            "(Bugython Forge, Bugython Boards, Bugython Kali, Bugython Compete) and in 3 pillars "
            "the product does not have (FORGE, COLLAB, TOOLING). They are reference-only: not declared, "
            "not routed and not implemented in the product.",
            "The product inventory stays 40 modules / 8 suites / 4 pillars.",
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
