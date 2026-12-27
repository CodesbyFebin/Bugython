#!/usr/bin/env python3
import argparse, hashlib, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from osrp.receipt import *
def main():
    p=argparse.ArgumentParser(prog="osrp"); sub=p.add_subparsers(dest="cmd")
    sub.add_parser("keygen")
    a=sub.add_parser("verify"); a.add_argument("file")
    a=sub.add_parser("scope-check"); a.add_argument("policy"); a.add_argument("target")
    a.add_argument("--method",default="GET"); a.add_argument("--action",default="test")
    a=sub.add_parser("evidence-check"); a.add_argument("file")
    a=sub.add_parser("bundle"); a.add_argument("file"); a.add_argument("--anchor", default=None)
    sub.add_parser("demo")
    args=p.parse_args()
    if args.cmd=="keygen":
        print(json.dumps(keygen(),indent=2)); print("Keep seed_hex secret. Share public_key_hex only.")
    elif args.cmd=="verify":
        ok,reasons=verify_receipt(json.load(open(args.file)))
        print("VERIFIED" if ok else "REJECTED: "+", ".join(reasons)); sys.exit(0 if ok else 1)
    elif args.cmd=="scope-check":
        print(json.dumps(evaluate_scope(json.load(open(args.policy)),args.target,args.method,args.action),indent=2))
    elif args.cmd=="evidence-check":
        print(json.dumps(evidence_gate(json.load(open(args.file))),indent=2))
    elif args.cmd=="bundle":
        # Offline verification of a GET /receipts/export bundle: every signature, the
        # prev_event links, and optionally a Merkle anchor over the receipt hashes.
        doc=json.load(open(args.file)); recs=doc.get("receipts") or []
        problems=[]; prev=None
        pub=doc.get("public_key")
        for i,r in enumerate(recs):
            if "payload" in r and "signature" in r and "osrp_version" not in r:
                # Bugython app receipt: JCS(payload) -> sha256 -> Ed25519 signature
                ok=False
                try:
                    from osrp.jcs import canonicalize
                    c=canonicalize(r["payload"]); raw=c if isinstance(c,bytes) else c.encode()
                    ok=(hashlib.sha256(raw).hexdigest()==r.get("sha256") and pub is not None and
                        ed25519_verify(bytes.fromhex(pub), raw, bytes.fromhex(r["signature"])))
                except Exception:
                    ok=False
                if not ok: problems.append("receipt %d: signature or digest is invalid" % i)
            else:
                ok,reasons=verify_receipt(r)
                if not ok: problems.append("receipt %d: %s" % (i,", ".join(reasons)))
            p=r.get("payload") or {}
            if prev is not None and p.get("prev_event")!=prev: problems.append("receipt %d does not link to the previous receipt" % i)
            prev=r.get("sha256")
        if args.anchor:
            leaves=[r.get("sha256") for r in recs]; level=leaves[:]
            while len(level)>1:
                if len(level)%2: level.append(level[-1])
                level=[hashlib.sha256((level[i]+level[i+1]).encode()).hexdigest() for i in range(0,len(level),2)]
            if not level or level[0]!=args.anchor: problems.append("merkle anchor does not match the bundle")
        print("VERIFIED: %d receipts" % len(recs) if not problems else "REJECTED: "+"; ".join(problems[:20]))
        sys.exit(0 if not problems else 1)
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
