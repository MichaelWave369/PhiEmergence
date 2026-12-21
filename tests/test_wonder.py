import json
import unittest

from phiemergence.wonder import MAX_QUESTIONS, Signal, _PRIORITY, demo, generate


class WonderTests(unittest.TestCase):
    def test_all_categories_emit_bounded_nonexecuting_questions(self):
        signals = [Signal(kind, f"subject_{i}", ("fixture_a", "fixture_b"))
                   for i, kind in enumerate(_PRIORITY)]
        result = generate(signals)
        self.assertEqual(len(result["questions"]), 9)
        self.assertEqual(list(_PRIORITY), [q["signal"] for q in result["questions"]])
        self.assertFalse(result["automatic_experiment_execution"])
        self.assertEqual(result["local_model_adapter"], "unavailable")
        for q in result["questions"]:
            self.assertFalse(q["execution_authority"])
            for field in ("evidence", "reason", "assumptions", "proposed_experiment",
                          "estimated_resources", "verification_requirements", "uncertainty"):
                self.assertTrue(q[field])
        json.dumps(demo(), allow_nan=False)

    def test_input_permutation_deduplication_and_provenance(self):
        first = Signal("failed_experiment", "fixture", ("ref_one",))
        second = Signal("failed_experiment", "fixture", ("ref_two", "ref_one"))
        third = Signal("unresolved_dependency", "fixture", ("ref_one",))
        observed = generate([first, second, third])
        self.assertEqual(observed, generate([third, first, first, second]))
        self.assertEqual(len(observed["questions"]), 2)
        self.assertEqual(observed["questions"][0]["evidence"], ["ref_one", "ref_two"])

    def test_bounds_and_refusals(self):
        signals = [Signal("missing_capability", f"test_{i:03}", ("ref_a",)) for i in range(128)]
        result = generate(signals)
        self.assertEqual(len(result["questions"]), MAX_QUESTIONS)
        self.assertEqual(result["omitted_by_limit"], 128-MAX_QUESTIONS)
        self.assertEqual(generate(signals, limit=0)["questions"], [])
        for args in ((signals+[signals[0]],), (iter(signals),), ([{}],)):
            with self.assertRaises(ValueError):
                generate(*args)
        for limit in (-1, 25, True):
            with self.assertRaises(ValueError):
                generate(signals, limit=limit)
        for args in (("contradictory_evidence", "s", ("ref",)),
                     ("missing_capability", "../s", ("ref",)),
                     ("missing_capability", "s", ()),
                     ("missing_capability", "s", ("ref", "ref")),
                     ("invented", "s", ("ref",))):
            with self.assertRaises(ValueError):
                Signal(*args)
