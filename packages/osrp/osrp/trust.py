# Issuer trust, key rotation/revocation, checkpoints and rollback detection
import hashlib
try:
    from .receipt import make_receipt, verify_receipt, canonical, digest_of, ed25519_public_key
except ImportError:
    from receipt import make_receipt, verify_receipt, canonical, digest_of, ed25519_public_key

def merkle_root(hashes):
    if not hashes: return hashlib.sha256(b"").hexdigest()
    level=[bytes.fromhex(h) for h in hashes]
    while len(level)>1:
        if len(level)%2: level.append(level[-1])
        level=[hashlib.sha256(level[i]+level[i+1]).digest() for i in range(0,len(level),2)]
    return level[0].hex()

class TrustStore:
    def __init__(self):
        self.keys={}
    def trust(self,public_key_hex,label="issuer",valid_from=0):
        import hashlib as h
        key_id=h.sha256(bytes.fromhex(public_key_hex)).hexdigest()[:16]
        self.keys[key_id]={"public_key_hex":public_key_hex,"label":label,
            "valid_from":valid_from,"revoked_at":None,"superseded_at":None}
        return key_id
    def revoke(self,key_id,effective_at,reason="revoked"):
        if key_id not in self.keys: raise ValueError("unknown key")
        self.keys[key_id]["revoked_at"]=int(effective_at)
        self.keys[key_id]["revocation_reason"]=reason
    def apply_rotation(self,rotation_envelope):
        ok,reasons=verify_receipt(rotation_envelope)
        if not ok: return False,reasons
        p=rotation_envelope["payload"]
        if p.get("receipt_type")!="key_rotation": return False,["not a key rotation"]
        old_id=p["issuer"]["key_id"]
        if old_id not in self.keys: return False,["old key not trusted"]
        new_id=self.trust(p["new_public_key_hex"],p.get("label","rotated issuer"),p["issued_at"])
        self.keys[old_id]["superseded_at"]=p["issued_at"]
        return True,[new_id]
    def verify_trusted(self,envelope):
        ok,reasons=verify_receipt(envelope)
        if not ok: return {"cryptographic":False,"trusted":False,"reasons":reasons}
        p=envelope["payload"]; key_id=p["issuer"]["key_id"]; issued=int(p.get("issued_at",0))
        rec=self.keys.get(key_id)
        if not rec: return {"cryptographic":True,"trusted":False,"reasons":["unknown issuer, not in trust store"]}
        if rec["public_key_hex"]!=p["issuer"]["public_key_hex"]:
            return {"cryptographic":True,"trusted":False,"reasons":["public key mismatch for key_id"]}
        if issued<rec["valid_from"]:
            return {"cryptographic":True,"trusted":False,"reasons":["issued before key validity"]}
        if rec["revoked_at"] is not None and issued>=rec["revoked_at"]:
            return {"cryptographic":True,"trusted":False,"reasons":["key revoked at issuance time"]}
        notes=[]
        if rec["revoked_at"] is not None: notes.append("key revoked after issuance, historical receipt")
        if rec["superseded_at"] is not None and issued>=rec["superseded_at"]:
            notes.append("key superseded by rotation")
        return {"cryptographic":True,"trusted":True,"reasons":notes}

def rotation_receipt(old_seed_hex,new_public_key_hex,label="rotated issuer",issued_at=None):
    return make_receipt("key_rotation",old_seed_hex,
        {"new_public_key_hex":new_public_key_hex,"label":label},issued_at=issued_at)

def make_checkpoint(seed_hex,receipt_hashes,height,prev_checkpoint_hash="GENESIS",issued_at=None):
    return make_receipt("checkpoint",seed_hex,{
        "height":int(height),"receipt_count":len(receipt_hashes),
        "merkle_root":merkle_root(receipt_hashes),
        "prev_checkpoint_hash":prev_checkpoint_hash},issued_at=issued_at)

def verify_checkpoint_chain(checkpoints):
    reasons=[]; prev_hash="GENESIS"; prev_height=None
    for cp in checkpoints:
        ok,why=verify_receipt(cp)
        if not ok: reasons.extend(why); continue
        p=cp["payload"]
        if p.get("prev_checkpoint_hash")!=prev_hash: reasons.append("checkpoint link broken or rollback")
        if prev_height is not None and int(p.get("height",0))!=prev_height+1:
            reasons.append("checkpoint height discontinuity or rollback")
        prev_hash=cp["receipt_hash"]; prev_height=int(p.get("height",0))
    return (len(reasons)==0,reasons)
