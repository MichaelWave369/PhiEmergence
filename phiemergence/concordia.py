"""Synthetic local Concordia protocol. Caller identities are trusted test inputs only."""
import hashlib
import json
import re
from dataclasses import asdict, dataclass, field

MAX_UNITS = 1_000_000


def identifier(x):
    if type(x) is not str or not re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", x):
        raise ValueError("invalid identifier")
    return x


def units(x, high=MAX_UNITS):
    if type(x) is not int or not 0 <= x <= high:
        raise ValueError("integer out of bounds")
    return x


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode("utf-8")).hexdigest()


def fingerprint(value):
    if type(value) is not str or not re.fullmatch(r"[a-f0-9]{64}", value):
        raise ValueError("invalid digest")
    return value


@dataclass(frozen=True)
class Terms:
    proposal: str
    proposer: str
    recipient: str
    verifier: str
    settlement: str
    capability: str
    scope: str
    budget: int
    reward: int
    expires_at: int
    replaces: str | None = None

    def __post_init__(self):
        for name in ("proposal", "proposer", "recipient", "verifier", "settlement",
                     "capability", "scope"):
            identifier(getattr(self, name))
        if len({self.proposer, self.recipient, self.verifier, self.settlement}) != 4:
            raise ValueError("parties, verifier and settlement must be distinct")
        if self.replaces is not None:
            fingerprint(self.replaces)
        for name in ("budget", "reward", "expires_at"):
            units(getattr(self, name))
        if not self.budget:
            raise ValueError("nonzero budget required")

    @property
    def sha256(self):
        return digest({"schema": "phiemergence.concordia.terms.v1", **asdict(self)})


@dataclass
class _Entry:
    terms: Terms
    state: str = "proposed"
    accepted: set = field(default_factory=set)
    evidence: str | None = None
    readiness: str | None = None


class Concordia:
    """Single-threaded, in-memory actor simulation: no signatures or spendable money."""
    def __init__(self, capabilities, balances):
        if type(capabilities) is not dict or not 1 <= len(capabilities) <= 64:
            raise ValueError("invalid participant registry")
        self._capabilities = {}
        for name, skills in capabilities.items():
            identifier(name)
            if type(skills) not in (set, frozenset, list, tuple) or len(skills) > 64:
                raise ValueError("invalid capability declarations")
            self._capabilities[name] = frozenset(identifier(s) for s in skills)
        if type(balances) is not dict or set(balances) != set(capabilities):
            raise ValueError("balances must match the participant registry")
        self._balances = {name: units(n) for name, n in balances.items()}
        self._initial_total = sum(self._balances.values())
        if self._initial_total > MAX_UNITS:
            raise ValueError("aggregate mock units exceed the ledger bound")
        self._clock = 0
        self._entries = {}
        self._IDs = set()

    @property
    def balances(self):
        return self._balances.copy()

    @property
    def baseline(self):
        return tuple(sorted(self._capabilities))

    def tick(self, at):
        if units(at) < self._clock:
            raise ValueError("non-monotonic clock")
        self._clock = at
        for entry in self._entries.values():
            if entry.state in ("proposed", "active") and at >= entry.terms.expires_at:
                entry.state = "expired"

    def _get(self, key):
        if fingerprint(key) not in self._entries:
            raise ValueError("unknown terms digest")
        return self._entries[key]

    @staticmethod
    def _parties(entry):
        return {entry.terms.proposer, entry.terms.recipient}

    def propose(self, actor, terms):
        if type(terms) is not Terms or actor != terms.proposer:
            raise ValueError("only the named proposer may submit immutable terms")
        if len(self._entries) >= 1024 or terms.proposal in self._IDs:
            raise ValueError("duplicate proposal ID or ledger capacity exhausted")
        if terms.expires_at <= self._clock:
            raise ValueError("terms already expired")
        if any(name not in self._capabilities for name in
               (actor, terms.recipient, terms.verifier, terms.settlement)):
            raise ValueError("unknown participant")
        if terms.capability not in self._capabilities[terms.recipient]:
            raise ValueError("recipient has not declared the requested capability")
        old = None
        if terms.replaces is not None:
            old = self._get(terms.replaces)
            if (old.state != "proposed" or actor != old.terms.recipient
                    or terms.recipient != old.terms.proposer):
                raise ValueError("only recipient may counter open terms with same parties")
        key = terms.sha256
        self._entries[key] = _Entry(terms)
        self._IDs.add(terms.proposal)
        if old is not None:
            old.state = "countered"
        return self.receipt(key)

    def decide(self, actor, key, decision):
        entry = self._get(key)
        if actor not in self._parties(entry) or entry.state != "proposed":
            raise ValueError("decision requires a party and open terms")
        if decision == "reject":
            entry.state = "rejected"
        elif decision == "accept":
            if actor in entry.accepted:
                raise ValueError("duplicate acceptance")
            entry.accepted.add(actor)
            if entry.accepted == self._parties(entry):
                entry.state = "active"
        else:
            raise ValueError("invalid decision")
        return self.receipt(key)

    def stop(self, actor, key, action):
        entry = self._get(key)
        if actor not in self._parties(entry) or entry.state not in ("active", "proposed"):
            raise ValueError("cannot end these terms")
        if action not in ("cancel", "withdraw"):
            raise ValueError("unrecognized stop action")
        entry.state = {"cancel": "cancelled", "withdraw": "withdrawn"}[action]
        return self.receipt(key)

    def readiness(self, actor, key, evidence_digest):
        entry = self._get(key)
        if entry.state != "active" or actor != entry.terms.verifier or entry.readiness:
            raise ValueError("independent verifier required once on active terms")
        entry.evidence = fingerprint(evidence_digest)
        entry.readiness = digest({"terms": key, "issuer": actor, "evidence": entry.evidence})
        return self.receipt(key)

    def settle(self, actor, key, readiness_digest):
        entry = self._get(key)
        t = entry.terms
        if (actor != t.settlement or entry.state != "active" or not entry.readiness
                or readiness_digest != entry.readiness or self._balances[t.proposer] < t.reward):
            raise ValueError("verified scoped readiness and available mock units required")
        self._balances[t.proposer] -= t.reward
        self._balances[t.recipient] += t.reward
        entry.state = "settled"
        return self.receipt(key)

    def receipt(self, key):
        entry = self._get(key)
        data = {"schema": "phiemergence.concordia.receipt.v1", "terms_sha256": key,
                "state": entry.state, "accepted_by": sorted(entry.accepted),
                "scope": entry.terms.scope, "mock_transfer": (
                    entry.terms.reward if entry.state == "settled" else 0),
                "evidence_sha256": entry.evidence, "readiness_sha256": entry.readiness,
                "mock_total": self._initial_total, "external_authority": False}
        return {**data, "receipt_sha256": digest(data)}


def demo():
    lane = Concordia({"owner": [], "builder": ["analysis"], "observer": [], "ledger": []},
                     {"owner": 12, "builder": 0, "observer": 0, "ledger": 0})
    t = Terms("proposal", "owner", "builder", "observer", "ledger", "analysis", "demo", 8, 3, 20)
    initial = lane.propose("owner", t)
    unilateral = lane.decide("owner", t.sha256, "accept")
    agree = lane.decide("builder", t.sha256, "accept")
    ready = lane.readiness("observer", t.sha256, digest({"fixture": "independently reviewed"}))
    settled = lane.settle("ledger", t.sha256, ready["readiness_sha256"])
    return {"classification": "synthetic_local_only", "receipts": [initial, unilateral, agree, ready, settled],
            "mock_balances": lane.balances, "protected_baseline": list(lane.baseline)}
