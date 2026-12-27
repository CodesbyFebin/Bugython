#!/usr/bin/env python3
"""Generate the SDK clients from docs/openapi.json.

Writes:
  packages/sdk/python/bugython_sdk.py   (urllib, one method per operation)
  packages/sdk/typescript/index.ts           (fetch, one method per operation)

One method per operationId; the request body fields come from the OpenAPI
requestBody schema (required fields are positional, optional ones default to
None and are dropped from the body). The spec's SHA-256 is written into both
files; apps/api/test_sdk.py fails if the SDK and the spec drift apart.

Usage: python3 scripts/gen_sdk.py
"""
import hashlib, json, keyword, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = os.path.join(ROOT, "docs", "openapi.json")
PY_OUT = os.path.join(ROOT, "packages", "sdk", "python", "bugython_sdk.py")
TS_OUT = os.path.join(ROOT, "packages", "sdk", "typescript", "index.ts")


def camel(s):
    parts = s.split("_")
    return parts[0] + "".join(p[:1].upper() + p[1:] for p in parts[1:])


def ops(spec):
    out = []
    for path, item in spec["paths"].items():
        for method in ("get", "post"):
            if method in item:
                out.append((method.upper(), path, item[method]))
    return out


def body_schema(op):
    sch = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
    props = list(sch.get("properties", {}).keys())
    required = list(sch.get("required", []))
    return [p for p in props if p in required], [p for p in props if p not in required]


PY_HEADER = '''"""Bugython Ultimate 4.0 MAX PRO - Python client.

Generated from docs/openapi.json (spec sha256: {digest}).
Do not edit by hand: python3 scripts/gen_sdk.py regenerates this file.
"""
import json
import urllib.error
import urllib.request
from urllib.parse import quote

SPEC_SHA256 = "{digest}"


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__("%s: %s" % (status, message))
        self.status = status
        self.message = message


class BugythonClient:
    def __init__(self, base_url="http://127.0.0.1:8787", token=None, timeout=30):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def _request(self, method, path, body=None):
        data = None
        if body is not None:
            data = json.dumps({k: v for k, v in body.items() if v is not None}).encode()
        req = urllib.request.Request(self.base_url + path, data,
                                     {"Content-Type": "application/json"} if data else {})
        if self.token:
            req.add_header("Authorization", "Bearer " + self.token)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                raw = r.read()
                try:
                    return json.loads(raw) if raw else None
                except ValueError:               # e.g. GET / returns the SPA HTML
                    return raw.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read()).get("error", str(e))
            except Exception:
                msg = str(e)
            raise ApiError(e.code, msg) from None
'''

TS_HEADER = '''/* Bugython Ultimate 4.0 MAX PRO - TypeScript client.
 * Generated from docs/openapi.json (spec sha256: {digest}).
 * Do not edit by hand: python3 scripts/gen_sdk.py regenerates this file.
 */
export const SPEC_SHA256 = "{digest}";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(`${status}: ${message}`);
    this.status = status;
  }
}

export class BugythonClient {
  constructor(public baseUrl: string = "http://127.0.0.1:8787", public token?: string) {}

  private async request(method: string, path: string, body?: unknown): Promise<any> {
    const headers: Record<string, string> = {};
    if (this.token) headers["Authorization"] = "Bearer " + this.token;
    if (body !== undefined) headers["Content-Type"] = "application/json";
    const res = await fetch(this.baseUrl + path, {
      method, headers, body: body === undefined ? undefined : JSON.stringify(body),
    });
    const text = await res.text();
    let data: any = null;
    try { data = text ? JSON.parse(text) : null; } catch { data = text; }
    if (!res.ok) throw new ApiError(res.status, (data && data.error) || res.statusText);
    return data;
  }
'''


def parameter(field):
    name = re.sub(r"[^A-Za-z0-9_]", "_", field)
    if not name.isidentifier() or keyword.iskeyword(name) or name in ("self", "this", "class", "function", "var", "let", "const", "new", "delete", "default"):
        name = name + "_" if name.isidentifier() else "field_" + name
    return name


def path_parameters(path):
    return re.findall(r"\{([^{}]+)\}", path)


