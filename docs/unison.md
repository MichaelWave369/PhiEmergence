# R08 — Unison
Versioned capability manifests and request/response envelopes are pure local data.
The mock projects one descriptor, not a command or transport. Schemas and versions
must explicitly intersect; the first sorted compatible schema and highest common
version form a deterministic negotiated pair. Manifests are restricted to one
capability and the listed schema/version combinations must all be supported.
Implementations retain their own internals; only this mock vocabulary is shared.

Audience and capability are matched before a descriptor is released. Effective
scope is the intersection of requested scopes, adapter-supported scopes and the
separate originating grant supplied by the local caller. Requested scopes do not
convey authority. Dependencies need individually declared mock receipts, which
cannot be supplied in the request. No external endpoint, credentials, handoff,
operations, or dispatch are supported. Scope-set inclusion is not authentication.
The source labels in this fixture are synthetic references, not authenticated
receipts. A real deployment would need separately established identity, policy,
dependency validation, expiry and revocation outside this local prototype.

Run python -m unittest discover -s tests -p test_unison.py.
