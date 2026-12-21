# R09 — Wonder
The deterministic research queue translates nine forms of observed gaps and
disagreements into bounded investigation proposals. The caller submits typed
signals with local evidence identifiers. Inputs are not interpreted as executable
instructions. Records are grouped by (category, subject), evidence references are
deduplicated, and a fixed priority orders categories followed by subject ID.
Priority orders work, not truth or importance outside this queue.

At most 128 signals are accepted and at most 24 grouped questions emitted.
Capped output reports omitted groups. Contradictions require two evidence
references, but these labels do not adjudicate the referenced source content.
Proposals register assumptions, an experiment outline, rough review effort,
verification expectations and qualitative uncertainty. Review effort is an
estimate, not allocated compute or a benchmark. No question grants authority.
No local model adapter, automatic experiment runner or external reads/writes
are provided. A later model adapter would require separate admission.

Run python -m unittest discover -s tests -p test_wonder.py.
