# Independent read-only audit

Clone the exact final commit and inspect the [mission ledger](STATUS.md). Run the Python suite, the A–L acceptance harness twice and compare bytes with `evidence/acceptance.json`. Run the Z3 script; each row should be satisfiable before its counterexample search is unsatisfiable. Scope is a discrete abstract model, not an implementation-wide proof. Verify browser assets by building the pinned frontend, then run the shipped Playwright script against the loopback backend on desktop and narrow viewport. Browser type/build/tests require no inference or models. A native Windows CI runner is not a WaveLab desktop qualification.

Inventory covers only the 18 named peers. The source assets are exact documentation references; no live endpoint, execution grant, remote adapters or wallets exist. The single-operation Sandbox uses trusted embedding roles and deterministic local functions, not OS privilege separation. Mock rewards are integer ledger units and have no financial value. Independent implementation checks caught mutable receipt data in the original R10 prototype; regression checks require stable output after input/display mutation, and boolean flags alone cannot promote a result.

If backing out, stop the local process and keep the local `work` directory intact. Use a previously pinned candidate or a normal reviewed revert PR. Do not overwrite journals; use the Continuum export/replay path for recoverable evidence. A SHA-256 supports integrity, not authorship. Use the packaged manifest/checksum and actual hosted run IDs, not a narrative status as evidence.

## Preserved R10 Windows verification failure

The [first Windows PR run](https://github.com/MichaelWave369/PhiEmergence/actions/runs/50709059501/job/156475165012) passed all 45 original Python tests but failed the exact A–L byte comparison at byte 15,978. The preceding bytes matched; Windows text output translated the terminal newline. The repair writes the canonical JSON and one LF directly as bytes. The golden evidence and CI byte comparison are unchanged. A subprocess regression now checks the CLI receipt end to end.
