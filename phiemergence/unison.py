"""Unison v1: local synthetic interoperability and permission attenuation."""
from dataclasses import dataclass
import re

SCHEMA = "unison.envelope.v1"
MANIFEST = "unison.manifest.v1"
_ID = re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")
_SCOPE = frozenset(("read_manifest", "read_summary", "prepare_proposal"))
MAX_ITEMS = 16


def _identifier(value):
    if type(value) is not str or not _ID.fullmatch(value):
        raise ValueError("invalid local identifier")
    return value


def _items(values, checker, maximum=MAX_ITEMS):
    if type(values) not in (tuple, list) or len(values) > maximum:
        raise ValueError("invalid or excessive sequence")
    result = tuple(checker(v) for v in values)
    if len(set(result)) != len(result):
        raise ValueError("duplicate value")
    return result


def _version(value):
    if type(value) is not int or not 1 <= value <= 32:
        raise ValueError("invalid protocol version")
    return value


def _scope(value):
    if type(value) is not str or value not in _SCOPE:
        raise ValueError("unsupported authority scope")
    return value


def _keys(value, keys):
    if type(value) is not dict or value.keys() != set(keys.split()):
        raise ValueError("invalid envelope shape")


@dataclass(frozen=True)
class OriginGrant:
    """Fixture supplied by the trusted local caller, never by the request."""
    grant_id: str
    origin: str
    recipient: str
    scopes: tuple
    evidence: tuple

    def __post_init__(self):
        for f in (self.grant_id, self.origin, self.recipient):
            _identifier(f)
        object.__setattr__(self, "scopes", _items(self.scopes, _scope))
        object.__setattr__(self, "evidence", _items(self.evidence, _identifier))
        if not self.evidence:
            raise ValueError("grant needs provenance")


def validate_manifest(value):
    """Return a normalized copy; payload is declarative and not an endpoint."""
    _keys(value, "schema adapter capability schemas versions scopes dependencies provenance")
    if value["schema"] != MANIFEST:
        raise ValueError("unsupported manifest schema")
    normalized = {"schema": MANIFEST}
    for f in ("adapter", "capability"):
        normalized[f] = _identifier(value[f])
    for f, check in (("schemas", _identifier), ("versions", _version), ("scopes", _scope),
                     ("dependencies", _identifier), ("provenance", _identifier)):
        normalized[f] = sorted(_items(value[f], check))
    if not all(normalized[f] for f in ("schemas", "versions", "scopes", "provenance")):
        raise ValueError("empty required capability declaration")
    if normalized["capability"] in normalized["dependencies"]:
        raise ValueError("self dependency")
    return normalized


def validate_request(value):
    _keys(value, "schema request_id origin recipient capability schemas versions scopes evidence")
    if value["schema"] != SCHEMA:
        raise ValueError("unsupported envelope schema")
    normalized = {"schema": SCHEMA}
    for f in ("request_id", "origin", "recipient", "capability"):
        normalized[f] = _identifier(value[f])
    for f, check in (("schemas", _identifier), ("versions", _version), ("scopes", _scope),
                     ("evidence", _identifier)):
        normalized[f] = sorted(_items(value[f], check))
    if not all(normalized[f] for f in ("schemas", "versions", "scopes", "evidence")):
        raise ValueError("missing request fields")
    return normalized


def _unavailable(req, reason, **detail):
    return {"schema": SCHEMA, "request_id": req["request_id"], "status": "unavailable",
            "reason": reason, "scope": [], "result": None, "dispatch_authority": False, **detail}


def project(request, manifest, grant, *, dependency_receipts=None):
    """Negotiate one permission-attenuated local descriptor. Never execute it.

    Dependency receipts come from the trusted fixture caller, not the request;
    these strings are assertions used by mock qualification, not credentials.
    Compatibility is for exact (schema, version) pairs admitted by both parties;
    each schema in a declaration deliberately supports all its listed versions.
    """
    req = validate_request(request)
    man = validate_manifest(manifest)
    if not isinstance(grant, OriginGrant):
        raise ValueError("separate originating authorization required")
    if (req["origin"], req["recipient"]) != (grant.origin, grant.recipient):
        return _unavailable(req, "authorization_audience_mismatch")
    if req["recipient"] != man["adapter"] or req["capability"] != man["capability"]:
        return _unavailable(req, "capability_unavailable")

    if dependency_receipts is None:
        dependency_receipts = {}
    if type(dependency_receipts) is not dict or len(dependency_receipts) > MAX_ITEMS:
        raise ValueError("invalid dependency evidence")
    witness = {_identifier(k): _identifier(v) for k, v in dependency_receipts.items()}
    missing = sorted(set(man["dependencies"]) - witness.keys())
    if missing:
        return _unavailable(req, "dependency_unavailable", missing_dependencies=missing)
    schemas = sorted(set(req["schemas"]) & set(man["schemas"]))
    versions = set(req["versions"]) & set(man["versions"])
    if not schemas:
        return _unavailable(req, "incompatible_schema")
    if not versions:
        return _unavailable(req, "incompatible_version")

    effective = sorted(set(req["scopes"]) & set(man["scopes"]) & set(grant.scopes))
    if not effective:
        return _unavailable(req, "permission_unavailable")
    return {"schema": SCHEMA, "request_id": req["request_id"], "status": "mock_available",
            "compatibility": {"schema": schemas[0], "version": max(versions)},
            "scope": effective, "attenuated": sorted(set(req["scopes"]) - set(effective)),
            "provenance": {"grant_id": grant.grant_id, "origin": grant.origin,
                           "recipient": grant.recipient, "request": req["evidence"],
                           "grant": sorted(grant.evidence), "adapter": man["provenance"],
                           "dependency_receipts": {k: witness[k] for k in man["dependencies"]}},
            "result": {"kind": "synthetic_descriptor", "capability": man["capability"]},
            "dispatch_authority": False}


def _fixtures():
    man = {"schema": MANIFEST, "adapter": "ledger_mock", "capability": "summary",
           "schemas": ["summary"], "versions": [1, 2],
           "scopes": ["read_summary", "prepare_proposal"], "dependencies": ["catalog"],
           "provenance": ["mock_manifest"]}
    req = {"schema": SCHEMA, "request_id": "request_one", "origin": "observer",
           "recipient": "ledger_mock", "capability": "summary", "schemas": ["summary"],
           "versions": [2, 3], "scopes": ["read_summary", "prepare_proposal"],
           "evidence": ["synthetic_request"]}
    grant = OriginGrant("grant_one", "observer", "ledger_mock", ("read_summary",),
                        ("synthetic_authorization",))
    return req, man, grant


def demo():
    req, man, grant = _fixtures()
    return {"manifest": validate_manifest(man), "request": validate_request(req),
            "available_mock": project(req, man, grant, dependency_receipts={"catalog": "mock_catalog"}),
            "unavailable_mock": project(req, man, grant),
            "classification": "synthetic_local_contract_only"}
