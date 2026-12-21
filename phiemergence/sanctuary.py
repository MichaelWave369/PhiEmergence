"""Sanctuary: application-only synthetic workspaces, not OS isolation."""
from hashlib import sha256
import json
import re
from threading import RLock
from time import monotonic_ns

SCHEMA = "phiemergence.sanctuary.v1"
NOTICE = "APPLICATION_ONLY_NOT_OS_ISOLATION"
_NAME = re.compile(r"[A-Za-z0-9_-]{1,48}\Z")
OPS = frozenset(("sum", "sum_squares", "count_even"))
PERMS = frozenset(("read", "experiment"))
MAX_UNITS = 10_000
MAX_BLOB = 200_000


def _name(value):
    if type(value) is not str or not _NAME.fullmatch(value):
        raise ValueError("invalid logical identifier")
    return value


def _bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _strict_pairs(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate key")
    return result


def _data(seq):
    if type(seq) not in (tuple, list) or len(seq) > MAX_UNITS or any(
            type(x) is not int or abs(x) > 10**6 for x in seq):
        raise ValueError("reference outside integer fixture bounds")
    return tuple(seq)


def _integer(x, lo, hi):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError("budget or timeout outside bounds")
    return x


class Workspace:
    """Bind trusted caller identity at the embedding boundary; no ANC check.

    References and results are logical records, not filesystem paths. No file
    opens, untrusted callbacks, outbound calls, or executable payloads.
    """
    def __init__(self, owner, workspace_id, reference, *, units=MAX_UNITS):
        self.owner, self.workspace_id = _name(owner), _name(workspace_id)
        self._reference = _data(reference)
        self._cap = _integer(units, 0, MAX_UNITS)
        self._spent = 0
        self._grants = {}
        self._active = {}
        self._outputs = []
        self._lock = RLock()

    def _allow(self, actor, scope):
        if _name(actor) != self.owner and scope not in self._grants.get(actor, ()):
            raise PermissionError("workspace operation not permitted")

    def grant(self, actor, party, permissions):
        with self._lock:
            if actor != self.owner:
                raise PermissionError("owner only")
            _name(party)
            if party == self.owner or type(permissions) not in (tuple, list) or any(
                    type(s) is not str or s not in PERMS for s in permissions):
                raise ValueError("invalid scoped grant")
            self._grants[party] = frozenset(permissions)

    def withdraw(self, actor, party):
        with self._lock:
            if actor != self.owner and actor != party:
                raise PermissionError("owner or affected party only")
            _name(party)
            self._grants.pop(party, None)
            for state in self._active.values():
                if state["actor"] == party:
                    state["cancelled"] = True

    def reference(self, actor):
        with self._lock:
            self._allow(actor, "read")
            return self._reference

    def cancel(self, actor):
        with self._lock:
            item = self._active.get("experiment")
            if item is None or actor not in (self.owner, item["actor"]):
                raise PermissionError("job not available")
            item["cancelled"] = True

    def run(self, actor, operation, *, timeout_ms=100):
        if type(operation) is not str or operation not in OPS:
            raise ValueError("not an allowlisted computation")
        job = "experiment"
        timeout_ns = _integer(timeout_ms, 0, 1000) * 1_000_000
        with self._lock:
            self._allow(actor, "experiment")
            if self._active or len(self._outputs) >= 128:
                raise RuntimeError("workspace capacity exhausted")
            cost = max(1, len(self._reference))
            if self._spent+cost > self._cap:
                return {"state":"EXHAUSTED"}
            # Reservation remains charged when interrupted; no free retry loop.
            self._spent += cost
            state = {"actor":actor, "cancelled":False}
            self._active[job] = state
        deadline = monotonic_ns()+timeout_ns
        score = 0
        try:
            for n in self._reference:
                with self._lock:
                    if state["cancelled"]:
                        return {"state":"CANCELLED"}
                if monotonic_ns() >= deadline:
                    return {"state":"TIMED_OUT"}
                score += n if operation == "sum" else n*n if operation == "sum_squares" else int(n%2==0)
            with self._lock:
                if state["cancelled"]:
                    return {"state":"CANCELLED"}
                if monotonic_ns() >= deadline:
                    return {"state":"TIMED_OUT"}
                row = {"operation":operation, "value":score}
                self._outputs.append(row)
                return {"state":"COMPLETE", **row}
        finally:
            with self._lock:
                del self._active[job]

    def outputs(self, actor):
        with self._lock:
            self._allow(actor, "read")
            return [dict(row) for row in self._outputs]

    def export(self, actor):
        with self._lock:
            if actor != self.owner or self._active:
                raise PermissionError("only owner may export idle workspace")
            body = dict(schema=SCHEMA, owner=self.owner, workspace=self.workspace_id,
                        reference=list(self._reference), units=self._cap,
                        spent=self._spent, outputs=self.outputs(actor))
            return _bytes({"body":body, "sha256":sha256(_bytes(body)).hexdigest()})

    @classmethod
    def recover(cls, actor, workspace_id, payload, *, expected_sha256):
        # External caller-supplied pin is required. This is not authentication;
        # trust in both calling principal and retained pin is the embedding's job.
        if (type(payload) is not bytes or len(payload) > MAX_BLOB or
                sha256(payload).hexdigest() != expected_sha256):
            raise ValueError("snapshot bytes do not match trusted pin")
        try:
            envelope = json.loads(payload, object_pairs_hook=_strict_pairs)
            body = envelope["body"]
            if (set(envelope) != {"body","sha256"} or _bytes(envelope) != payload or
                    envelope["sha256"] != sha256(_bytes(body)).hexdigest() or
                    set(body) != {"schema","owner","workspace","reference","units","spent","outputs"} or
                    body["schema"] != SCHEMA or body["owner"] != actor or body["workspace"] != workspace_id):
                raise ValueError("wrong snapshot schema or workspace scope")
            w = cls(actor, workspace_id, body["reference"], units=body["units"])
            w._spent = _integer(body["spent"], 0, w._cap)
            rows = body["outputs"]
            cost = max(1,len(w._reference))
            if type(rows) is not list or len(rows)>128 or len(rows)*cost>w._spent or w._spent%cost:
                raise ValueError("inconsistent snapshot accounting")
            values = {"sum":sum(w._reference), "sum_squares":sum(n*n for n in w._reference),
                      "count_even":sum(n%2==0 for n in w._reference)}
            for row in rows:
                if (type(row) is not dict or set(row) != {"operation","value"} or
                        type(row["value"]) is not int or row["value"] != values.get(row["operation"])):
                    raise ValueError("invalid recorded result")
            w._outputs = rows
            return w
        except (KeyError, TypeError, RecursionError) as exc:
            raise ValueError("invalid snapshot") from exc


def demo():
    w = Workspace("owner","sanctuary",(1,2,3),units=9)
    w.grant("owner","guest",["experiment","read"])
    completed = w.run("guest","sum_squares",timeout_ms=1000)
    timed_out = w.run("guest","sum",timeout_ms=0)
    w.withdraw("guest","guest")
    w.run("owner","count_even",timeout_ms=1000)
    exhausted = w.run("owner","sum")
    payload = w.export("owner")
    restored = Workspace.recover("owner","sanctuary",payload,expected_sha256=sha256(payload).hexdigest())
    return dict(schema=SCHEMA,isolation=NOTICE,authority="none",anc_required=False,
                completed=completed,timed_out=timed_out,exhausted=exhausted,
                round_trip=restored.export("owner")==payload)
