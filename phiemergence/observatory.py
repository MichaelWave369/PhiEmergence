"""Bounded same-origin observatory; no external network or dynamic actions."""
import argparse
from contextlib import closing
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from pathlib import Path
import re
import sqlite3

from . import baseline, capability, concordia, continuum, cycle, legacy, possibility, sanctuary, symbiosis, unison, wonder
ROOT=Path(__file__).resolve().parent.parent
LIMIT=240000
PILLARS={"concordia":concordia.demo,"emergence":capability.demo,"continuum":continuum.demo,
         "symbiosis":symbiosis.demo,"legacy":legacy.demo,"possibility":possibility.demo,
         "sanctuary":sanctuary.demo,"unison":unison.demo,"wonder":wonder.demo,"cycle":cycle.run}
ALLOWED_STAGE={"concordia":{"choice"},"possibility":{"max_depth","max_candidates"},
               "sanctuary":{"action"},"cycle":{"seed"}}

def _cancel_preview():
    workspace=sanctuary.Workspace("owner","preview",(1,2,3),units=8)
    try:
        workspace.cancel("owner")
    except PermissionError:
        return {"state":"REFUSED","outcome":"NO_ACTIVE_EXPERIMENT","note":"This preview starts no job; independent tests cover in-flight cancellation.","authority":"none"}
    raise RuntimeError("A new workspace unexpectedly had an active job.")

def preview(pillar,params):
    if type(params) is not dict or pillar not in ALLOWED_STAGE or set(params)!=ALLOWED_STAGE[pillar]:
        raise ValueError("INVALID_PREVIEW")
    if pillar=="concordia":
        choice=params["choice"]
        if choice not in ("accept","reject","expire"):
            raise ValueError("UNKNOWN_CONSENT_CHOICE")
        maker=concordia.Concordia({"owner":[],"builder":["analysis"],"observer":[],"ledger":[]},
                                   {"owner":10,"builder":0,"observer":0,"ledger":0})
        t=concordia.Terms("preview","owner","builder","observer","ledger","analysis","preview",8,2,9)
        a=maker.propose("owner",t); b=maker.decide("owner",t.sha256,"accept")
        if choice=="expire":
            maker.tick(9); end=maker.receipt(t.sha256)
        else:
            end=maker.decide("builder",t.sha256,choice)
        return {"classification":"synthetic_local_only","choice":choice,"receipts":[a,b,end],
                "balances":maker.balances,"baseline_access":list(maker.baseline),"authority":"none"}
    if pillar=="possibility":
        if any(type(params[k]) is not int for k in params) or not 1<=params["max_depth"]<=6 or not 1<=params["max_candidates"]<=24:
            raise ValueError("BUDGET")
        return possibility.explore(capability.demo_inventory(),start=capability.port("sample.integer-series"),
                                   target=capability.port("sample.report"),**params)
    if pillar=="sanctuary":
        action=params["action"]
        if action=="cancel": return _cancel_preview()
        if action not in ("run","exhaust"): raise ValueError("UNKNOWN_SCENARIO")
        space=sanctuary.Workspace("owner","preview",(1,2,3),units=1 if action=="exhaust" else 5)
        return {"attempt":space.run("owner","sum_squares",timeout_ms=1000),
                "reference":space.reference("owner"),"policy":"application_only","authority":"none"}
    return cycle.run(params["seed"])

def experience(pillar,params=None):
    if type(pillar) is not str or pillar not in PILLARS:
        raise ValueError("UNKNOWN_PILLAR")
    result=PILLARS[pillar]() if params is None else preview(pillar,params)
    body={"schema":"phiemergence.observatory.v1","pillar":pillar,"params":params,"result":result,"authority":"none"}
    # Normalize tuple values returned by pure Python functions to transport arrays.
    body=json.loads(baseline.canonical(body))
    return {"body":body,"sha256":baseline.digest(body)}

def replay(packet):
    if type(packet) is not dict or set(packet)!={"body","sha256"} or baseline.digest(packet["body"])!=packet["sha256"]:
        raise ValueError("SNAPSHOT_DIGEST")
    b=packet["body"]
    if type(b) is not dict or set(b)!={"schema","pillar","params","result","authority"} or b["schema"]!="phiemergence.observatory.v1" or b["authority"]!="none":
        raise ValueError("SNAPSHOT_SCOPE")
    out=experience(b["pillar"],b["params"])
    if baseline.canonical(out)!=baseline.canonical(packet):
        raise ValueError("SNAPSHOT_NOT_REPRODUCIBLE")
    return out

