# R04 Symbiosis

A contributor must declare the requested capability, accept exact R01 terms,
and provide bounded fixture output and a positive resource-use count within
the task budget. The proposer, contributor, verifier and settlement issuer
are distinct. Verification requires actual fixture material, exact artifact
digest and the independently reproduced fixture result. Mismatches remain
recorded and cannot settle; cancellations make even ready tasks ineligible.

The budget and ANC transfers are bounded simulation, not measurements or
monetary transactions. There is no scheduler that allocates actual resources.
Actor identity and verifier independence are synthetic authority assumptions,
not established by hashes. Local previews for PhiMadaPrime and PhiMarket are
test contracts only; they grant no authority and do not invoke those systems.

Replay: `python -c 'from phiemergence.symbiosis import demo; print(demo())'`.
