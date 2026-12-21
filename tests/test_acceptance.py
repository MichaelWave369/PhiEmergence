import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from phiemergence import acceptance,baseline,continuum,cycle
from phiemergence.observatory import experience,replay,store_cycle

class EndToEnd(unittest.TestCase):
    def test_acceptance_cli_matches_pinned_bytes(self):
        root = Path(__file__).resolve().parents[1]
        expected = (root / "evidence" / "acceptance.json").read_bytes()
        actual = subprocess.check_output([sys.executable, "-m", "phiemergence.acceptance"], cwd=root)
        self.assertEqual(actual, expected)
    def test_all_acceptance_experiments(self):
        out=acceptance.report()
        self.assertEqual(tuple(out["experiments"]),tuple("ABCDEFGHIJKL"))
        self.assertEqual(out["authority"],"none")
        self.assertEqual(out["experiments"]["J"]["evidence"]["stages"],list(cycle.STAGES))
        self.assertEqual(baseline.canonical(out),baseline.canonical(acceptance.report()))
    def test_stable_snapshot_and_persistence(self):
        x=experience("cycle",{"seed":7})
        self.assertEqual(replay(x),x)
        with TemporaryDirectory() as temp:
            p=Path(temp,"db.sqlite")
            store_cycle(p,x);store_cycle(p,x)
            with continuum.Journal(p) as j:
                self.assertEqual(len(j.records()),1)
                self.assertEqual(j.records()[0]["content"]["authority"],"none")
    def test_invalid_transition(self):
        with TemporaryDirectory() as temp, continuum.Journal(Path(temp,"db")) as db:
            machine=cycle.Lifecycle(db,369)
            with self.assertRaisesRegex(ValueError,"INVALID_TRANSITION"):machine.advance("Integrate",{})
            self.assertEqual(db.records(),[])

    def test_stage_receipt_detachment(self):
        with TemporaryDirectory() as temp, continuum.Journal(Path(temp,"db")) as db:
            machine=cycle.Lifecycle(db,369)
            source={"receipt":[1]}
            out=machine.advance("Observe",source)
            source["receipt"].append(2)
            out["result"]["receipt"].append(3)
            visible=machine.steps
            visible[0]["result"]["receipt"].append(4)
            self.assertEqual(machine.steps[0]["result"],{"receipt":[1]})
            self.assertEqual(db.records()[0]["content"]["result"],{"receipt":[1]})

    def test_same_origin_transport(self):
        import http.client
        from http.server import HTTPServer
        from threading import Thread
        from phiemergence.observatory import make_handler
        with TemporaryDirectory() as temp:
            root=Path(temp)
            server=HTTPServer(("127.0.0.1",0),make_handler(root,0))
            port=server.server_port
            server.RequestHandlerClass=make_handler(root,port)
            t=Thread(target=server.serve_forever,daemon=True)
            t.start()
            try:
                conn=http.client.HTTPConnection("127.0.0.1",port,timeout=3)
                ask=json.dumps({"op":"demo","pillar":"wonder"})
                for origin,expected in (("https://outside.example",403),(f"http://127.0.0.1:{port}",200)):
                    conn.request("POST","/api/experience",ask,{"Content-Type":"application/json","Origin":origin})
                    answer=conn.getresponse()
                    self.assertEqual(answer.status,expected)
                    self.assertEqual(json.load(answer).get("authority","none"),"none")
                conn.close()
            finally:
                server.shutdown()
                server.server_close()
                t.join(3)

    def test_cancel_preview_reports_no_active_job(self):
        x=experience("sanctuary",{"action":"cancel"})
        self.assertEqual(x["body"]["result"]["outcome"],"NO_ACTIVE_EXPERIMENT")
        self.assertEqual(replay(x),x)

    def test_unverified_stage_cannot_pass_by_boolean_assertion(self):
        with TemporaryDirectory() as temp, continuum.Journal(Path(temp,"db")) as db:
            machine=cycle.Lifecycle(db,369)
            for name in cycle.STAGES[:6]:
                machine.advance(name,{})
            with self.assertRaisesRegex(ValueError,"VERIFICATION_SHAPE"):
                machine.advance("Verify",{"agreed":True},checked=True)
            self.assertEqual(len(db.records()),6)

    def test_direct_persistence_refuses_rehashed_false_metrics(self):
        x=experience("cycle",{"seed":11})
        x["body"]["result"]["metrics"]["work_units"]=0
        x["sha256"]=baseline.digest(x["body"])
        with TemporaryDirectory() as temp:
            path=Path(temp,"db")
            with self.assertRaisesRegex(ValueError,"NOT_REPRODUCIBLE"):
                store_cycle(path,x)
            self.assertFalse(path.exists())

    def test_verifier_checks_all_components(self):
        original=cycle.run(369)
        vals=[item["result"] for item in original["lifecycle"]]
        with TemporaryDirectory() as temp,continuum.Journal(Path(temp,"db")) as db:
            machine=cycle.Lifecycle(db,369)
            for stage,value in zip(cycle.STAGES[:5],vals[:5]):
                machine.advance(stage,value)
            altered=json.loads(baseline.canonical(vals[5]))
            altered["composition"]["histogram"]["2"]=99
            machine.advance("Experiment",altered)
            false_review=json.loads(baseline.canonical(vals[6]))
            false_review["review"]["digest"]=baseline.digest(altered["composition"])
            with self.assertRaisesRegex(ValueError,"INDEPENDENT_COMPARISON_REQUIRED"):
                machine.advance("Verify",false_review,checked=True)
