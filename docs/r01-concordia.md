# R01 Concordia

Terms are immutable, hashed, and include both parties, two independent roles,
capability, budget, scope, mock reward, expiration and optional parent digest.
Submission is not consent. Both parties must accept the exact terms, and a
counterproposal is a new digest without inherited acceptance. Decline,
cancellation, withdrawal and expiration do not remove protected baseline
participation or alter balances. The independently assigned synthetic verifier
must attest to an exact evidence digest; a separate settlement actor must
present its exact readiness digest. Checks precede bounded integer transfer.

The actor registry is a test trust assumption: names are not authenticated
identities, and hashes are integrity bindings, not signatures. The ledger is
single-threaded and in-memory; it is not a transaction service or an authority
grant. The clock is supplied explicitly by the test host. No real financial
value, system resources, external dispatch, or network connectivity.

Replay: `python -c 'from phiemergence.concordia import demo; print(demo())'`.
