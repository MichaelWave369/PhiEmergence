"""Read test-only abstract SMT models through an already installed Z3 ABI."""
import argparse,ctypes as c
from ctypes.util import find_library
from pathlib import Path
from hashlib import sha256
import sys
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--require",action="store_true")
    p=a.parse_args()
    lib=find_library("z3")
    if not lib:
        print("Z3 unavailable; no solver result.")
        return 2 if p.require else 0
    z=c.CDLL(lib); ptr=c.c_void_p
    def bind(name,args,result):
        fn=getattr(z,name);fn.argtypes=args;fn.restype=result
        return fn
    v=[c.c_uint() for _ in range(4)]
    bind("Z3_get_version",[c.POINTER(c.c_uint)]*4,None)(*(c.byref(x) for x in v))
    cfg=bind("Z3_mk_config",[],ptr)()
    ctx=bind("Z3_mk_context",[ptr],ptr)(cfg)
    bind("Z3_del_config",[ptr],None)(cfg)
    raw=Path(__file__).with_name("contracts.smt2").read_bytes()
    try:
        out=bind("Z3_eval_smtlib2_string",[ptr,c.c_char_p],c.c_char_p)(ctx,raw).decode()
    finally:
        bind("Z3_del_context",[ptr],None)(ctx)
    print("Z3", ".".join(str(n.value) for n in v),"model SHA-256",sha256(raw).hexdigest())
    results=out.split()
    print(" ".join(results))
    if results!=["sat","unsat"]*9:
        print("EXPECTED NINE WITNESS/COUNTERMODEL PAIRS",file=sys.stderr);return 1
    return 0
if __name__=="__main__": raise SystemExit(main())
