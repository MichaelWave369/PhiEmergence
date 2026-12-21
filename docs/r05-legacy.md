# R05 · Legacy

Legacy builds a historical view by replaying Continuum's append-only records.
A lineage has one question and ordered explicit dependencies. Experiments,
failures, results and dissent are distinct and retain their original narratives
and source references. Corrections append a new record citing the corrected
result and an experiment, failure or dissent event. They do not rewrite or
erase the prior bytes. Historical replay at a sequence cutoff recomputes the
status as of that prefix. Corrections and stale dependent conclusions are
distinguished as superseded and dependency-invalidated. Invalidation follows
transitive prior dependencies. Non-conclusion observations such as dissent
remain visible. Correction evidence is recorded, not adjudicated as truth.

`python -m phiemergence.legacy` runs synthetic Experiment E: a result, derived
conclusion, failed repeat, recorded dissent and a correction. It returns the
original prefix, corrected timeline and a deterministic independent restore
comparison. No time or hash claim is a signature, and local privileged writers
could rewrite the entire database and hash chain. No authority is granted.
