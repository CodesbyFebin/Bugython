#!/usr/bin/env python3
import argparse, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from osrp.receipt import *
def main():
    p=argparse.ArgumentParser(prog="osrp"); sub=p.add_subparsers(dest="cmd")
    sub.add_parser("keygen")
    a=sub.add_parser("verify"); a.add_argument("file")
    a=sub.add_parser("scope-check"); a.add_argument("policy"); a.add_argument("target")
    a.add_argument("--method",default="GET"); a.add_argument("--action",default="test")
    a=sub.add_parser("evidence-check"); a.add_argument("file")
    a=sub.add_parser("verify-platform-export", help="offline check against separately kept checkpoint and key pins")
    a.add_argument("export"); a.add_argument("checkpoint"); a.add_argument("public_keys"); a.add_argument("--tenant",required=True)
    sub.add_parser("demo")
    args=p.parse_args()
    if args.cmd=="keygen":
        print(json.dumps(keygen(),indent=2)); print("Keep seed_hex secret. Share public_key_hex only.")
    elif args.cmd=="verify":
        ok,reasons=verify_receipt(json.load(open(args.file)))
        print("VERIFIED" if ok else "REJECTED: "+", ".join(reasons)); sys.exit(0 if ok else 1)
    elif args.cmd=="verify-platform-export":
        from osrp.platform_chain import load_json, verify_export
        try:
            result=verify_export(load_json(args.export),load_json(args.checkpoint,1024*1024),
                load_json(args.public_keys,32*1024),args.tenant)
        except (OSError, ValueError, TypeError, RecursionError):
            result={"valid":False,"reason":"unreadable or invalid JSON input","independent_custody_verified":False}
        print(json.dumps(result,sort_keys=True)); sys.exit(0 if result["valid"] else 1)
    elif args.cmd=="scope-check":
        print(json.dumps(evaluate_scope(json.load(open(args.policy)),args.target,args.method,args.action),indent=2))
    elif args.cmd=="evidence-check":
        print(json.dumps(evidence_gate(json.load(open(args.file))),indent=2))
    elif args.cmd=="demo":
        k=keygen(); policy={"policy_id":"demo-1","allowed_domains":["sandbox.example"],
          "allowed_path_prefixes":["/api/"],"allowed_methods":["GET","POST"],
          "prohibited_actions":["dos","social_engineering"],"not_before":0,"not_after":4102444800}
        decision=evaluate_scope(policy,"https://api.sandbox.example/api/orders/1","GET")
        receipt=make_receipt("vulnerability",k["seed_hex"],{
          "authorization":{"policy_id":"demo-1","policy_digest":scope_digest(policy)},
          "target":{"identity":"api.sandbox.example","version":"demo"},
          "evidence":{"artifact_sha256":"a"*64},"researcher":pseudonym("demo-hunter","demo-salt"),
          "severity":{"cvss_vector":"CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N","score":6.5},
          "scope_decision":decision})
        print(json.dumps(receipt,indent=2)); print("verify:",verify_receipt(receipt))
    else: p.print_help()
if __name__=="__main__": main()
