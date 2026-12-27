#!/usr/bin/env python3
# OSRP v1: Open Security Receipt Protocol reference core (stdlib only)
# Signatures prove integrity and signer identity, not that a claim is true.
import hashlib, json, re, secrets, time
from urllib.parse import urlparse
try:
    from .jcs import canonicalize as _jcs
except ImportError:
    from jcs import canonicalize as _jcs

# --- Ed25519 (RFC 8032), extended coordinates, pure python ---
_q=2**255-19
_l=2**252+27742317777372353535851937790883648493
def _inv(x): return pow(x,_q-2,_q)
_d=(-121665*_inv(121666))%_q
_I=pow(2,(_q-1)//4,_q)
def _xrecover(y):
    xx=(y*y-1)*_inv(_d*y*y+1)%_q
    x=pow(xx,(_q+3)//8,_q)
    if (x*x-xx)%_q!=0: x=(x*_I)%_q
    if x%2!=0: x=_q-x
    return x
_By=(4*_inv(5))%_q; _Bx=_xrecover(_By)
_B=(_Bx,_By,1,_Bx*_By%_q); _ID=(0,1,1,0)
def _add(P,Q):
    X1,Y1,Z1,T1=P; X2,Y2,Z2,T2=Q
    A=(Y1-X1)*(Y2-X2)%_q; B=(Y1+X1)*(Y2+X2)%_q
    C=2*_d*T1*T2%_q; D=2*Z1*Z2%_q
    E=(B-A)%_q; F=(D-C)%_q; G=(D+C)%_q; H=(B+A)%_q
    return (E*F%_q,G*H%_q,F*G%_q,E*H%_q)
def _double(P):
    X1,Y1,Z1,T1=P
    A=X1*X1%_q; B=Y1*Y1%_q; C=2*Z1*Z1%_q; D=(-A)%_q
    E=((X1+Y1)*(X1+Y1)-A-B)%_q; G=(D+B)%_q; F=(G-C)%_q; H=(D-B)%_q
    return (E*F%_q,G*H%_q,F*G%_q,E*H%_q)
def _mul(P,e):
    Q=_ID
    while e>0:
        if e&1: Q=_add(Q,P)
        P=_double(P); e>>=1
    return Q
def _encode_point(P):
    X,Y,Z,T=P; zi=_inv(Z); x=X*zi%_q; y=Y*zi%_q
    bits=[(y>>i)&1 for i in range(255)]+[x&1]
    return bytes(sum(bits[i*8+j]<<j for j in range(8)) for i in range(32))
def _decode_point(data):
    if len(data)!=32: raise ValueError("bad point length")
    y=int.from_bytes(data,"little") & ((1<<255)-1)
    sign=(data[31]>>7)&1
    if y>=_q: raise ValueError("bad point y")
    x=_xrecover(y)
    if (x&1)!=sign: x=(-x)%_q
    point=(x,y,1,x*y%_q)
    if (_d*x*x*y*y+x*x-y*y+1)%_q != 0 or _encode_point(point)!=data:
        raise ValueError("invalid or noncanonical point")
    return point
def _identity(P):
    return P[0]%_q==0 and (P[1]-P[2])%_q==0
def _valid_signing_point(P):
    # Reject identity / torsion and require the prime-order subgroup.
    return not _identity(P) and _identity(_mul(P,_l))
def _hint(data): return int.from_bytes(hashlib.sha512(data).digest(),"little")
def _expand(seed):
    h=hashlib.sha512(seed).digest()
    a=int.from_bytes(h[:32],"little")
    a&=(1<<254)-8; a|=(1<<254)
    return a,h[32:]
def ed25519_public_key(seed):
    a,_=_expand(seed); return _encode_point(_mul(_B,a))
def ed25519_sign(seed,message):
    a,prefix=_expand(seed); pub=ed25519_public_key(seed)
    r=_hint(prefix+message)%_l; R=_encode_point(_mul(_B,r))
    S=(r+_hint(R+pub+message)*a)%_l
    return R+S.to_bytes(32,"little")
def ed25519_verify(pub,message,sig):
    try:
        if len(pub)!=32 or len(sig)!=64: return False
        Rdata,Sdata=sig[:32],sig[32:]
        S=int.from_bytes(Sdata,"little")
        if S>=_l: return False
        A=_decode_point(pub); R=_decode_point(Rdata)
        if not _valid_signing_point(A) or not _valid_signing_point(R): return False
        left=_mul(_B,S); right=_add(R,_mul(A,_hint(Rdata+pub+message)%_l))
        return (left[0]*right[2]-right[0]*left[2])%_q==0 and (left[1]*right[2]-right[1]*left[2])%_q==0
    except Exception:
        return False
def keygen():
    seed=secrets.token_bytes(32); pub=ed25519_public_key(seed)
    return {"seed_hex":seed.hex(),"public_key_hex":pub.hex(),"key_id":hashlib.sha256(pub).hexdigest()[:16]}

# --- Canonical receipts ---
RECEIPT_TYPES={"vulnerability","adjudication","appeal","remediation","credential","ai_decision","lifecycle","authorization","evidence","severity","dispute","regression","ai_evaluation","achievement","reward","release","checkpoint","key_rotation","key_revocation"}
def canonical(obj):
    return _jcs(obj)
def legacy_canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def digest_of(obj): return hashlib.sha256(canonical(obj)).hexdigest()
def pseudonym(researcher_id,salt):
    return "researcher:"+hashlib.sha256((salt+":"+researcher_id).encode()).hexdigest()[:24]
def make_receipt(receipt_type,seed_hex,fields,prev_hash="GENESIS",issued_at=None):
    if receipt_type not in RECEIPT_TYPES: raise ValueError("unknown receipt type")
    seed=bytes.fromhex(seed_hex); pub=ed25519_public_key(seed)
    payload=dict(fields)
    payload.update({"schema":"osrp/v1","canonicalization":"RFC8785","osrp_version":"1.0","receipt_type":receipt_type,
        "issued_at":int(issued_at if issued_at is not None else time.time()),
        "prev_hash":prev_hash,
        "issuer":{"key_id":hashlib.sha256(pub).hexdigest()[:16],"public_key_hex":pub.hex(),"algorithm":"Ed25519"}})
    payload["receipt_id"]="osrp:"+digest_of(payload)[:24]
    return {"payload":payload,"receipt_hash":digest_of(payload),
            "signature_hex":ed25519_sign(seed,canonical(payload)).hex()}
def verify_receipt(envelope):
    reasons=[]
    try:
        payload=envelope["payload"]
        if payload.get("osrp_version")!="1.0": reasons.append("unsupported osrp_version")
        if payload.get("receipt_type") not in RECEIPT_TYPES: reasons.append("unknown receipt_type")
        if payload["issuer"].get("algorithm") != "Ed25519": reasons.append("unsupported issuer algorithm")
        if payload.get("schema") not in (None, "osrp/v1"): reasons.append("unsupported receipt schema")
        if payload.get("canonicalization") not in (None, "RFC8785"): reasons.append("unsupported canonicalization")
        pub=bytes.fromhex(payload["issuer"]["public_key_hex"])
        if hashlib.sha256(pub).hexdigest()[:16]!=payload["issuer"].get("key_id"): reasons.append("key_id mismatch")
        sig=bytes.fromhex(envelope.get("signature_hex",""))
        jcs_ok=(digest_of(payload)==envelope.get("receipt_hash") and ed25519_verify(pub,canonical(payload),sig))
        legacy_hash=hashlib.sha256(legacy_canonical(payload)).hexdigest()
        legacy_ok=(legacy_hash==envelope.get("receipt_hash") and ed25519_verify(pub,legacy_canonical(payload),sig))
        if not (jcs_ok or legacy_ok):
            reasons.append("receipt_hash or signature mismatch")
    except Exception as e:
        reasons.append("malformed receipt: "+str(e))
    return (len(reasons)==0,reasons)

# --- G06 machine-readable ScopeGuard, fail closed ---
def scope_digest(policy): return digest_of(policy)
def evaluate_scope(policy,target,method="GET",action="test",now=None):
    """Read-only policy assessment; never an execution authorization."""
    deny=lambda reason: {"allowed":False,"reasons":[reason]}
    try:
        if not isinstance(policy,dict) or not policy: return deny("no policy, fail closed")
        if not isinstance(target,str) or not target or len(target)>2048 or target!=target.strip():
            return deny("invalid target metadata")
        if not isinstance(method,str) or not isinstance(action,str) or not method or not action:
            return deny("invalid request metadata")
        if any(ord(c)<32 or ord(c)==127 for c in target): return deny("invalid target metadata")
        now=int(now if now is not None else time.time())
        start,end=policy.get("not_before",0),policy.get("not_after",0)
        if type(start) is not int or type(end) is not int or start<0 or end<start:
            return deny("invalid policy validity window")
        names=("allowed_domains","allowed_path_prefixes","allowed_methods","prohibited_actions")
        for name in names:
            items=policy.get(name,[])
            if not isinstance(items,list) or not all(isinstance(x,str) and x for x in items):
                return deny("invalid policy collection")
        reasons=[]
        if now<start: reasons.append("policy not yet active")
        if now>end: reasons.append("policy expired")
        parsed=urlparse(target if "://" in target else "https://"+target)
        if parsed.scheme not in ("http","https") or parsed.username is not None or parsed.password is not None or parsed.fragment:
            return deny("unsupported target metadata")
        _=parsed.port  # malformed ports fail closed
        host=(parsed.hostname or "").lower(); path=parsed.path or "/"
        if not host or not re.fullmatch(r"[a-z0-9.-]+",host): return deny("invalid hostname")
        domains=[d.lower() for d in policy.get("allowed_domains",[])]
        if not all(re.fullmatch(r"[a-z0-9.-]+",d) and not d.startswith(".") and not d.endswith(".") for d in domains):
            return deny("invalid domain policy")
        if not any(host==d or host.endswith("."+d) for d in domains): reasons.append("domain out of scope")
        paths=policy.get("allowed_path_prefixes",[])
        if not all(p.startswith("/") for p in paths): return deny("invalid path policy")
        # A conservative read-only check does not interpret ambiguous path encoding.
        if "%" in path or "\\" in path or any(seg in (".","..") for seg in path.split("/")):
            return deny("ambiguous path metadata")
        if paths and not any(path==p or path.startswith(p if p.endswith("/") else p+"/") for p in paths):
            reasons.append("path out of scope")
        if method.upper() not in [m.upper() for m in policy.get("allowed_methods",[])]: reasons.append("method not allowed")
        if action.lower() in [a.lower() for a in policy.get("prohibited_actions",[])]: reasons.append("prohibited action")
        return {"allowed":len(reasons)==0,"reasons":reasons,"policy_digest":scope_digest(policy),
                "target":target,"method":method.upper(),"action":action,"evaluated_at":now}
    except (ValueError,TypeError,AttributeError,OverflowError):
        return deny("malformed policy or request")

# --- G03/G04 evidence-first quality gate ---
def evidence_gate(report):
    checks={
      "title":bool(report.get("title")),
      "in_scope_target":bool(report.get("target")),
      "steps_to_reproduce":len(report.get("steps",[]))>=2,
      "expected_result":bool(report.get("expected")),
      "actual_result":bool(report.get("actual")),
      "evidence_hash":bool(re.fullmatch(r"[0-9a-f]{64}",report.get("evidence_sha256",""))),
      "environment":bool(report.get("environment")),
      "impact":bool(report.get("impact")),
      "cvss_vector":str(report.get("cvss_vector","")).startswith("CVSS:3.1/"),
      "human_verified":report.get("human_verified") is True,
    }
    score=round(100*sum(checks.values())/len(checks))
    missing=[k for k,v in checks.items() if not v]
    return {"score":score,"missing":missing,"accepted_for_triage":score>=80 and "evidence_hash" not in missing and "human_verified" not in missing}

# --- G02 portable replay package (manifest only, never auto-executes) ---
def make_replay_package(receipt_hash,environment,steps,expected_result_sha256):
    pkg={"replay_version":"1.0","receipt_hash":receipt_hash,"environment":environment,
         "environment_digest":digest_of(environment),"steps":steps,
         "expected_result_sha256":expected_result_sha256,
         "safety":{"authorized_scope_required":True,"network":"sandbox_only","auto_execute":False}}
    pkg["package_hash"]=digest_of({k:v for k,v in pkg.items() if k!="package_hash"})
    return pkg
def verify_replay_package(pkg):
    body={k:v for k,v in pkg.items() if k!="package_hash"}
    return digest_of(body)==pkg.get("package_hash") and digest_of(pkg.get("environment",{}))==pkg.get("environment_digest")

# --- G05/G07 helpers ---
def adjudication_receipt(seed_hex,original_hash,decision,judge_ref,rationale,prev_hash="GENESIS"):
    if decision not in ("validated","duplicate","rejected","informative"): raise ValueError("bad decision")
    return make_receipt("adjudication",seed_hex,{"original_receipt_hash":original_hash,
        "decision":decision,"judge":judge_ref,"rationale":rationale},prev_hash)
def remediation_receipt(seed_hex,original_hash,commit_sha,regression_result,prev_hash="GENESIS"):
    if not re.fullmatch(r"[0-9a-f]{7,40}",commit_sha or ""): raise ValueError("commit SHA required")
    if regression_result not in ("passed","failed","not_run"): raise ValueError("bad regression result")
    return make_receipt("remediation",seed_hex,{"original_receipt_hash":original_hash,
        "fix_commit":commit_sha,"regression_result":regression_result},prev_hash)
