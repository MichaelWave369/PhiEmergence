import json
import unittest

from phiemergence.concordia import Terms, digest
from phiemergence.symbiosis import Symbiosis, demo


class SymbiosisTests(unittest.TestCase):
    def setUp(self):
        self.s = Symbiosis({"a": [], "b": ["analysis"], "v": [], "s": []},
                            {"a": 10, "b": 0, "v": 0, "s": 0})
        self.t = Terms("one", "a", "b", "v", "s", "analysis", "scope", 5, 3, 10)
        self.k = self.t.sha256
        self.s.propose("a", self.t)

    def activate(self):
        self.s.decide("a", self.k, "accept")
        self.s.decide("b", self.k, "accept")

    def test_no_work_before_consent_or_above_budget(self):
        with self.assertRaises(ValueError):
            self.s.contribute("b", self.k, "42", 5)
        self.activate()
        for actor, quantity in (("a", 5), ("b", 6), ("b", False), ("b", 0)):
            with self.assertRaises(ValueError):
                self.s.contribute(actor, self.k, "42", quantity)
        self.assertEqual(self.s.contribute("b", self.k, "42", 5)["resource_used"], 5)
        with self.assertRaises(ValueError):
            self.s.contribute("b", self.k, "42", 5)

    def test_no_review_without_artifact_and_bad_review_preserved(self):
        self.activate()
        with self.assertRaises(ValueError):
            self.s.review("v", self.k, digest("42"), "42")
        a = self.s.contribute("b", self.k, "42", 2)
        with self.assertRaises(ValueError):
            self.s.review("b", self.k, a["artifact_sha256"], "42")
        with self.assertRaises(ValueError):
            self.s.review("v", self.k, digest("unrelated"), "42")
        self.assertFalse(self.s.review("v", self.k, a["artifact_sha256"], "41")["passed"])
        with self.assertRaises(ValueError):
            self.s.review("v", self.k, a["artifact_sha256"], "42")
        with self.assertRaises(ValueError):
            self.s.settle("s", self.k, digest("false readiness"))
        self.assertEqual(self.s.balances, {"a": 10, "b": 0, "v": 0, "s": 0})

    def test_success_and_local_previews(self):
        result = demo()
        self.assertEqual(result["settlement"]["state"], "settled")
        self.assertEqual(sum(result["mock_balances"].values()), 12)
        self.assertTrue(all(p["authority"] == "none" and not p["external_dispatch"]
                            for p in result["previews"]))
        self.assertEqual(json.dumps(demo(), sort_keys=True), json.dumps(result, sort_keys=True))

    def test_cancelled_ready_task_cannot_settle(self):
        self.activate()
        a = self.s.contribute("b", self.k, "42", 2)
        review = self.s.review("v", self.k, a["artifact_sha256"], "42")
        self.s.stop("a", self.k, "cancel")
        with self.assertRaises(ValueError):
            self.s.settle("s", self.k, review["readiness_sha256"])
