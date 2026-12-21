"""Strict read-only local capability inventory and typed graph, R02."""
import hashlib
import json
import re

INVENTORY = "phiemergence.inventory.v1"
MANIFEST = "phiemergence.capability.v1"
GRAPH = "phiemergence.capability-graph.v1"
MAX_BYTES = 65536
MAX_ENTRIES = 32
MAX_TICK = 10**9
EVIDENCE = ("DECLARED", "INSPECTED_IMPLEMENTATION", "TESTED", "FORMALLY_VERIFIED_PROPERTY",
            "LIVE_INTEGRATION", "UNAVAILABLE", "UNRESOLVED")
ID = re.compile(r"[a-z][a-z0-9_.-]{0,63}\Z")
REPOSITORY = re.compile(r"[A-Za-z0-9_.-]{1,64}/[A-Za-z0-9_.-]{1,64}\Z")
REVISION = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})\Z")
HASH = re.compile(r"[a-f0-9]{64}\Z")
SEGMENT = re.compile(r"[A-Za-z0-9_.-]{1,128}\Z")
# Deliberately small local data catalog. No executable, instruction, URL or secret fields.
PORTS = {"sample.integer-series": {1}, "sample.histogram": {1},
         "sample.table": {1, 2}, "sample.report": {1}, "sample.metadata": {1}}


PORT_CONTRACTS = {
    ("sample.integer-series", 1): {"type": "array", "maxItems": 128,
        "items": {"type": "integer", "minimum": -1000000, "maximum": 1000000}},
    ("sample.histogram", 1): {"type": "object", "maxProperties": 128,
        "propertyNames": {"pattern": "^-?(0|[1-9][0-9]{0,6})$"},
        "additionalProperties": {"type": "integer", "minimum": 1, "maximum": 128}},
    ("sample.table", 1): {"type": "array", "maxItems": 128,
        "items": {"type": "array", "minItems": 2, "maxItems": 2,
                  "items": {"type": "integer", "minimum": -1000000, "maximum": 1000000}}},
    ("sample.table", 2): {"type": "array", "maxItems": 128,
        "items": {"type": "object", "properties": {"label": {"type": "string", "maxLength": 64},
                  "count": {"type": "integer", "minimum": 0, "maximum": 128}},
                  "required": ["label", "count"], "additionalProperties": False}},
    ("sample.report", 1): {"type": "object", "properties": {
        "rows": {"type": "integer", "minimum": 0, "maximum": 128}},
        "required": ["rows"], "additionalProperties": False},
    ("sample.metadata", 1): {"type": "object", "properties": {
        "id": {"type": "string", "pattern": "^[a-z][a-z0-9_.-]{0,63}$"}},
        "required": ["id"], "additionalProperties": False},
}


def describe_port(contract):
    """Return the exact local JSON Schema fragment for a normalized port."""
    port = _port(contract)
    return json.loads(canonical(PORT_CONTRACTS[(port["kind"], port["version"])]))


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def digest(data):
    return hashlib.sha256(canonical(data)).hexdigest()


def _keys(value, allow):
    if type(value) is not dict or set(value) != set(allow.split()):
        raise ValueError("UNEXPECTED_FIELDS")


def _matches(value, pattern):
    if type(value) is not str or pattern.fullmatch(value) is None:
        raise ValueError("INVALID_IDENTIFIER")
    return value


def _int(value, low=0, high=MAX_TICK):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("INVALID_BOUND")
    return value


def _list(value, limit=MAX_ENTRIES):
    if type(value) is not list or len(value) > limit:
        raise ValueError("INVALID_LIST")
    return value


def _path(value):
    if (type(value) is not str or not 1 <= len(value) <= 256 or any(
        not SEGMENT.fullmatch(segment) or segment in (".", "..") for segment in value.split("/")
    )):
        raise ValueError("INVALID_REPOSITORY_PATH")
    return value


def port(kind, version=1):
    return _port({"kind": kind, "version": version})


def _port(row):
    _keys(row, "kind version")
    kind = _matches(row["kind"], ID)
    version = _int(row["version"], 1, 16)
    if kind not in PORTS or version not in PORTS[kind]:
        raise ValueError("UNKNOWN_PORT_CONTRACT")
    return {"kind": kind, "version": version}


def _repository(row):
    _keys(row, "repository revision assets")
    name = _matches(row["repository"], REPOSITORY)
    if any(part in (".", "..") for part in name.split("/")):
        raise ValueError("INVALID_REPOSITORY_NAME")
    assets = []
    for asset in _list(row["assets"]):
        _keys(asset, "path sha256")
        assets.append({"path": _path(asset["path"]), "sha256": _matches(asset["sha256"], HASH)})
    if len({a["path"] for a in assets}) != len(assets):
        raise ValueError("DUPLICATE_ASSET")
    return {"repository": name, "revision": _matches(row["revision"], REVISION),
            "assets": sorted(assets, key=lambda asset: asset["path"])}


