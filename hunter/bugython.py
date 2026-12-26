#!/usr/bin/env python3
# Bugython Hunter Client v2.0.0 - authorized in-scope sandbox targets only.
import argparse, hashlib, json, os, sys, time, datetime, random, math
VERSION="2.0.0"
DATA_DIR=os.path.join(os.path.expanduser("~"),".bugython"); DATA_FILE=os.path.join(DATA_DIR,"data.json")
CHALLENGES=[
 ("BB-101","Kochi Night Hunt #07","NightPay","Web","sandbox.nightpay.example",500000,"Hard",31),
 ("BB-102","API Siege","FinEdge","API","api-sandbox.finedge.example",750000,"Expert",44),
 ("BB-105","Prompt Injection Arena","KeraAI Labs","AI/LLM","sandbox.kerai.example",300000,"Medium",18),
 ("BB-106","DeFi Contract Clash","ChainSetu","Smart Contract","testnet.chainsetu.example",1500000,"Expert",160),
 ("BB-107","E-commerce Flash Hunt","ShopMall","Web","sandbox.shopmall.example",250000,"Easy",4),
]
def load():
    try: return json.load(open(DATA_FILE,encoding="utf-8"))
    except Exception: return {"joined":[],"receipts":[]}
def save(d):
    os.makedirs(DATA_DIR,exist_ok=True); json.dump(d,open(DATA_FILE,"w",encoding="utf-8"),indent=2)
def find(cid):
    return next((c for c in CHALLENGES if c[0].lower()==str(cid).lower()),None)
def cvss31(av,ac,pr,ui,s,c,i,a):
    AV={"N":0.85,"A":0.62,"L":0.55,"P":0.2}[av]; AC={"L":0.77,"H":0.44}[ac]
    PR=({"N":0.85,"L":0.62,"H":0.27} if s=="U" else {"N":0.85,"L":0.68,"H":0.50})[pr]; UI={"N":0.85,"R":0.62}[ui]
    C={"N":0,"L":0.22,"H":0.56}[c]; I={"N":0,"L":0.22,"H":0.56}[i]; A={"N":0,"L":0.22,"H":0.56}[a]
    iss=1-((1-C)*(1-I)*(1-A)); impact=6.42*iss if s=="U" else 7.52*(iss-0.029)-3.25*((iss-0.02)**15)
    if impact<=0: return 0.0
    raw=min(impact+8.22*AV*AC*PR*UI,10) if s=="U" else min(1.08*(impact+8.22*AV*AC*PR*UI),10)
    n=int(round(raw*100000)); return n/100000 if n%10000==0 else (math.floor(n/10000)+1)/10
def banner():
    print("="*64); print("  BUGBOUNTYTHON Hunter Client v"+VERSION); print("  Hackathons, but every bug pays. In-scope sandbox only."); print("="*64)
