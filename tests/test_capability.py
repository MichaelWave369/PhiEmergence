import unittest
from copy import deepcopy

from phiemergence.capability import canonical, demo_inventory, describe_port, graph, inventory, load_inventory, manifest, port


class Capabilities(unittest.TestCase):
    def test_reordered_input_and_non_authority(self):
        source = demo_inventory()
        shuffled = inventory(source["capabilities"][::-1])
        self.assertEqual(canonical(shuffled), canonical(load_inventory(canonical(source))))
        report = graph(source)
        self.assertEqual(report["authority"], "none")
        self.assertIn(["summarize", "tabulate", "describe"], report["candidate_paths"])
        self.assertTrue(all(n["evidence"] == "DECLARED" for n in report["nodes"].values()))
        self.assertTrue(all(n["source_observation"] == "PIN_NOT_CONFIRMED" for n in report["nodes"].values()))

    def test_strict_formats(self):
        with self.assertRaises(ValueError):
            load_inventory(b'{"schema":"unknown","schema":"unknown"}')
        with self.assertRaises(ValueError):
            load_inventory(b" "*65537)
        with self.assertRaises(ValueError):
            port("sample.shell-source")
        self.assertNotEqual(describe_port(port("sample.table",1)), describe_port(port("sample.table",2)))
        schema = describe_port(port("sample.report"))
        self.assertFalse(schema["additionalProperties"])
        schema["additionalProperties"] = True
        self.assertFalse(describe_port(port("sample.report"))["additionalProperties"])
        source = demo_inventory()
        bogus = deepcopy(source["capabilities"][0])
        bogus["source"]["path"] = "a/../b"
        with self.assertRaises(ValueError):
            inventory([bogus])
        with self.assertRaises(ValueError):
            inventory(source["capabilities"]+source["capabilities"])
        with self.assertRaises(ValueError):
            inventory([{**source["capabilities"][0], "execute": "untrusted"}])

    def test_stale_pin_dependency_and_source_status(self):
        base = demo_inventory()["capabilities"]
        lookup = {c["id"]: c for c in deepcopy(base)}
        provider = lookup["tabulate"]
        consumer = lookup["describe"]
        consumer["dependencies"] = [{"id":"tabulate","revision":provider["source"]["revision"]}]
        provider["expires_at"] = 1
        report = graph(inventory(list(lookup.values())), as_of=2)
        self.assertIn("BLOCKED_DEPENDENCY:tabulate", report["nodes"]["describe"]["reasons"])
        repo = {"repository":provider["source"]["repository"],
                "revision":"2"*40, "assets":[]}
        report = graph(inventory([provider], [repo]))
        self.assertIn("STALE_REVISION", report["nodes"]["tabulate"]["reasons"])
        repo["revision"] = provider["source"]["revision"]
        repo["assets"] = [{k:provider["source"][k] for k in ("path","sha256")}]
        provider["evidence"] = "INSPECTED_IMPLEMENTATION"
        report = graph(inventory([provider], [repo]))
        self.assertEqual(report["nodes"]["tabulate"]["source_observation"], "PIN_MATCH")
        self.assertEqual(report["nodes"]["tabulate"]["status"], "CANDIDATE_ONLY")
        self.assertEqual(graph(inventory([provider]))["nodes"]["tabulate"]["status"], "BLOCKED")

    def test_dependency_cycle_and_port_version_incompatible(self):
        base = {m["id"]:m for m in demo_inventory()["capabilities"]}
        a, b = base["describe"], base["tabulate"]
        a["dependencies"] = [{"id":b["id"],"revision":b["source"]["revision"]}]
        b["dependencies"] = [{"id":a["id"],"revision":a["source"]["revision"]}]
        a["input"] = port("sample.table",2)
        value = graph(inventory([a,b]))
        self.assertIn("DEPENDENCY_CYCLE", value["nodes"][a["id"]]["reasons"])
        self.assertIn({"from":b["id"],"to":a["id"],"reason":"PORT_VERSION_MISMATCH"}, value["rejections"])
