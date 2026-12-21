# ΦEmergence · Operation Infinite Becoming

A local research instrument for voluntary cooperation, typed discovery, durable evidence, protected experiments, and better questions. It does not dispatch external work, use credentials, give orders to other projects, or authorize real transfers.

## Run the Observatory

Python 3.11+ and Node 22.22.1 for a source build:

```sh
npm --prefix site ci --ignore-scripts --no-audit --no-fund
npm --prefix site run build
python -m phiemergence.observatory
```

Open **http://127.0.0.1:8776/**. The private offline candidate includes the built UI, so Python alone is sufficient to run it. On Windows, open a terminal in the extracted directory and use the same Python command. The optional local work directory is application-owned, not OS-isolated. Stop with Ctrl+C. Do not expose it on a public listener. No account, drivers or paid service needed.

Try **Nine-stage emergence cycle → Run reference cycle**. A typed graph proposes the histogram/table/report path; explicit mock consent admits it; an actual local computation and an independent sorted reference agree; only then is evidence integrated and mock settlement recorded. Exported snapshots re-run rather than inheriting authority.

```sh
python -m phiemergence cycle --seed 369
python -m phiemergence.acceptance
python -m unittest discover -s tests -v
python formal/run.py --require
```

[Constitution](docs/constitution.md) · [Verification ledger](docs/STATUS.md) · [Twelve acceptance checks](docs/acceptance.md) · [Formal scope](docs/formal.md) · [Repository inventory](docs/repository-inventory.md) · [Independent audit and rollback](docs/audit.md).

No deployment, operational certification, or consciousness claim.
