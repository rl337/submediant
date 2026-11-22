"""Canonical Wiggle wire identities and exact timeline arithmetic."""
import hashlib
import json
import math
import re
import numpy as np

RATE = 24000
LEGACY_ENGINES = frozenset({'wiggle-vm-v1', 'wiggle-vm-v2', 'wiggle-vm-v3'})
MODAL_ENGINE = 'submediant-wiggle-modal-v1'
ENGINES = LEGACY_ENGINES | {MODAL_ENGINE}


def accepts_engine(parent, child):
    """Explicit reusable-filter compatibility; extensions are not version ranks."""
    supported = {
        'wiggle-vm-v1': {'wiggle-vm-v1'},
        'wiggle-vm-v2': {'wiggle-vm-v1', 'wiggle-vm-v2'},
        'wiggle-vm-v3': LEGACY_ENGINES,
        MODAL_ENGINE: LEGACY_ENGINES | {MODAL_ENGINE},
    }
    return child in supported.get(parent, ())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, lo, hi, label):
    require(type(value) is int and lo <= value <= hi, 'Invalid '+label)
    return value


def number(value, hi, label):
    require(type(value) in (int,float) and 0 <= value <= hi and math.isfinite(value), 'Invalid '+label)
    return value


def _quote(text):
    encoded=json.dumps(text,ensure_ascii=False,separators=(',',':'))
    return re.sub(r'[\ud800-\udfff]',lambda m: chr(92)+f'u{ord(m[0]):04x}',encoded)


def canonical(obj):
    if obj is None:
        return 'null'
    if type(obj) is bool:
        return 'true' if obj else 'false'
    if type(obj) is int:
        return str(integer(obj,-(2**53-1),2**53-1,'canonical safe integer'))
    if isinstance(obj,str):
        return _quote(obj)
    if isinstance(obj,list):
        return '['+','.join(map(canonical,obj))+']'
    require(isinstance(obj,dict) and all(isinstance(k,str) for k in obj),'Invalid canonical value')
    keys=sorted(obj,key=lambda k:k.encode('utf-16-be',errors='surrogatepass'))
    return '{'+','.join(_quote(k)+':'+canonical(obj[k]) for k in keys)+'}'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical_hash(obj):
    return digest(canonical(obj).encode('utf-8'))


def js_round(values):
    lower=np.floor(values)
    return (lower+(values-lower>=.5)).astype(np.int32)