def gen_python(spec, digest):
    out = [PY_HEADER.replace("{digest}", digest)]
    for method, path, op in ops(spec):
        name = op["operationId"]
        req, opt = body_schema(op)
        req_pairs = [(parameter(p), p) for p in req]
        opt_pairs = [(parameter(p), p) for p in opt]
        path_pairs = [("path_" + parameter(p), p) for p in path_parameters(path)]
        params = ["self"] + [a for a, _ in path_pairs + req_pairs] + ["%s=None" % a for a, _ in opt_pairs]
        if len(params) != len(set(params)):
            raise ValueError("ambiguous SDK parameter in " + name)
        sig = ", ".join(params)
        doc = (op.get("summary") or "").replace('"', "'")
        route = repr(path)
        for arg, original in path_pairs:
            route += ".replace(" + repr("{" + original + "}") + ", quote(str(" + arg + "), safe=''))"
        lines = ['    def %s(%s):' % (name, sig), '        """%s (%s %s)"""' % (doc, method, path)]
        if method == "POST":
            fields = ", ".join('%s: %s' % (repr(orig), arg) for arg, orig in req_pairs + opt_pairs)
            lines.append('        out = self._request("POST", %s, {%s})' % (route, fields))
        else:
            lines.append('        out = self._request("GET", %s)' % route)
        if path == "/login" and method == "POST":
            lines.append('        if isinstance(out, dict) and out.get("token"):')
            lines.append('            self.token = out["token"]')
        if path == "/logout" and method == "POST":
            lines.append("        self.token = None")
        lines.append("        return out")
        out.append("\n".join(lines) + "\n")
    out.append("\nBugBountythonClient = BugythonClient  # legacy pre-rebrand name\n")
    return "\n".join(out)


def ts_parameter(field):
    name = parameter(field)
    if name in {"package","interface","implements","private","protected","public","static","enum",
                "arguments","eval","await","super","export","import","extends","debugger","with",
                "switch","case","default","delete","typeof","instanceof","void","function","this","new"}:
        name += "_"
    return name


def gen_ts(spec, digest):
    out = [TS_HEADER.replace("{digest}", digest)]
    for method, path, op in ops(spec):
        name = camel(op["operationId"])
        req, opt = body_schema(op)
        req_pairs = [(ts_parameter(p), p) for p in req]
        opt_pairs = [(ts_parameter(p), p) for p in opt]
        path_pairs = [("path_" + ts_parameter(p), p) for p in path_parameters(path)]
        params = [a + ": string | number" for a, _ in path_pairs] + [a + ": any" for a, _ in req_pairs] + [a + "?: any" for a, _ in opt_pairs]
        sig = ", ".join(params)
        doc = (op.get("summary") or "").replace("*/", "")
        route = json.dumps(path)
        for arg, original in path_pairs:
            route += ".replace(" + json.dumps("{" + original + "}") + ", encodeURIComponent(String(" + arg + ")))"
        lines = ["  /** %s (%s %s) */" % (doc, method, path)]
        lines.append("  async %s(%s): Promise<any> {" % (name, sig))
        if method == "POST":
            body = "{ " + ", ".join(json.dumps(orig) + ": " + arg for arg, orig in req_pairs + opt_pairs) + " }"
            lines.append('    const out = await this.request("POST", %s, %s);' % (route, body))
        else:
            lines.append('    const out = await this.request("GET", %s);' % route)
        if path == "/login" and method == "POST":
            lines.append("    if (out && out.token) this.token = out.token;")
        if path == "/logout" and method == "POST":
            lines.append("    this.token = undefined;")
        lines.append("    return out;")
        lines.append("  }")
        out.append("\n".join(lines))
    out.append("}")
    return "\n".join(out) + "\n"


def main():
    raw = open(SPEC, "rb").read()
    digest = hashlib.sha256(raw).hexdigest()
    spec = json.loads(raw)
    os.makedirs(os.path.dirname(PY_OUT), exist_ok=True)
    os.makedirs(os.path.dirname(TS_OUT), exist_ok=True)
    open(PY_OUT, "w", encoding="utf-8").write(gen_python(spec, digest))
    open(TS_OUT, "w", encoding="utf-8").write(gen_ts(spec, digest))
    n = len(ops(spec))
    print("wrote", PY_OUT, "-", n, "methods")
    print("wrote", TS_OUT, "-", n, "methods")
    print("spec sha256", digest)


if __name__ == "__main__":
    main()
