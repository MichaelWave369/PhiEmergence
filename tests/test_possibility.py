import unittest
from copy import deepcopy

from phiemergence import capability, possibility


class Possibilities(unittest.TestCase):
    def test_actual_demo_order_novelty_and_budget(self):
        sample = possibility.demo()
        self.assertEqual(sample["search_status"], "EXHAUSTED_WITHIN_FEASIBLE_SIMPLE_PATH_MODEL")
        self.assertEqual(sample["execution"], "NOT_ATTEMPTED")
        self.assertEqual([p["path"] for p in sample["results"]],
                         [["summarize","tabulate","describe"], ["summarize_alt","tabulate","describe"]])
        self.assertEqual([p["cost"]["time_units"] for p in sample["results"]], [6,12])
        self.assertTrue(all(p["inventory_novelty"] == "NO_ELIGIBLE_DIRECT_MATCH" for p in sample["results"]))
        source = capability.demo_inventory()
        budget = possibility.explore(source, target=capability.port("sample.report"), time_budget=1)
        self.assertFalse(budget["results"])
        self.assertGreater(budget["counts"]["budget_pruned"], 0)
        self.assertEqual(possibility.demo(), sample)

    def test_explicit_stop_causes_and_invalid_bounds(self):
        source = capability.demo_inventory()
        self.assertIn("EXPANSION_LIMIT", possibility.explore(source,max_expansions=1)["incomplete_reasons"])
        self.assertIn("DEPTH_LIMIT", possibility.explore(source,max_depth=2)["incomplete_reasons"])
        self.assertIn("CANDIDATE_LIMIT", possibility.explore(source,max_candidates=1)["incomplete_reasons"])
        with self.assertRaises(ValueError):
            possibility.explore(source,max_depth=999)
        with self.assertRaises(ValueError):
            possibility.explore(source,max_candidates=True)

    def test_structural_alias_duplicate_but_not_just_type(self):
        caps = capability.demo_inventory()["capabilities"]
        alias = deepcopy(next(x for x in caps if x["id"] == "summarize"))
        alias["id"] = "a_alias"
        blob = capability.inventory(caps+[alias])
        result = possibility.explore(blob,start=capability.port("sample.integer-series"),
                                     target=capability.port("sample.report"))
        self.assertEqual(len(result["results"]), 2)
        self.assertEqual(result["counts"]["structural_duplicates"], 1)
        self.assertEqual(result["results"][0]["path"][0], "a_alias")
        self.assertEqual(result["results"][1]["path"][0], "summarize_alt")

    def test_disabling_source_removes_dependent_candidates(self):
        source = capability.demo_inventory()
        self.assertEqual(possibility.explore(source,as_of=101)["eligible_capabilities"], 0)
        caps = source["capabilities"]
        direct = deepcopy(next(x for x in caps if x["id"] == "summarize"))
        direct["id"] = "direct"
        direct["output"] = capability.port("sample.report")
        direct["source"]["path"] = "direct.json"
        direct["source"]["sha256"] = "2"*64
        result = possibility.explore(capability.inventory(caps+[direct]),
                                     start=capability.port("sample.integer-series"),
                                     target=capability.port("sample.report"))
        self.assertTrue(result["results"])
        self.assertTrue(all(p["inventory_novelty"] == "DIRECT_MATCH_EXISTS" for p in result["results"]))
