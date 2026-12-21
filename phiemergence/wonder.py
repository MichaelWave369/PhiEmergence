"""Wonder v1: locally derive bounded questions, not execution authority."""
from dataclasses import dataclass
import re

_MAX_INPUT = 128
MAX_QUESTIONS = 24
_ID = re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")
# reason, assumption, proposal, minutes, verification, uncertainty
_RULES = {
    "missing_capability": ("A capability is not evidenced.",
        "Absence from the current inventory is not evidence of impossibility.",
        "Review the local inventory and prepare one bounded synthetic capability fixture.", 15,
        "Keep discovered capability distinct from verified behavior.", "unknown"),
    "unresolved_dependency": ("A declared dependency has no qualifying receipt.",
        "The dependency declaration may be incomplete or stale.",
        "Construct a minimal offline dependency fixture and a missing-dependency control.", 20,
        "Show both a positive receipt and explicit refusal when removed.", "unknown"),
    "contradictory_evidence": ("Two or more records conflict.",
        "The reports may describe different conditions or measurements.",
        "Compare the original records against one preregistered synthetic replay.", 30,
        "Preserve the disagreement and separate contextual differences from genuine conflict.", "conflicting"),
    "failed_experiment": ("An experiment did not meet its original criterion.",
        "Failure may reflect the setup rather than the hypothesis.",
        "Minimize the original offline fixture while preserving the failure and a known-good control.", 30,
        "Retain the failure receipt and do not retroactively change the criterion.", "failed_fixture"),
    "underexplored_region": ("A graph region has little verified evidence.",
        "Sparse graph evidence may reflect incomplete inventory rather than low capability.",
        "Inspect one bounded neighboring region and list evidence-backed and unknown relations.", 20,
        "Require source references for each observed edge; leave unknown edges unasserted.", "exploratory"),
    "unexpected_benchmark": ("An observed benchmark differed from an expectation.",
        "Operating conditions or timing variation may explain the difference.",
        "Draft a matched synthetic measurement with a fixed control and repeated runs.", 30,
        "Record conditions and variability; do not label a difference significant without analysis.", "exploratory"),
    "unverified_conjecture": ("A conjecture lacks an independent test.",
        "The conjecture may hold only under unstated assumptions.",
        "Define the domain and a bounded discriminating example plus a counterexample search.", 25,
        "Record actual witnesses and treat bounded checks separately from proof.", "hypothesis_only"),
    "untested_composition": ("Compatible contracts have not been tested in combination.",
        "Separate compatibility does not establish end-to-end behavior.",
        "Propose an offline mock handoff with a deliberate incompatibility control.", 20,
        "Show provenance and permission attenuation across both contracts.", "hypothesis_only"),
    "scientific_limitation": ("A documented scientific limitation constrains interpretation.",
        "The available measurement or model may not resolve the distinction of interest.",
        "Propose a synthetic boundary fixture showing the smallest identifiable claim.", 20,
        "Report exactly what remains non-identifiable and retain negative evidence.", "limited"),
}
_PRIORITY = {kind: index for index, kind in enumerate((
    "contradictory_evidence", "failed_experiment", "scientific_limitation",
    "unresolved_dependency", "missing_capability", "unexpected_benchmark",
    "unverified_conjecture", "untested_composition", "underexplored_region",
))}


def _id(v):
    if type(v) is not str or not _ID.fullmatch(v):
        raise ValueError("invalid evidence or subject identifier")
    return v


@dataclass(frozen=True)
class Signal:
    kind: str
    subject: str
    evidence: tuple

    def __post_init__(self):
        if type(self.kind) is not str or self.kind not in _RULES:
            raise ValueError("unknown research signal")
        _id(self.subject)
        if type(self.evidence) not in (tuple, list) or not 1 <= len(self.evidence) <= 8:
            raise ValueError("evidence must contain 1 to 8 bounded identifiers")
        items = tuple(sorted(_id(x) for x in self.evidence))
        if len(set(items)) != len(items):
            raise ValueError("duplicate evidence")
        if self.kind == "contradictory_evidence" and len(items) < 2:
            raise ValueError("contradiction needs distinct source records")
        object.__setattr__(self, "evidence", items)


def generate(signals, *, limit=MAX_QUESTIONS):
    """Rank and cap observed signals without expanding to arbitrary combinations."""
    if type(limit) is not int or not 0 <= limit <= MAX_QUESTIONS:
        raise ValueError("question limit outside supported bounds")
    if type(signals) not in (tuple, list) or len(signals) > _MAX_INPUT:
        raise ValueError("signal batch outside supported bounds")
    if not all(type(sig) is Signal for sig in signals):
        raise ValueError("typed research signals required")
    grouped = {}
    for sig in signals:
        grouped.setdefault((sig.kind, sig.subject), set()).update(sig.evidence)
    order = sorted(grouped, key=lambda entry: (_PRIORITY[entry[0]], entry[1]))
    questions = []
    for kind, subject in order[:limit]:
        why, assumption, proposal, minutes, verify, uncertainty = _RULES[kind]
        questions.append({
            "id": f"wonder_v1:{kind}:{subject}", "signal": kind, "subject": subject,
            "question": f"What does a bounded independent check establish for {subject}?",
            "evidence": sorted(grouped[kind, subject]),
            "reason": why, "assumptions": [assumption], "proposed_experiment": proposal,
            "estimated_resources": {"review_minutes": minutes, "estimate_only": True,
                                    "environment": "offline_synthetic_only"},
            "verification_requirements": [verify], "uncertainty": uncertainty,
            "classification": "research_proposal_only", "execution_authority": False,
        })
    return {"schema": "wonder.questions.v1", "questions": questions,
            "unique_signals": len(order), "omitted_by_limit": max(0, len(order)-limit),
            "local_model_adapter": "unavailable", "automatic_experiment_execution": False}


def demo():
    return generate([
        Signal("missing_capability", "inventory", ("synthetic_inventory_1",)),
        Signal("contradictory_evidence", "cache_benchmark", ("synthetic_receipt_1", "synthetic_receipt_2")),
        Signal("untested_composition", "contract_handoff", ("synthetic_manifest_1",)),
        Signal("scientific_limitation", "observer_resolution", ("synthetic_limitation_1",)),
    ])
