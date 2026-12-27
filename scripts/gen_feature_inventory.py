"""Static inventory only; neither declared routes nor test names establish qualification."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
src = (ROOT / "apps/web/src/modules.ts").read_text()
app = (ROOT / "apps/web/src/App.tsx").read_text()
doc = (ROOT / "docs/MODULE-MATRIX.md").read_text()
spec = json.loads((ROOT / "docs/openapi.json").read_text())
module_re = r'\{ id: "([^"]+)", name: "([^"]+)", suite: "([^"]+)", route: "([^"]+)", status: "([^"]+)"'
def parse_routes(app):
    """Route -> component, handling grouped cases that share one page expression."""
    block = re.search(r'switch \(route\) \{(.*?)\n  \}', app, re.S).group(1)
    out, pending = {}, []
    for line in block.splitlines():
        pending += re.findall(r'case "([^"]+)":', line)
        m = re.search(r'page = <([A-Za-z0-9_]+)', line)
        if m:
            for c in pending:
                out[c] = m.group(1)
            pending = []
    return out


routes = parse_routes(app)
# modules without a `case` fall through to the default page expression (the workspace shell)
_default = re.search(r'default: page = mod \? <([A-Za-z0-9_]+)', app)
DEFAULT_COMPONENT = _default.group(1) if _default else None
pillars = {suite: pillar for pillar, group in re.findall(r'\{ name: "(AGENT|ATTACK|DEFEND|SECURE|FORGE|COLLAB|TOOLING)", suites: \[([^\]]+)\]', src)
           for suite in re.findall(r'"([^"]+)"', group)}
rows = {}
for row in doc.splitlines():
    if re.match(r'^\| \d+ \|', row):
        fields = [i.strip() for i in row.strip('|').split('|')]
        if len(fields) != 8:
            raise ValueError(f"invalid module documentation row: {row}")
        rows[fields[1].strip()] = fields          # keyed by module name: 5 modules share a workspace route
modules = []
for ident, name, suite, route, status in re.findall(module_re, src):
    fields = rows[name]
    # Include documentation verbatim (not verified as live behavior). Match path
    # strings only; a missing exact match can be a parameterized or historic path.
    mentioned = sorted(set(re.findall(r'(?<=[\s`])/[a-z][A-Za-z0-9_/-]*', fields[3])))
    modules.append({"id": ident, "name": name, "suite": suite, "pillar": pillars[suite],
                    "route": "#/" + route, "component": routes.get(route) or DEFAULT_COMPONENT,
                    "declared_ui_status": status, "documented_api": fields[3].replace('`', ""),
                    "documented_api_paths": mentioned,
                    "exact_openapi_path_matches": [p for p in mentioned if p in spec["paths"]],
                    "documented_tables": fields[4].replace('`', ""),
                    "documented_access": fields[5].replace('`', ""),
                    "documented_test_refs": fields[7].replace('`', ""),
                    "end_to_end_qualified": False})
assert len(modules) == len(rows) == 60
assert len({m["id"] for m in modules}) == 60
assert len({m["route"] for m in modules}) == 60          # every module has its own route
assert len(pillars) == 12 and len(set(pillars.values())) == 7
result = {"schema": "bugython.feature-inventory.v1",
          "assurance": "static declarations and documented mappings only; no functional gate awarded",
          "counts": {"modules": len(modules), "suites": len(pillars), "pillars": len(set(pillars.values())),
                     "engines_qualified": 0, "openapi_paths": len(spec["paths"])},
          "modules": modules}
(ROOT / "docs/feature-inventory.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
print(f"Static route inventory: {len(modules)} modules, {len(pillars)} suites, {len(set(pillars.values()))} pillars")
