# R03 · Continuum

The local SQLite journal stores exact UTF-8-decoded canonical JSON records.
Each object has a stable ID and explicit version; updates must name the latest
superseded digest. A content address covers object/version/kind, content,
dependencies and provenance but not journal sequence. A separate forward hash
link binds sequence and order. Evidence dependencies must point backward to
records in the same portable history. External provenance strings are labels,
not dereferenced or authenticated authorities.

Use `python -m phiemergence.continuum` for deterministic synthetic backup and
restore. `Journal.export_bytes()` produces a replayable authority-free packet
that does not need the source model, conversation or service. Imports may
extend an exact local prefix or fill an empty journal; changed/stale history,
duplicate nonempty bundles and missing dependencies are refused, not merged.
Conflicting observations are preserved as separate records. Reopening verifies
all rows. SQLite immediate write transactions roll back an entire failed import.
Schema migration verifies the v1 rows before adding the v2 unique digest index
and keeps original record bytes and digests unchanged. A corrupt v1 migration
fails without advancing its version.

This version bounds histories to 256 records, 16 KiB per record and 2 MiB per
portable packet. JSON values are bounded, exact and deterministic; no floating
numbers are accepted. These are local integrity checks, not signatures,
authentication, physical power-loss qualification or protection against a
privileged storage rewrite. Backups must be stored independently if needed.
