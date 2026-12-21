"""Bootstrap wire validation, not verification."""
import hashlib,json,re
MAX_BYTES=32768
FIELDS={"schema","id","version","inputs","outputs","evidence","authority"}
TOKEN=re.compile(r"[a-z][a-z0-9_.-]{0,79}\Z")
def canonical(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def digest(x):
    return hashlib.sha256(canonical(x)).hexdigest()
def pairs(items):
    d={}
    for k,v in items:
        if k in d: raise ValueError("DUPLICATE_KEY")
        d[k]=v
    return d
def inspect(d):
    if type(d) is not dict or set(d)!=FIELDS or d["schema"]!="phiemergence.capability-bootstrap.v1":
        raise ValueError("SCHEMA")
    if d["authority"]!="none" or d["evidence"] not in ("DECLARED","HYPOTHESIS","UNAVAILABLE"):
        raise ValueError("AUTHORITY_OR_PROOF_REQUIRED")
    if type(d["id"]) is not str or not TOKEN.fullmatch(d["id"]) or type(d["version"]) is not int or d["version"]!=1:
        raise ValueError("ID_OR_VERSION")
    for k in ("inputs","outputs"):
        if type(d[k]) is not list or len(d[k])>16 or any(type(x) is not str or not TOKEN.fullmatch(x) for x in d[k]) or len(set(d[k]))!=len(d[k]):
            raise ValueError("PORTS")
    return {"status":"STRUCTURE_ONLY","sha256":digest(d),"authority":"none"}
def read(path):
    with path.open("rb") as f: b=f.read(MAX_BYTES+1)
    if len(b)>MAX_BYTES: raise ValueError("SIZE_CAP")
    try: return inspect(json.loads(b.decode(),object_pairs_hook=pairs))
    except (RecursionError,UnicodeError) as e: raise ValueError("FORMAT") from e
