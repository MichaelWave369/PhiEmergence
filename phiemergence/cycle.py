"""Deterministic, authority-free local Observe→Wonder integration."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from . import baseline, capability, concordia, continuum, possibility, sanctuary, wonder

SCHEMA="phiemergence.cycle.v1"
STAGES=("Observe","Remember","Connect","Imagine","Negotiate","Experiment","Verify","Integrate","Wonder")
ROUTE=["summarize","tabulate","describe"]
BUDGET={"time_units":8,"memory_units":8,"sample_items":8}
DEPS={"capability":"v1","concordia":"v1","continuum":"v1","possibility":"v1","sanctuary":"v1","wonder":"v1"}

def sample(seed):
    if type(seed) is not int or not 0<=seed<=9999:
        raise ValueError("SEED_LIMIT")
    return [(seed+7*i)%11-5 for i in range(8)]

def _linear_route(path, values):
    """Fixed three-stage reference computation; never interprets imported code."""
    if path!=ROUTE or type(values) is not list or len(values)!=8 or any(type(n) is not int or abs(n)>5 for n in values):
        raise ValueError("ALLOWLIST_OR_INPUT")
    histogram={}
    for x in values:
        k=str(x)
        histogram[k]=histogram.get(k,0)+1
    table=sorted([[int(x),n] for x,n in histogram.items()])
    report={"rows":len(table)}
    return {"histogram":histogram,"table":table,"report":report}

class Lifecycle:
    def __init__(self, journal, seed):
        self.journal=journal
        self.seed=seed
        self._steps=[]
        self._ordered=[]
    @property
    def steps(self):
        return json.loads(baseline.canonical(self._steps))
    def advance(self,stage,value,*,checked=False):
        value=json.loads(baseline.canonical(value))
        seq=len(self._steps)
        if seq>=len(STAGES) or stage!=STAGES[seq]:
            raise ValueError("INVALID_TRANSITION")
        if stage in ("Verify","Integrate","Wonder") and (checked is not True or not self._steps):
            raise ValueError("VERIFICATION_REQUIRED")
        prev=self._steps[-1] if self._steps else None
        if stage=="Verify":
            self._check_verification(value,prev)
        if stage=="Integrate" and prev["verification_status"]!="INDEPENDENT_FIXTURE_RECOMPUTED":
            raise ValueError("PRIOR_VERIFICATION_REQUIRED")
        status=("INDEPENDENT_FIXTURE_RECOMPUTED" if stage=="Verify" else
                "LOCAL_PREVIEW_ONLY" if stage=="Integrate" else "HYPOTHESIS" if stage in ("Imagine","Wonder") else "OBSERVED_LOCAL")
        proof={"scheme":SCHEMA,"stage":stage,"position":seq+1,"status":status,"verification_status":status,
               "authority":"none","authorization_scope":"local_synthetic_reference",
               "resource_budget":dict(BUDGET),"dependency_versions":dict(DEPS),
               "assumptions":["synthetic identities","fixed local operation vocabulary"],
               "input_digest":baseline.digest({"seed":self.seed,"previous":prev["output_digest"] if prev else None}),
               "output_digest":baseline.digest(value),"result":value,
               "refusal_reasons":[],"reproduction":{"command":"python -m phiemergence cycle","seed":self.seed}}
        row=self.journal.append(f"s{self.seed}.{seq+1:02d}","cycle-step",proof,
                                dependencies=(self._ordered[-1],) if self._ordered else (),
                                provenance=("local-reference-v1",))
        self._ordered.append(row["digest"])
        self._steps.append(proof)
        return json.loads(baseline.canonical(proof))

    def _check_verification(self,value,previous):
        if type(value) is not dict or set(value)!={"review","readiness"}:
            raise ValueError("VERIFICATION_SHAPE")
        review=value["review"]
        if type(review) is not dict or set(review)!={"reviewer","implementer","method","digest","agreed"}:
            raise ValueError("VERIFICATION_SHAPE")
        actual=previous["result"].get("composition")
        if type(actual) is not dict:
            raise ValueError("EXPERIMENT_EVIDENCE_REQUIRED")
        ordered=[]
        for n in sorted(sample(self.seed)):
            if ordered and ordered[-1][0]==n: ordered[-1][1]+=1
            else: ordered.append([n,1])
        expected={"table":ordered,"histogram":{str(k):n for k,n in ordered},"report":{"rows":len(ordered)}}
        worker={"state":"COMPLETE","operation":"sum_squares","value":sum(n*n for n in sample(self.seed))}
        if (review["agreed"] is not True or review["reviewer"]!="reviewer" or review["implementer"]!="maker"
                or review["method"]!="independently reduce sorted observations and compare"
                or review["digest"]!=baseline.digest(actual) or actual!=expected
                or previous["result"].get("workspace_output")!=worker):
            raise ValueError("INDEPENDENT_COMPARISON_REQUIRED")
        receipt=value["readiness"]
        pool,term,_=agreement_fixture()
        expected_readiness=pool.readiness("reviewer",term.sha256,review["digest"])
        if baseline.canonical(receipt)!=baseline.canonical(expected_readiness):
            raise ValueError("SCOPED_READINESS_REQUIRED")

def agreement_fixture():
    pool=concordia.Concordia({"proposer":[],"maker":["analysis"],"reviewer":[],"treasurer":[]},
                             {"proposer":20,"maker":0,"reviewer":0,"treasurer":0})
    term=concordia.Terms("compose", "proposer","maker","reviewer","treasurer","analysis","cycle",8,3,20)
    first=pool.propose("proposer",term)
    one=pool.decide("proposer",term.sha256,"accept")
    agreed=pool.decide("maker",term.sha256,"accept")
    return pool,term,(first,one,agreed)

def _proof(seed,journal):
    values=sample(seed)
    trace=Lifecycle(journal,seed)
    source=capability.demo_inventory()
    trace.advance("Observe",{"synthetic_inputs":values,"capability_count":len(source["capabilities"]),
                             "inventory_sha256":baseline.digest(source)})
    trace.advance("Remember",{"content_sha256":baseline.digest(values),"storage":"SQLite Journal v1 portable records"})
    graph=capability.graph(source)
    trace.advance("Connect",{"edges":graph["edges"],"status":"typed_fixture_only"})
    found=possibility.explore(source,start=capability.port("sample.integer-series"),target=capability.port("sample.report"),
                              time_budget=BUDGET["time_units"],memory_budget=BUDGET["memory_units"])
    if not found["results"]:
        raise ValueError("NO_FEASIBLE_COMPOSITION")
    chosen=found["results"][0]
    trace.advance("Imagine",{"classification":"HYPOTHESIS","path":chosen["path"],"limit_status":found["search_status"],
                             "structural_digest":chosen["structural_digest"]})
    pool,term,(first,one,agreed)=agreement_fixture()
    if agreed["state"]!="active":
        raise ValueError("NO_MUTUAL_AGREEMENT")
    trace.advance("Negotiate",{"proposal":first,"after_one":one,"agreement":agreed})
    isolated=sanctuary.Workspace("owner","composition",tuple(values),units=8)
    actual=isolated.run("owner","sum_squares",timeout_ms=1000)
    if actual["state"]!="COMPLETE":
        raise RuntimeError("ADMISSION_OR_TIMEOUT")
    results=_linear_route(chosen["path"],values)
    trace.advance("Experiment",{"resource_charge":8,"workspace_output":actual,"composition":results,
                                "runtime_scope":"application_allowlisted_only"})
    distinct=[]
    for x in sorted(values):
        if not distinct or distinct[-1][0]!=x: distinct.append([x,1])
        else: distinct[-1][1]+=1
    expected={"rows":len(set(values))}
    if distinct!=results["table"] or expected!=results["report"] or actual["value"]!=sum(n**2 for n in values):
        raise RuntimeError("INDEPENDENT_REFERENCE_MISMATCH")
    proof={"reviewer":"reviewer","implementer":"maker","method":"independently reduce sorted observations and compare",
           "digest":baseline.digest(results),"agreed":True}
    ready=pool.readiness("reviewer",term.sha256,proof["digest"])
    trace.advance("Verify",{"review":proof,"readiness":ready},checked=True)
    receipt=pool.settle("treasurer",term.sha256,ready["readiness_sha256"])
    trace.advance("Integrate",{"result":"recorded local composition","settlement":receipt,"mock_balances":pool.balances,
                               "no_external_write":True},checked=True)
    questions=wonder.generate([wonder.Signal("underexplored_region","other_histograms",("receipt_"+proof["digest"][:55],)),
                               wonder.Signal("scientific_limitation","sample_bound",("receipt_"+proof["digest"][:55],))])
    trace.advance("Wonder",questions,checked=True)
    bundle=journal.export_bytes()
    return {"schema":SCHEMA,"seed":seed,"classification":"EXECUTED_LOCAL_REFERENCE",
            "authority":"none","lifecycle":trace.steps,"journal_export_sha256":baseline.digest(json.loads(bundle)),
            "archive":json.loads(bundle),"metrics":{"stages":len(trace.steps),"work_units":8,"mock_anc_total":sum(pool.balances.values())},
            "discovery_queue":questions}

def run(seed=369):
    with TemporaryDirectory(prefix="phi-em-cycle-") as temp, continuum.Journal(Path(temp)/"cycle.sqlite") as j:
        return _proof(seed,j)
