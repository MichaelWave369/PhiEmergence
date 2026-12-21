"""Local simulated workforce: proposal, artifact, review, and settlement are separate."""
from .concordia import Concordia, Terms, digest, fingerprint, units


class Symbiosis:
    def __init__(self, profiles, balances):
        self._concordia = Concordia(profiles, balances)
        self._work = {}

    def propose(self, actor, terms):
        receipt = self._concordia.propose(actor, terms)
        self._work[terms.sha256] = {"terms": terms, "contribution": None, "review": None}
        return receipt

    def decide(self, actor, key, decision):
        return self._concordia.decide(actor, key, decision)

    def stop(self, actor, key, action):
        return self._concordia.stop(actor, key, action)

    def tick(self, at):
        self._concordia.tick(at)

    def _record(self, key):
        if fingerprint(key) not in self._work:
            raise ValueError("unknown task")
        return self._work[key]

    def contribute(self, actor, key, fixture, resource_used):
        record = self._record(key)
        t = record["terms"]
        if (actor != t.recipient or self._concordia.receipt(key)["state"] != "active"
                or record["contribution"] is not None):
            raise ValueError("active accepted task and assigned contributor required once")
        if type(fixture) is not str or not 1 <= len(fixture) <= 2048 or not fixture.isascii():
            raise ValueError("bounded ASCII fixture artifact required")
        resource_used = units(resource_used, t.budget)
        if resource_used == 0:
            raise ValueError("empty resource use is not evidence of contribution")
        result = {"terms_sha256": key, "actor": actor, "artifact_sha256": digest(fixture),
                  "resource_used": resource_used, "fixture_material": fixture}
        record["contribution"] = result
        return {k: v for k, v in result.items() if k != "fixture_material"}

    def review(self, actor, key, observed_artifact_digest, independently_reproduced):
        record = self._record(key)
        t = record["terms"]
        c = record["contribution"]
        if (actor != t.verifier or c is None or record["review"] is not None
                or self._concordia.receipt(key)["state"] != "active"):
            raise ValueError("assigned independent verifier and actual contribution required")
        if type(independently_reproduced) is not str or not 1 <= len(independently_reproduced) <= 2048:
            raise ValueError("bounded independent fixture result required")
        if fingerprint(observed_artifact_digest) != c["artifact_sha256"]:
            raise ValueError("verification must bind to the exact artifact")
        passed = independently_reproduced == c["fixture_material"]
        review = {"terms_sha256": key, "verifier": actor, "artifact_sha256": observed_artifact_digest,
                  "independent_result_sha256": digest(independently_reproduced), "passed": passed}
        if passed:
            verified = self._concordia.readiness(actor, key, digest(review))
            review["readiness_sha256"] = verified["readiness_sha256"]
        record["review"] = review
        return review.copy()

    def settle(self, actor, key, readiness_digest):
        return self._concordia.settle(actor, key, readiness_digest)

    def preview(self, key, destination):
        if destination not in ("PhiMadaPrime", "PhiMarket"):
            raise ValueError("unrecognized preview destination")
        r = self._record(key)
        t = r["terms"]
        return {"schema": "phiemergence.symbiosis.preview.v1", "destination": destination,
                "terms_sha256": key, "scope": t.scope, "resource_budget": t.budget,
                "state": self._concordia.receipt(key)["state"],
                "verification": "not_reviewed" if r["review"] is None else
                ("matched_fixture" if r["review"]["passed"] else "fixture_mismatch"),
                "authority": "none", "external_dispatch": False, "real_settlement": False}

    @property
    def balances(self):
        return self._concordia.balances


def demo():
    s = Symbiosis({"owner": [], "builder": ["analysis"], "observer": [], "ledger": []},
                  {"owner": 12, "builder": 0, "observer": 0, "ledger": 0})
    t = Terms("sim-job", "owner", "builder", "observer", "ledger", "analysis", "fixture", 8, 3, 20)
    s.propose("owner", t)
    s.decide("owner", t.sha256, "accept")
    s.decide("builder", t.sha256, "accept")
    artifact = s.contribute("builder", t.sha256, str(sum((2, 3))), 2)
    review = s.review("observer", t.sha256, artifact["artifact_sha256"], str(2 + 3))
    settlement = s.settle("ledger", t.sha256, review["readiness_sha256"])
    return {"classification": "synthetic_local_only", "artifact": artifact, "review": review,
            "settlement": settlement, "mock_balances": s.balances,
            "previews": [s.preview(t.sha256, dest) for dest in ("PhiMadaPrime", "PhiMarket")]}
