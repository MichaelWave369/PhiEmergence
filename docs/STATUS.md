# Verification ledger

Baseline `41a4b304d3adef259c13ddfc49da04e39125207d`: public MIT-only; no open PR, active ruleset, protected main, or initial run observed. No conflict in observed designation. No settings edited. Directive text receipt SHA-256 `1437ac6e2715806bbcfd9c4ba9b62e5bd392f0aaca0314c994d1b464381ba5d1`; [machine-readable register](mission.json). Each rung requires exact-head PR and branch checks and verified previous main. Source merge does not authorize public release.

- R00 [#1](https://github.com/MichaelWave369/PhiEmergence/pull/1): branch `28b9dec09008489a5db7959592f2df0256037b74`, main `37980b7355ac706af25ec70851eb40c7126ecdae`, two Python tests and [Linux/Windows PR CI](https://github.com/MichaelWave369/PhiEmergence/actions/runs/50707562311).

- R01 [#2](https://github.com/MichaelWave369/PhiEmergence/pull/2), exact head `63f5d06ebd6da4685a01efca9e149b86d2e9b068`, main `c0e934196427be00695c0f6179b2a2848d14c2c7`, 7 local Python tests and [Linux/Windows PR CI](https://github.com/MichaelWave369/PhiEmergence/actions/runs/50707870228).

- R02 [#3](https://github.com/MichaelWave369/PhiEmergence/pull/3), exact head `246ad8029521d7518855e69473408a1aabe7cb98`, main `536135a5387ffccbd85d9e136f2fe7cabb9f1bfd`, 11 local Python tests and [Linux/Windows PR CI](https://github.com/MichaelWave369/PhiEmergence/actions/runs/50707990220).

- R03 first hosted Windows job https://github.com/MichaelWave369/PhiEmergence/actions/runs/50708091068/job/156472132777 exposed an open SQLite test handle during temporary directory teardown (WinError 32). Explicitly close validation connection; retain every migration and rollback assertion. Constructor setup failures also close the handle.

- R03 [#4](https://github.com/MichaelWave369/PhiEmergence/pull/4), exact head `122cab672430142c47d3dddd21255e5f97150b07`, main `9abf9254eecc691f11279ebc5301fe66d449d831`, 15 local Python tests and [Linux/Windows PR CI](https://github.com/MichaelWave369/PhiEmergence/actions/runs/50708204595).

- R04 [#5](https://github.com/MichaelWave369/PhiEmergence/pull/5), exact head `c56ac5b90ffbcfbbeaa84e41fb0c5732c099dfdc`, main `0ed753a6b31c3b056df7eb267ac508ba1d747c92`, 19 local Python tests and [Linux/Windows PR CI](https://github.com/MichaelWave369/PhiEmergence/actions/runs/50708339170).

- R05 [#6](https://github.com/MichaelWave369/PhiEmergence/pull/6), exact head `19d819aaa1abb57f43b1401e04911481cfb97db1`, main `40374d01f17f0d9656f5424934cf5585fb4ad13a`, 22 local Python tests and [Linux/Windows PR CI](https://github.com/MichaelWave369/PhiEmergence/actions/runs/50708433710).

- R06 [#7](https://github.com/MichaelWave369/PhiEmergence/pull/7), exact head `13bda48e806a63d389fa55fccec41620408d2ccb`, main `4332b27003b0f7ae4bde538b2fca7db8ad218741`, 26 local Python tests and [Linux/Windows PR CI](https://github.com/MichaelWave369/PhiEmergence/actions/runs/50708527588).

- R07 [#8](https://github.com/MichaelWave369/PhiEmergence/pull/8), exact head `8262e51c1753f340435afa67f7cdc4c423b0c6c5`, main `bfc72daa0320468844647317198f28afcc6c3cb7`, 30 local Python tests and [Linux/Windows PR CI](https://github.com/MichaelWave369/PhiEmergence/actions/runs/50708652258).

- R08 [#9](https://github.com/MichaelWave369/PhiEmergence/pull/9), exact head `a9285465ddc3bca4b475cb62dc092b288f3759c6`, main `445082639ca52c8140368a67e136ef1ac68634e8`, 33 local Python tests and [Linux/Windows PR CI](https://github.com/MichaelWave369/PhiEmergence/actions/runs/50708750021).

- R09 [#10](https://github.com/MichaelWave369/PhiEmergence/pull/10), exact head `76ad600517bfb1756773112c2a08b4ce4010b242`, main `fa5137eef47ef8d692162139bd9139d28f724102`, 36 local Python tests and [Linux/Windows PR CI](https://github.com/MichaelWave369/PhiEmergence/actions/runs/50708835635).
- R10 preflight: 45 Python tests, five client tests, actual production build and both 390px/1280px Chrome 143.0.7499.4 viewport runs; 12 byte-repeatable acceptance records and nine abstract Z3 witness/counterexample pairs. The Playwright CDN was unavailable; the official compatible Google test binary was used and fingerprinted (archive SHA-256 a9a525cb3832d59a810f78f8ba6c5ed3592a6a488984627f5d827c2a365c8a5a). Independent preflight exposed mutable lifecycle views, incomplete composition evidence checking and direct persistence accepting false rehashed metrics; added detached views, full independent comparison and persistence replay plus regression gates.