def manifest(capability_id, *, source, input_port, output_port, time_units=1, memory_units=1,
             evidence="DECLARED", reviewed_at=0, expires_at=100, dependencies=()):
    """Construct strict portable metadata, not a runnable implementation or authority grant."""
    return _manifest({
        "schema": MANIFEST, "authority": "none", "id": capability_id, "source": source,
        "input": input_port, "output": output_port, "resource": {
            "time_units": time_units, "memory_units": memory_units
        }, "evidence": evidence, "reviewed_at": reviewed_at, "expires_at": expires_at,
        "dependencies": list(dependencies),
    })


def _manifest(row):
    _keys(row, "schema authority id source input output resource evidence reviewed_at expires_at dependencies")
    if row["schema"] != MANIFEST or row["authority"] != "none":
        raise ValueError("UNSUPPORTED_SCHEMA_OR_AUTHORITY")
    key = _matches(row["id"], ID)
    source = row["source"]
    _keys(source, "repository revision path sha256")
    repo = _matches(source["repository"], REPOSITORY)
    if any(p in (".", "..") for p in repo.split("/")):
        raise ValueError("INVALID_REPOSITORY_NAME")
    rec_source = {"repository": repo, "revision": _matches(source["revision"], REVISION),
                  "path": _path(source["path"]), "sha256": _matches(source["sha256"], HASH)}
    resources = row["resource"]
    _keys(resources, "time_units memory_units")
    evidence = row["evidence"]
    if type(evidence) is not str or evidence not in EVIDENCE:
        raise ValueError("UNKNOWN_EVIDENCE")
    reviewed_at = _int(row["reviewed_at"])
    expires_at = _int(row["expires_at"], reviewed_at)
    refs = []
    for ref in _list(row["dependencies"], 8):
        _keys(ref, "id revision")
        copy = {"id": _matches(ref["id"], ID), "revision": _matches(ref["revision"], REVISION)}
        if copy["id"] == key or copy["id"] in {r["id"] for r in refs}:
            raise ValueError("INVALID_DEPENDENCY")
        refs.append(copy)
    return {"schema": MANIFEST, "authority": "none", "id": key, "source": rec_source,
            "input": _port(row["input"]), "output": _port(row["output"]),
            "resource": {k: _int(v, 0, 1000000) for k, v in resources.items()},
            "evidence": evidence, "reviewed_at": reviewed_at, "expires_at": expires_at,
            "dependencies": sorted(refs, key=lambda ref: ref["id"])}


def inventory(capabilities, repositories=()):
    """Validate and canonicalize an offline inventory; observed evidence is not authenticated."""
    if type(capabilities) not in (list, tuple) or type(repositories) not in (list, tuple):
        raise ValueError("INVALID_INVENTORY")
    manifests = [_manifest(x) for x in _list(list(capabilities))]
    repos = [_repository(x) for x in _list(list(repositories))]
    if len({x["id"] for x in manifests}) != len(manifests):
        raise ValueError("DUPLICATE_CAPABILITY")
    if len({x["repository"].lower() for x in repos}) != len(repos):
        raise ValueError("DUPLICATE_REPOSITORY")
    normalized = {"schema": INVENTORY, "authority": "none",
                  "repositories": sorted(repos, key=lambda x:x["repository"].lower()),
                  "capabilities": sorted(manifests, key=lambda x:x["id"])}
    if len(canonical(normalized)) > MAX_BYTES:
        raise ValueError("INVENTORY_TOO_LARGE")
    return normalized


def _pairs(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("DUPLICATE_KEY")
        value[key] = item
    return value


def _nonfinite(token):
    raise ValueError("NONFINITE_VALUE")


def load_inventory(raw):
    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        raise ValueError("INVENTORY_TOO_LARGE_OR_NOT_BYTES")
    try:
        blob = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_nonfinite)
        return validate_inventory(blob)
    except (RecursionError, UnicodeError) as exc:
        raise ValueError("INVALID_INVENTORY_ENCODING") from exc


def validate_inventory(blob):
    _keys(blob, "schema authority repositories capabilities")
    if blob["schema"] != INVENTORY or blob["authority"] != "none":
        raise ValueError("UNSUPPORTED_SCHEMA_OR_AUTHORITY")
    return inventory(_list(blob["capabilities"]), _list(blob["repositories"]))


