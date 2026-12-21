"""Legacy: append-only analytical timeline backed by Continuum."""
from pathlib import Path
from tempfile import TemporaryDirectory

from .continuum import Journal, canonical

KINDS = {"question", "experiment", "failure", "result", "dissent", "correction"}
_PRIVATE_FIELDS = {"record_type", "lineage", "narrative", "target"}


def _reduce(rows):
    by_digest, invalidated, superseded = {}, {}, {}
    for row in rows:
        c = row["content"]
        if row["kind"] != "legacy":
            continue
        if (set(c) != _PRIVATE_FIELDS or type(c["record_type"]) is not str
                or c["record_type"] not in KINDS):
            raise ValueError("LEGACY_RECORD_SHAPE")
        role, lineage, target = c["record_type"], c["lineage"], c["target"]
        if (type(lineage) is not str or not lineage.strip()
                or type(c["narrative"]) is not str or not c["narrative"].strip()):
            raise ValueError("LEGACY_CONTENT")
        if row["version"] != 1 or row["supersedes"] is not None:
            raise ValueError("APPEND_ONLY_LEGACY")
        digest = row["digest"]
        dependencies = row["dependencies"]
        if any(h not in by_digest or by_digest[h]["content"]["lineage"] != lineage
               for h in dependencies):
            raise ValueError("UNKNOWN_OR_MIXED_LINEAGE_DEPENDENCY")
        if role == "question":
            if dependencies or target is not None:
                raise ValueError("QUESTION_CANNOT_HAVE_PARENTS")
            if any(r["content"]["lineage"] == lineage for r in by_digest.values()):
                raise ValueError("DUPLICATE_LINEAGE_ROOT")
        else:
            if not dependencies:
                raise ValueError("MISSING_LINEAGE")
            if role != "correction" and target is not None:
                raise ValueError("UNEXPECTED_CORRECTION_TARGET")
            if role == "result" and any(h in invalidated or h in superseded for h in dependencies):
                raise ValueError("STALE_RESULT_DEPENDENCY")
        if role == "correction":
            if (type(target) is not str or target not in dependencies or target in superseded
                    or target in invalidated or by_digest[target]["content"]["record_type"] not in {"result", "correction"}):
                raise ValueError("INVALID_OR_STALE_CORRECTION_TARGET")
            supporting = [h for h in dependencies if h != target]
            if not supporting or not any(by_digest[h]["content"]["record_type"] in
                                         {"dissent", "failure", "experiment"} for h in supporting):
                raise ValueError("CORROBORATING_EVENT_REQUIRED")
            superseded[target] = digest
            # Mark prior result conclusions whose dependency chain touches target.
            # Failure/dissent/experiment records still exist as observations even
            # if the conclusion they originally discussed has been superseded.
            closure = {target}
            for h, candidate in by_digest.items():
                if closure.intersection(candidate["dependencies"]):
                    closure.add(h)
                    if candidate["content"]["record_type"] in {"result", "correction"}:
                        invalidated.setdefault(h, digest)
        by_digest[digest] = row

    return [{**row, "status": ("superseded" if h in superseded else "dependency_invalidated"
                              if h in invalidated else "recorded"),
             "status_evidence": superseded.get(h, invalidated.get(h))}
            for h, row in by_digest.items()]


class Legacy:
    def __init__(self, journal):
        self.journal = journal

    def record(self, object_id, record_type, narrative, *, lineage, dependencies=(),
               provenance=(), target=None):
        if record_type == "correction" and target is None:
            raise ValueError("MISSING_CORRECTION_TARGET")
        content = {"record_type": record_type, "lineage": lineage,
                   "narrative": narrative, "target": target}
        # Validate domain transitions and insert under the same writer lock.
        with self.journal._transaction():
            rows = self.journal.records()
            row = self.journal._prepare(rows, object_id, "legacy", content,
                                        dependencies, provenance, None)
            _reduce(rows+[row])
            self.journal._write(row)
        return row

    def correct(self, object_id, target, narrative, *, lineage, evidence, provenance=()):
        if type(evidence) not in (list, tuple):
            raise ValueError("LINK_ARRAY_REQUIRED")
        return self.record(object_id, "correction", narrative, lineage=lineage,
                           dependencies=(target, *evidence), provenance=provenance,
                           target=target)

    def timeline(self, *, through=None, lineage=None):
        with self.journal._transaction():
            self.journal.verify()
            rows = self.journal.records()
            if through is not None:
                if type(through) is not int or not 0 <= through <= len(rows):
                    raise ValueError("REPLAY_BOUND")
                rows = rows[:through]
            timeline = _reduce(rows)
        return [r for r in timeline if lineage is None or r["content"]["lineage"] == lineage]

    def replay(self, *, through=None, lineage=None):
        view = self.timeline(through=through, lineage=lineage)
        return {"authority": "none", "classification": "LOCAL_HISTORY_RECOMPUTED",
                "through": through, "lineage": lineage, "timeline": view}


def demo():
    with TemporaryDirectory(prefix="legacy-") as d:
        file = Path(d) / "legacy"
        with Journal(file) as journal:
            l = Legacy(journal)
            lineage = "experiment-e"
            q = l.record("q", "question", "Which sample is stable?", lineage=lineage,
                         provenance=("fixture:experiment-e",))
            attempt = l.record("x", "experiment", "Run controlled observation", lineage=lineage,
                               dependencies=(q["digest"],))
            result = l.record("r", "result", "Sample A appears stable", lineage=lineage,
                              dependencies=(attempt["digest"],))
            l.record("derived", "result", "Use A for follow-up", lineage=lineage,
                     dependencies=(result["digest"],))
            failure = l.record("f", "failure", "Repeat did not support A", lineage=lineage,
                               dependencies=(attempt["digest"],))
            dissent = l.record("d", "dissent", "Repeat conflicts with A conclusion", lineage=lineage,
                               dependencies=(result["digest"], failure["digest"]))
            l.correct("c", result["digest"], "Stability remains unresolved", lineage=lineage,
                      evidence=(dissent["digest"],))
            before = l.replay(through=6)
            after = l.replay()
            raw = journal.export_bytes()
        with Journal(Path(d) / "recovered") as journal:
            journal.import_bytes(raw)
            return {"authority": "none", "classification": "LOCAL_SYNTHETIC_FIXTURE",
                    "before": before["timeline"], "after": after["timeline"],
                    "byte_exact_replay": canonical(after) == canonical(Legacy(journal).replay())}


if __name__ == "__main__":
    print(canonical(demo()).decode("ascii"))
