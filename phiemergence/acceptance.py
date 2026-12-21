"""Deterministic A–L integration witnesses. No ambient authority."""
from copy import deepcopy
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from . import baseline, capability, cycle, legacy, possibility, sanctuary, symbiosis, unison, wonder
from . import continuum as continuity_alias
from .observatory import experience,preview,replay

def must(condition, label):
    if not condition:
        raise AssertionError(label)

def a():
    no=preview("concordia",{"choice":"reject"})
    expired=preview("concordia",{"choice":"expire"})
    yes=preview("concordia",{"choice":"accept"})
    states=[[x["state"] for x in r["receipts"]] for r in (no,expired,yes)]
    must(states==[["proposed","proposed","rejected"],["proposed","proposed","expired"],["proposed","proposed","active"]],"consent states")
    must(no["baseline_access"]==yes["baseline_access"],"protected access")
    return {"states":states,"scope":yes["receipts"][-1]["scope"]}

def b():
    run=cycle.run(369)
    steps=run["lifecycle"]
    calculation=steps[5]["result"]["composition"]
    matches=possibility.demo()
    must(matches["results"][0]["path"]==cycle.ROUTE and calculation["report"]["rows"]==len(calculation["table"]),"typed execution")
    return {"path":cycle.ROUTE,"sample":cycle.sample(369),"result":calculation,"evidence":"executed fixed local reference"}

def c():
    out=continuity_alias.demo()
    must(out["byte_exact_restore"] and out["duplicate_refused"] and out["conflict_preserved"],"restoration")
    return out

def d():
    out=symbiosis.demo()
    must(sum(out["mock_balances"].values())==12 and out["mock_balances"]["builder"]==3,"conservation and attained reward")
    return out

def e():
    out=legacy.demo()
    must(out["byte_exact_replay"] and len(out["after"])>len(out["before"]),"preserve originals")
    return out

def f():
    cap=preview("possibility",{"max_depth":2,"max_candidates":2})
    again=preview("possibility",{"max_depth":2,"max_candidates":2})
    must(cap==again and cap["search_status"]=="INCOMPLETE" and cap["authority"]=="none","bounded cap")
    return cap

def g():
    out=sanctuary.demo()
    must(out["round_trip"] and out["completed"]["state"]=="COMPLETE" and out["exhausted"]["state"]=="EXHAUSTED" and out["anc_required"] is False,"sandbox receipts")
    return out

def h():
    x=unison.demo()
    must(x["available_mock"]!=x["unavailable_mock"],"contract refusal")
    return x

def i():
    x=wonder.demo()
    must(bool(x),"hypothesis queue")
    return x

def j():
    out=cycle.run()
    must(out["metrics"]["stages"]==9 and out["lifecycle"][6]["verification_status"]=="INDEPENDENT_FIXTURE_RECOMPUTED","complete cycle")
    with TemporaryDirectory() as temp, continuity_alias.Journal(Path(temp)/"replayed.sqlite") as clear:
        raw=continuity_alias.canonical(out["archive"])
        clear.import_bytes(raw)
        must(clear.export_bytes()==raw,"full cycle archive restored")
    return {"stages":[x["stage"] for x in out["lifecycle"]],"archive_sha256":out["journal_export_sha256"],
            "metrics":out["metrics"],"restored_byte_exact":True}

def k():
    original=experience("concordia",{"choice":"reject"})
    bogus=deepcopy(original)
    bogus["body"]["result"]["authority"]="dispatch"
    bogus["sha256"]=baseline.digest(bogus["body"])
    controls=(("forged_rehashed_snapshot",lambda:replay(bogus)),
              ("arbitrary_command",lambda:preview("sanctuary",{"action":"command"})),
              ("unauthorized_route",lambda:cycle._linear_route(["runtime"],cycle.sample(0))),
              ("false_inventory_authority",lambda:capability.validate_inventory({**capability.demo_inventory(),"authority":"dispatch"})))
    rejects={}
    for name,fn in controls:
        try: fn()
        except ValueError: rejects[name]=True
        else: raise AssertionError(name)
    return rejects

def l():
    a,b=cycle.run(),cycle.run()
    must(baseline.canonical(a)==baseline.canonical(b),"exact repeat")
    return {"sha256":baseline.digest(a),"exact_equal":True,"scope":"two deterministic synthetic executions"}

def report():
    rows={}
    for key,fn in zip("ABCDEFGHIJKL",(a,b,c,d,e,f,g,h,i,j,k,l)):
        rows[key]={"status":"PASS_LOCAL_REFERENCE","evidence":fn()}
    return {"schema":"phiemergence.acceptance.v1","authority":"none","experiments":rows}

if __name__ == "__main__":
    # Portable byte receipt: Windows text stdout translates LF to CRLF.
    sys.stdout.buffer.write(baseline.canonical(report()) + b"\n")
