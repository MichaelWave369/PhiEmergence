import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from phiemergence.baseline import read,inspect
class Constitution(unittest.TestCase):
    def test_register_and_cli(self):
        d=json.loads(Path("docs/mission.json").read_bytes())
        self.assertEqual((len(d["rungs"]),len(d["experiments"])),(11,12))
        self.assertEqual(hashlib.sha256(Path("docs/DIRECTIVE.md").read_bytes()).hexdigest(),d["directive"])
        self.assertTrue(subprocess.check_output([sys.executable,"-m","phiemergence","--help"]))
        self.assertEqual(read(Path("examples/capability-r00.json"))["status"],"STRUCTURE_ONLY")
    def test_refusals(self):
        d=json.loads(Path("examples/capability-r00.json").read_bytes())
        for bad in ({"authority":"execute"},{"evidence":"LIVE"},{"version":True},{"outputs":["same","same"]},{"unexpected":1}):
            with self.assertRaises(ValueError): inspect({**d,**bad})
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp,"bad.json")
            for raw in (b'{"version":1,"version":2}',b' '*32769,b'['*3000+b']'*3000):
                p.write_bytes(raw)
                with self.assertRaises(ValueError): read(p)
