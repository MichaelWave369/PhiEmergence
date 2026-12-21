import argparse
from pathlib import Path
from . import __version__,baseline
def main():
    p=argparse.ArgumentParser(prog="python -m phiemergence")
    p.add_argument("--version",action="version",version=__version__)
    sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("validate").add_argument("path",type=Path)
    a=p.parse_args()
    try: out=baseline.read(a.path)
    except (OSError,ValueError) as e:
        print(baseline.canonical({"error":str(e),"authority":"none"}).decode());return 2
    print(baseline.canonical(out).decode());return 0
if __name__=="__main__": raise SystemExit(main())
