import argparse
from pathlib import Path
from . import __version__,baseline,cycle
def main():
    p=argparse.ArgumentParser(prog="python -m phiemergence")
    p.add_argument("--version",action="version",version=__version__)
    sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("validate").add_argument("path",type=Path)
    live=sub.add_parser("cycle")
    live.add_argument("--seed",type=int,default=369)
    a=p.parse_args()
    try: out=cycle.run(a.seed) if a.action=="cycle" else baseline.read(a.path)
    except (OSError,ValueError) as e:
        print(baseline.canonical({"error":str(e),"authority":"none"}).decode());return 2
    print(baseline.canonical(out).decode());return 0
if __name__=="__main__": raise SystemExit(main())
