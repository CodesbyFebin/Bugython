"""RFC 8785 canonical JSON and an Ed25519 keyring."""
import json, math, os, tempfile, threading
from contextlib import contextmanager
try: import fcntl
except ImportError: fcntl=None; import msvcrt
_mutex=threading.RLock(); _depth=0
@contextmanager
def locked(base):
    """Cross-process OS lock, released automatically if the process dies."""
    global _depth
    with _mutex:
        f=None
        if not _depth:
            f=open(base+".lock.db","a+")
            if fcntl: fcntl.flock(f,fcntl.LOCK_EX)
            else: f.seek(0); msvcrt.locking(f.fileno(),msvcrt.LK_LOCK,1)
        _depth+=1
        try: yield
        finally:
            _depth-=1
            if f:
                if not fcntl: f.seek(0); msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
                f.close()
def guarded(fn):
    def run(base,*a):
        with locked(base): return fn(base,*a)
    return run
from decimal import Decimal
from functools import lru_cache
from cryptography.hazmat.primitives import serialization as S
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

def _num(f):
    if not math.isfinite(f): raise ValueError("non-finite number")
    if f==0: return "0"
    if f<0: return "-"+_num(-f)
    t=Decimal(repr(f)).as_tuple(); raw="".join(map(str,t.digits)); d=raw.rstrip("0")
    n=len(raw)+t.exponent; k=len(d)
    if k<=n<=21: return d+"0"*(n-k)
    if 0<n<=21: return d[:n]+"."+d[n:]
    if -6<n<=0: return "0."+"0"*-n+d
    return d[0]+("."+d[1:] if k>1 else "")+f"e{n-1:+d}"
def jcs(o):
    if isinstance(o,float): return _num(o)
    if isinstance(o,dict): return "{"+",".join(jcs(k)+":"+jcs(o[k]) for k in sorted(o,key=lambda k:k.encode("utf-16-be")))+"}"
    if isinstance(o,(list,tuple)): return "["+",".join(map(jcs,o))+"]"
    if type(o) is int and abs(o)>2**53: raise ValueError("integer too large")
    return json.dumps(o,ensure_ascii=False)

def _pass(): return (os.environ.get("BUGYTHON_KEY_PASS") or os.environ.get("BUGBOUNTYTHON_KEY_PASS","")).encode()
def _entry(key):
    if not _pass(): raise ValueError("set BUGYTHON_KEY_PASS")
    enc=S.BestAvailableEncryption(_pass()) if _pass() else S.NoEncryption()
    pub=key.public_key().public_bytes_raw().hex()
    return pub[:16],{"pub":pub,"priv":key.private_bytes(S.Encoding.PEM,S.PrivateFormat.PKCS8,enc).decode(),"revoked":False}
def _write(path,ring,new=False):
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(path) or ".",suffix=".db.tmp")
    with os.fdopen(fd,"w") as f: json.dump(ring,f); f.flush(); os.fsync(f.fileno())
    if not new: return os.replace(tmp,path)
    try: os.link(tmp,path)            # atomic: first writer wins
    except FileExistsError: pass
    finally: os.unlink(tmp)
def load(base):
    path=base+".ring"
    if not os.path.exists(path):
        legacy=os.path.exists(base)
        if legacy:
            with open(base,"rb") as f: key=Ed25519PrivateKey.from_private_bytes(f.read())
        else: key=Ed25519PrivateKey.generate()
        kid,e=_entry(key); _write(path,{"active":kid,"keys":{kid:e}},new=True)
        if legacy and _pass() and os.path.exists(base): os.remove(base)   # drop plaintext copy
    with open(path) as f: return json.load(f)
@lru_cache(maxsize=8)
def _private(pem,pw): return S.load_pem_private_key(pem.encode(),pw or None)
def active(base):
    if not _pass(): raise ValueError("set BUGYTHON_KEY_PASS")
    r=load(base)
    if any("BEGIN PRIVATE KEY" in k["priv"] for k in r["keys"].values()): _encrypt(base)
    r=load(base); return r["active"],_private(r["keys"][r["active"]]["priv"],_pass())
@guarded
def _encrypt(base):
    r=load(base)
    for k in r["keys"].values():
        if "BEGIN PRIVATE KEY" in k["priv"]: k["priv"]=_entry(_private(k["priv"],b""))[1]["priv"]
    _write(base+".ring",r)
@guarded
def rotate(base):
    r=load(base); active(base)        # wrong passphrase fails here
    kid,e=_entry(Ed25519PrivateKey.generate()); r["keys"][kid]=e; r["active"]=kid; _write(base+".ring",r); return kid
@guarded
def revoke(base,kid):
    r=load(base)
    if kid==r["active"]: raise ValueError("rotate before revoking the active key")
    r["keys"][kid]["revoked"]=True; _write(base+".ring",r)