def graph(blob, *, as_of=0):
    """Report availability and all pairwise type matches without executing any path."""
    blob = validate_inventory(blob)
    as_of = _int(as_of)
    manifests = {m["id"]: m for m in blob["capabilities"]}
    repos = {r["repository"].lower(): r for r in blob["repositories"]}
    reasons = {}
    for key, m in manifests.items():
        src = m["source"]
        observed = repos.get(src["repository"].lower())
        reasons[key] = []
        if observed is not None:
            if src["revision"] != observed["revision"]:
                reasons[key].append("STALE_REVISION")
            elif {asset["path"]: asset["sha256"] for asset in observed["assets"]}.get(src["path"]) != src["sha256"]:
                reasons[key].append("SOURCE_NOT_MATCHED")
        elif m["evidence"] not in ("DECLARED", "UNAVAILABLE", "UNRESOLVED"):
            reasons[key].append("SOURCE_NOT_INSPECTED_IN_INVENTORY")
        if not m["reviewed_at"] <= as_of <= m["expires_at"]:
            reasons[key].append("OUTSIDE_FRESHNESS_WINDOW")
        if m["evidence"] in ("UNAVAILABLE", "UNRESOLVED"):
            reasons[key].append(m["evidence"])
        for d in m["dependencies"]:
            dep = manifests.get(d["id"])
            if dep is None:
                reasons[key].append("MISSING_DEPENDENCY:" + d["id"])
            elif dep["source"]["revision"] != d["revision"]:
                reasons[key].append("STALE_DEPENDENCY:" + d["id"])

    def cycle_reach(start, key, visited):
        for ref in manifests[key]["dependencies"]:
            next_id = ref["id"]
            if next_id == start:
                return True
            if next_id in manifests and next_id not in visited:
                visited.add(next_id)
                if cycle_reach(start, next_id, visited):
                    return True
        return False

    for key in manifests:
        if cycle_reach(key, key, {key}):
            reasons[key].append("DEPENDENCY_CYCLE")
    # Propagate refusal through dependents without changing source records.
    for _ in range(len(manifests)):
        blocked = {n for n, problems in reasons.items() if problems}
        for key, m in manifests.items():
            for dependency in m["dependencies"]:
                ref = dependency["id"]
                message = "BLOCKED_DEPENDENCY:" + ref
                if ref in blocked and message not in reasons[key]:
                    reasons[key].append(message)
    nodes = {key: {"manifest": m, "status": "BLOCKED" if reasons[key] else "CANDIDATE_ONLY",
                   "reasons": sorted(reasons[key]),
                   "source_observation": "PIN_MATCH" if (repos.get(m["source"]["repository"].lower()) is not None
                   and not any(r.startswith(("STALE_REVISION","SOURCE_NOT_MATCHED")) for r in reasons[key]))
                   else "PIN_NOT_CONFIRMED", "evidence": m["evidence"]}
             for key, m in manifests.items()}
    edges, rejected = [], []
    for a, left in nodes.items():
        for b, right in nodes.items():
            if a == b:
                continue
            x, y = left["manifest"]["output"], right["manifest"]["input"]
            pair = {"from": a, "to": b}
            if x != y:
                rejected.append({**pair, "reason": "PORT_VERSION_MISMATCH" if x["kind"] == y["kind"] else "PORT_KIND_MISMATCH"})
            elif left["status"] == right["status"] == "CANDIDATE_ONLY":
                edges.append({**pair, "type": x, "status": "HYPOTHESIS"})
            else:
                rejected.append({**pair, "reason": "BLOCKED_CAPABILITY"})
    outgoing = {n: [] for n in nodes}
    for edge in edges:
        outgoing[edge["from"]].append(edge["to"])
    paths = [[left, middle, right] for left in nodes for middle in outgoing[left]
             for right in outgoing[middle] if left != right]
    return {"schema": GRAPH, "authority": "none", "as_of": as_of, "inventory_sha256": digest(blob),
            "nodes": nodes, "edges": edges, "rejections": rejected,
            "candidate_paths": paths[:32], "paths_truncated": len(paths) > 32,
            "trust": "IMPORTED_METADATA_NOT_AUTHENTICATED"}


def demo_inventory():
    revision = "1"*40
    repo = "fixture/LocalData"
    recipe = (
        ("summarize", "sample.integer-series", "sample.histogram", 2),
        ("tabulate", "sample.histogram", "sample.table", 3),
        ("describe", "sample.table", "sample.report", 1),
        ("summarize_alt", "sample.integer-series", "sample.histogram", 8),
    )
    capabilities = [manifest(key, source={"repository": repo, "revision": revision,
                   "path": key+".json", "sha256": digest([key, a, b])},
                   input_port=port(a), output_port=port(b), time_units=time)
                   for key, a, b, time in recipe]
    return inventory(capabilities)


def demo():
    return graph(demo_inventory())
