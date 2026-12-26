# RFC 8785 JSON Canonicalization Scheme (JCS) implementation
import math
from decimal import Decimal
def _escape(s):
    out=['"']
    for ch in s:
        o=ord(ch)
        if ch=='"': out.append('\\"')
        elif ch=='\\': out.append('\\\\')
        elif ch=='\b': out.append('\\b')
        elif ch=='\f': out.append('\\f')
        elif ch=='\n': out.append('\\n')
        elif ch=='\r': out.append('\\r')
        elif ch=='\t': out.append('\\t')
        elif o<0x20: out.append('\\u%04x'%o)
        else: out.append(ch)
    out.append('"'); return ''.join(out)
def _number(x):
    if isinstance(x,int): return str(x)
    if not math.isfinite(x): raise ValueError('non-finite number not allowed in JCS')
    if x==0: return '0'
    sign='-' if x<0 else ''
    d=Decimal(repr(abs(x))).normalize()
    digits=''.join(str(c) for c in d.as_tuple().digits)
    exp=d.as_tuple().exponent
    k=len(digits); n=k+exp
    if k<=n<=21:
        body=digits+'0'*(n-k)
    elif 0<n<=21:
        body=digits[:n]+'.'+digits[n:]
    elif -6<n<=0:
        body='0.'+'0'*(-n)+digits
    else:
        mant=digits if k==1 else digits[0]+'.'+digits[1:]
        e=n-1
        body=mant+'e'+('+' if e>=0 else '-')+str(abs(e))
    return sign+body
def _serialize(obj):
    if obj is None: return 'null'
    if obj is True: return 'true'
    if obj is False: return 'false'
    if isinstance(obj,str): return _escape(obj)
    if isinstance(obj,(int,float)): return _number(obj)
    if isinstance(obj,(list,tuple)): return '['+','.join(_serialize(v) for v in obj)+']'
    if isinstance(obj,dict):
        keys=sorted(obj.keys(),key=lambda k:k.encode('utf-16-be'))
        return '{'+','.join(_escape(k)+':'+_serialize(obj[k]) for k in keys)+'}'
    raise TypeError('unsupported type for JCS: '+type(obj).__name__)
def canonicalize(obj):
    return _serialize(obj).encode('utf-8')