def store_cycle(path, packet):
    packet=replay(packet)
    b=packet["body"]
    if b["pillar"]!="cycle": return
    # Only a digest and a small verified summary are journaled. Recipe remains replayable.
    with continuum.Journal(path) as j:
        if any(x["object_id"]=="run."+packet["sha256"] for x in j.records()):
            return
        j.append("run."+packet["sha256"],"local-cycle",{"inputs":b["params"],"metrics":b["result"]["metrics"],
                "archive_sha256":b["result"]["journal_export_sha256"],"authority":"none"})

def make_handler(dist,port,save=None):
    host=f"127.0.0.1:{port}"
    origin="http://"+host
    class Handler(BaseHTTPRequestHandler):
        protocol_version="HTTP/1.0"
        def setup(self):
            self.request.settimeout(4)
            super().setup()
        def raw(self,status,data,mime="application/json; charset=utf-8"):
            self.send_response(status)
            for n,v in (("Content-Type",mime),("Content-Length",str(len(data))),("Cache-Control","no-store"),
                        ("X-Content-Type-Options","nosniff"),("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'")):
                self.send_header(n,v)
            self.end_headers()
            self.wfile.write(data)
        def json(self,status,value): self.raw(status,baseline.canonical(value))
        def fail(self,status,message): self.json(status,{"error":message,"authority":"none"})
        def do_GET(self):
            if self.headers.get_all("Host")!=[host]:return self.fail(403,"HOST_REFUSED")
            if self.path=="/api/inventory":
                try: return self.json(200,json.loads((ROOT/"evidence/repo-survey.json").read_bytes()))
                except (OSError,ValueError): return self.fail(503,"INVENTORY_UNAVAILABLE")
            if self.path=="/":
                return self.raw(200,(dist/"index.html").read_bytes(),"text/html; charset=utf-8")
            if re.fullmatch(r"/assets/[A-Za-z0-9_.-]+\.(?:js|css)",self.path):
                file=dist/self.path[1:]
                if file.is_file():
                    return self.raw(200,file.read_bytes(),"text/css" if file.suffix==".css" else "text/javascript")
            return self.fail(404,"UNKNOWN_ROUTE")
        def do_POST(self):
            if (self.path!="/api/experience" or self.headers.get_all("Host")!=[host] or
                    self.headers.get_all("Origin")!=[origin] or self.headers.get_all("Content-Type")!=["application/json"]
                    or self.headers.get_all("Transfer-Encoding")):
                return self.fail(403,"SAME_ORIGIN_REQUIRED")
            try:
                lengths=self.headers.get_all("Content-Length")
                if not lengths or len(lengths)!=1 or not lengths[0].isdigit() or not 0<int(lengths[0])<=LIMIT:
                    return self.fail(400,"REQUEST_LIMIT")
                d=json.loads(self.rfile.read(int(lengths[0])).decode(),object_pairs_hook=baseline.pairs)
                if type(d) is not dict: raise ValueError("REQUEST_SHAPE")
                op=d.get("op")
                if op=="demo" and set(d)=={"op","pillar"}: out=experience(d["pillar"])
                elif op=="preview" and set(d)=={"op","pillar","params"} and type(d["params"]) is dict:
                    out=experience(d["pillar"],d["params"])
                elif op=="replay" and set(d)=={"op","record"}:
                    out=replay(d["record"])
                else: raise ValueError("REQUEST_SHAPE")
                if save is not None and op in ("demo","preview"):
                    store_cycle(save,out)
            except (TypeError,ValueError,KeyError,UnicodeError,RecursionError) as e:
                return self.fail(400,str(e)[:175])
            except (OSError,RuntimeError,sqlite3.Error):
                return self.fail(503,"ENGINE_OR_JOURNAL_UNAVAILABLE")
            return self.json(200,out)
    return Handler

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8776)
    p.add_argument("--dist",type=Path,default=Path("site/dist"))
    p.add_argument("--work",type=Path,default=Path("work"))
    args=p.parse_args()
    if not 1024<=args.port<=65535 or not (args.dist/"index.html").is_file():
        p.error("Build the Studio and choose a nonprivileged port.")
    args.work.mkdir(mode=0o700,parents=True,exist_ok=True)
    journal=args.work/"observatory.sqlite"
    if args.work.is_symlink() or journal.is_symlink():
        p.error("Choose a normal local work directory and journal.")
    with closing(HTTPServer(("127.0.0.1",args.port),make_handler(args.dist,args.port,journal))) as server:
        print(f"http://127.0.0.1:{args.port}/",flush=True)
        server.serve_forever()

if __name__=="__main__":main()
