#!/usr/bin/env python3
"""verify.py RECEIPT.json PUBKEYS
verify.py EXPORT.json PUBKEYS COUNT HEAD   (COUNT and HEAD kept separately: server.py checkpoint SPONSOR)"""
import json, sys
from app import verify_receipt, verify_events
d=json.load(open(sys.argv[1])); keys=sys.argv[2]
if "events" not in d: ok=verify_receipt(d,keys)
elif len(sys.argv)==5: ok=verify_events(d["events"],keys,int(sys.argv[3]),sys.argv[4])
else: sys.exit("an export needs COUNT and HEAD from a separately kept checkpoint")
print("VALID" if ok else "INVALID"); sys.exit(0 if ok else 1)
