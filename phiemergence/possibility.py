"""Bounded offline composition hypotheses; R06 performs no transforms or dispatch."""
from collections import deque

from . import capability

SCHEMA = "phiemergence.possibility.v1"


def _signature(index, path):
    # Exact source and declared contract identity; alias metadata is excluded.
    # This is a structural duplicate check, never behavioral equivalence.
    return capability.digest([
        {key: index[part][key] for key in ("source","input","output","resource","dependencies")}
        for part in path
    ])


def explore(blob, *, as_of=0, start=None, target=None, max_depth=4, max_candidates=16,
            max_expansions=1000, time_budget=100, memory_budget=100):
    """Enumerate feasible simple directed paths under explicit local planning bounds."""
    if start is not None:
        start = capability._port(start)
    if target is not None:
        target = capability._port(target)
    max_depth = capability._int(max_depth, 2, 8)
    max_candidates = capability._int(max_candidates, 1, 100)
    max_expansions = capability._int(max_expansions, 1, 4096)
    time_budget = capability._int(time_budget, 0, 1000000)
    memory_budget = capability._int(memory_budget, 0, 1000000)
    graph = capability.graph(blob, as_of=as_of)
    all_nodes = {name: node["manifest"] for name, node in graph["nodes"].items()}
    nodes = {name: m for name,m in all_nodes.items()
             if graph["nodes"][name]["status"] == "CANDIDATE_ONLY"}
    next_nodes = {name: [] for name in nodes}
    for edge in graph["edges"]:
        next_nodes[edge["from"]].append(edge["to"])

    def cost(name):
        budget = nodes[name]["resource"]
        return budget["time_units"], budget["memory_units"]

    queue = deque()
    counts = {"expanded_paths": 0, "budget_pruned": 0, "depth_pruned": 0,
              "structural_duplicates": 0, "ranking_omitted": 0, "cycle_refusals": 0}
    known = {(m["input"]["kind"],m["input"]["version"],m["output"]["kind"],m["output"]["version"])
             for m in nodes.values()}
    for name, m in nodes.items():
        if start is not None and m["input"] != start:
            continue
        time, memory = cost(name)
        if time > time_budget or memory > memory_budget:
            counts["budget_pruned"] += 1
        else:
            queue.append(((name,), time, memory))

    unique = {}
    while queue and counts["expanded_paths"] < max_expansions:
        path, time, memory = queue.popleft()
        counts["expanded_paths"] += 1
        first, last = nodes[path[0]], nodes[path[-1]]
        if len(path) > 1 and (target is None or last["output"] == target):
            sig = _signature(nodes, path)
            if sig in unique:
                counts["structural_duplicates"] += 1
            else:
                i, o = first["input"], last["output"]
                relation = (i["kind"],i["version"],o["kind"],o["version"])
                unique[sig] = {
                    "path": list(path), "input": i, "output": o,
                    "structural_digest": sig, "status": "HYPOTHESIS_NOT_EXECUTED",
                    "inventory_novelty": "NO_ELIGIBLE_DIRECT_MATCH" if relation not in known else "DIRECT_MATCH_EXISTS",
                    "cost": {"time_units": time, "memory_units": memory},
                }

        for name in next_nodes[path[-1]]:
            if name in path:
                counts["cycle_refusals"] += 1
                continue
            dt, dm = cost(name)
            if time+dt > time_budget or memory+dm > memory_budget:
                counts["budget_pruned"] += 1
                continue
            if len(path) >= max_depth:
                counts["depth_pruned"] += 1
                continue
            queue.append((path+(name,), time+dt, memory+dm))

    ranked = sorted(unique.values(), key=lambda r: (r["inventory_novelty"] != "NO_ELIGIBLE_DIRECT_MATCH",
                    r["cost"]["time_units"], r["cost"]["memory_units"], len(r["path"]), r["path"]))
    counts["ranking_omitted"] = max(0, len(ranked)-max_candidates)
    reasons = [label for condition, label in (
        (bool(queue), "EXPANSION_LIMIT"),
        (counts["depth_pruned"] > 0, "DEPTH_LIMIT"),
        (counts["ranking_omitted"] > 0, "CANDIDATE_LIMIT"),
    ) if condition]
    return {
        "schema": SCHEMA, "authority": "none", "execution": "NOT_ATTEMPTED",
        "inventory_sha256": graph["inventory_sha256"], "as_of": as_of,
        "constraints": {"start": start, "target": target, "max_depth": max_depth, "max_candidates": max_candidates,
                        "max_expansions": max_expansions, "time_budget": time_budget, "memory_budget": memory_budget},
        "search_status": "INCOMPLETE" if reasons else "EXHAUSTED_WITHIN_FEASIBLE_SIMPLE_PATH_MODEL",
        "incomplete_reasons": reasons, "unexpanded_frontier_count": len(queue),
        "counts": counts, "compatible_pair_count": len(graph["edges"]),
        "eligible_capabilities": len(nodes), "results": ranked[:max_candidates],
    }


def demo():
    return explore(capability.demo_inventory(), start=capability.port("sample.integer-series"),
                   target=capability.port("sample.report"))
