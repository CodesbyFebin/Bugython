#!/usr/bin/env python3
# Minimal MCP-style stdio JSON-RPC server. Read-only verification tools only.
# No execution, scanning or network tools are exposed.
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from osrp.receipt import verify_receipt, evaluate_scope, evidence_gate
TOOLS=[
 {"name":"osrp_verify","description":"Verify an OSRP receipt envelope offline",
  "inputSchema":{"type":"object","required":["receipt"],"properties":{"receipt":{"type":"object"}}}},
 {"name":"scope_check","description":"Evaluate a target against a ScopeGuard policy, fail closed",
  "inputSchema":{"type":"object","required":["policy","target"],"properties":{
    "policy":{"type":"object"},"target":{"type":"string"},
    "method":{"type":"string"},"action":{"type":"string"}}}},
 {"name":"evidence_gate","description":"Score evidence completeness before triage",
  "inputSchema":{"type":"object","required":["report"],"properties":{"report":{"type":"object"}}}},
]
def call_tool(name,args):
    if name=="osrp_verify":
        ok,reasons=verify_receipt(args["receipt"]); return {"verified":ok,"reasons":reasons}
    if name=="scope_check":
        return evaluate_scope(args["policy"],args["target"],args.get("method","GET"),args.get("action","test"))
    if name=="evidence_gate":
        return evidence_gate(args["report"])
    raise ValueError("unknown tool "+name)
def main():
    for line in sys.stdin:
        if not line.strip(): continue
        req=json.loads(line); method=req.get("method"); rid=req.get("id")
        try:
            if method=="initialize":
                result={"protocolVersion":"2024-11-05","serverInfo":{"name":"bugython-osrp","version":"1.1.0"},"capabilities":{"tools":{}}}
            elif method=="tools/list":
                result={"tools":TOOLS}
            elif method=="tools/call":
                params=req.get("params",{})
                out=call_tool(params["name"],params.get("arguments",{}))
                result={"content":[{"type":"text","text":json.dumps(out)}],"isError":False}
            else:
                raise ValueError("unknown method "+str(method))
            print(json.dumps({"jsonrpc":"2.0","id":rid,"result":result}),flush=True)
        except Exception as e:
            print(json.dumps({"jsonrpc":"2.0","id":rid,"error":{"code":-32000,"message":str(e)}}),flush=True)
if __name__=="__main__": main()
