import json
import unittest
from dataclasses import FrozenInstanceError, replace

from phiemergence.concordia import Concordia, Terms, demo, digest


class ConcordiaTests(unittest.TestCase):
    def setUp(self):
        self.c = Concordia({"a": ["analysis"], "b": ["analysis"], "v": [], "s": []},
                            {"a": 10, "b": 0, "v": 0, "s": 0})
        self.t = Terms("one", "a", "b", "v", "s", "analysis", "scope", 5, 3, 10)
        self.k = self.t.sha256
        self.c.propose("a", self.t)

    def activate(self):
        self.c.decide("a", self.k, "accept")
        self.c.decide("b", self.k, "accept")

    def test_consent_independence_and_receipt(self):
        self.assertEqual(self.c.decide("a", self.k, "accept")["state"], "proposed")
        with self.assertRaises(ValueError):
            self.c.decide("a", self.k, "accept")
        with self.assertRaises(ValueError):
            self.c.readiness("v", self.k, digest("fixture"))
        self.assertEqual(self.c.decide("b", self.k, "accept")["state"], "active")
        for actor in ("a", "b", "s"):
            with self.assertRaises(ValueError):
                self.c.readiness(actor, self.k, digest("fixture"))
        ready = self.c.readiness("v", self.k, digest("fixture"))
        for actor in ("a", "b", "v"):
            with self.assertRaises(ValueError):
                self.c.settle(actor, self.k, ready["readiness_sha256"])
        with self.assertRaises(ValueError):
            self.c.settle("s", self.k, digest("unrelated"))
        settled = self.c.settle("s", self.k, ready["readiness_sha256"])
        h = settled.pop("receipt_sha256")
        self.assertEqual(h, digest(settled))
        self.assertEqual(settled["state"], "settled")
        self.assertEqual(self.c.balances, {"a": 7, "b": 3, "v": 0, "s": 0})
        with self.assertRaises(ValueError):
            self.c.settle("s", self.k, ready["readiness_sha256"])

    def test_immutable_digest_and_counter(self):
        with self.assertRaises(FrozenInstanceError):
            self.t.reward = 100
        self.c.decide("a", self.k, "accept")
        newer = replace(self.t, proposal="two", proposer="b", recipient="a",
                        reward=2, replaces=self.k)
        self.c.propose("b", newer)
        self.assertEqual(self.c.receipt(self.k)["state"], "countered")
        self.assertEqual(self.c.receipt(newer.sha256)["accepted_by"], [])
        with self.assertRaises(ValueError):
            self.c.decide("a", self.k, "accept")

    def test_rejection_preserves_baseline(self):
        baseline = self.c.baseline
        self.assertEqual(self.c.decide("b", self.k, "reject")["state"], "rejected")
        self.assertEqual(self.c.baseline, baseline)
        self.assertEqual(self.c.balances["a"], 10)
        with self.assertRaises(ValueError):
            self.c.decide("a", self.k, "accept")

    def test_withdraw_and_expire(self):
        self.activate()
        self.assertEqual(self.c.stop("b", self.k, "withdraw")["state"], "withdrawn")
        newer = replace(self.t, proposal="second")
        self.c.propose("a", newer)
        self.c.tick(10)
        self.assertEqual(self.c.receipt(newer.sha256)["state"], "expired")
        with self.assertRaises(ValueError):
            self.c.tick(9)
        with self.assertRaises(ValueError):
            self.c.decide("b", newer.sha256, "accept")

    def test_invalid_terms_and_demo_replay(self):
        for overrides in ({"budget": True}, {"reward": -1}, {"verifier": "a"}, {"expires_at": 1.0}):
            with self.assertRaises(ValueError):
                replace(self.t, **overrides)
        self.assertEqual(json.dumps(demo(), sort_keys=True), json.dumps(demo(), sort_keys=True))