def main():
    if len(sys.argv)==1:
        banner(); print("Commands: challenges | join BB-101 | hunt BB-101 | submit | verify | receipts | leaderboard | sponsor | cvss"); return
    p=argparse.ArgumentParser(prog="bugython"); sub=p.add_subparsers(dest="cmd")
    a=sub.add_parser("challenges"); a.add_argument("--track",default=None)
    a=sub.add_parser("join"); a.add_argument("id")
    a=sub.add_parser("hunt"); a.add_argument("id")
    a=sub.add_parser("submit"); a.add_argument("--challenge",required=True); a.add_argument("--title",default=None)
    a.add_argument("--type",default="IDOR"); a.add_argument("--endpoint",default="/"); a.add_argument("--score",default=None)
    a.add_argument("--vector",default="N,L,N,N,U,H,H,H",help="AV,AC,PR,UI,S,C,I,A")
    a=sub.add_parser("verify"); a.add_argument("file")
    sub.add_parser("receipts"); sub.add_parser("leaderboard")
    a=sub.add_parser("sponsor"); a.add_argument("--pool",default="500000")
    a=sub.add_parser("cvss"); a.add_argument("--vector",default="N,L,N,N,U,H,H,H")
    args=p.parse_args(); data=load()
    if args.cmd=="challenges":
        banner()
        for c in CHALLENGES:
            if args.track and c[3].lower()!=args.track.lower(): continue
            print(f"{c[0]} [{c[3]}] {c[1]} by {c[2]}\n  target {c[4]} pool INR {c[5]:,} {c[6]} {c[7]}h left")
    elif args.cmd=="join":
        c=find(args.id)
        if not c: print("Not found"); return
        if c[0] not in data["joined"]: data["joined"].append(c[0]); save(data)
        print(f"Joined {c[0]}. Scope locked to {c[4]}. No DoS / social engineering / out-of-scope.")
    elif args.cmd=="hunt":
        c=find(args.id)
        if not c or c[0] not in data["joined"]: print("Join first: bugython join "+args.id); return
        banner(); print("[hackbot] SIMULATION only - no real scanning. Scope:",c[4])
        for s in ["recon model mapping surface","fuzzer model probing sandbox","planner ranking paths","report model drafting"]:
            print("[hackbot]",s,"..."); time.sleep(0.3)
        random.seed(c[0])
        for t in random.sample(["Possible IDOR on order details","Reflected XSS candidate in search","SSRF candidate in URL preview","Prompt injection via upload"],3):
            print(" candidate:",t)
        print("Verify manually in scope before submitting.")
    elif args.cmd=="cvss":
        v=args.vector.split(","); print("CVSS:3.1/AV:%s/AC:%s/PR:%s/UI:%s/S:%s/C:%s/I:%s/A:%s"%tuple(v),"=",cvss31(*v))
    elif args.cmd=="submit":
        c=find(args.challenge)
        if not c: print("Not found"); return
        if c[0] not in data["joined"]: print("Join first (scope enforcement)."); return
        title=args.title or input("Bug title: ")
        v=args.vector.split(","); score=float(args.score) if args.score else cvss31(*v)
        payload={"challenge":c[0],"target":c[4],"title":title,"type":args.type,"endpoint":args.endpoint,
                 "cvss":score,"vector":"CVSS:3.1/AV:%s/AC:%s/PR:%s/UI:%s/S:%s/C:%s/I:%s/A:%s"%tuple(v),
                 "timestamp_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"client":"Hunter v"+VERSION}
        digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        receipt={"payload":payload,"sha256":digest,"status":"Pending Triage - server countersignature required for production"}
        data["receipts"].append(receipt); save(data); os.makedirs(DATA_DIR,exist_ok=True)
        path=os.path.join(DATA_DIR,"receipt-"+digest[:12]+".json"); json.dump(receipt,open(path,"w"),indent=2)
        banner(); print("SEALED RECEIPT",title,"\nCVSS",score,payload["vector"],"\nSHA-256",digest,"\nSaved",path)
    elif args.cmd=="verify":
        r=json.load(open(args.file,encoding="utf-8"))
        d=hashlib.sha256(json.dumps(r["payload"],sort_keys=True,separators=(",",":")).encode()).hexdigest()
        print("VERIFIED untampered." if d==r["sha256"] else "FAILED tampered."); print(d)
    elif args.cmd=="receipts":
        for r in data["receipts"]: print(r["payload"]["challenge"],r["payload"]["title"],r["sha256"][:16]+"...")
        if not data["receipts"]: print("No receipts yet.")
    elif args.cmd=="leaderboard":
        banner()
        for i,(n,pts) in enumerate([("NullByteCrew",9840),("sqli_sara",9210),("KochiKali",8875)],1): print(i,n,pts,"pts (seeded demo in client; server leaderboard is ledger-derived)")
    elif args.cmd=="sponsor":
        pool=int(args.pool); fee=round(pool*0.08)
        print(f"Pool INR {pool:,} + 8% fee INR {fee:,} = lock INR {pool+fee:,}")
        for label,pct in [("Critical",40),("High",35),("Medium",20),("Low",5)]: print(label,str(pct)+"%",f"INR {round(pool*pct/100):,}")
if __name__=="__main__": main()
