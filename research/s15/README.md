# S15: independent validation of the RF models

An engineering review of the RF/DSP laboratory (S2), of the foundation simulations and of the Doppler calculator in the desktop laboratory. Everything is synthetic. Nothing outside `research/s15/` was changed.

- **Branch:** `research/s15-model-validation`
- **Base:** `feature/desktop-analyzer-s14-v0.5` at `88c38680db7c0e9d963a059e91a76ec6501f8c50`

| Deliverable | File |
|---|---|
| Technical report | [report.md](report.md) |
| Mathematical derivations | [derivations.md](derivations.md) |
| Reference implementations | [`s15ref/`](s15ref/) (standard library only) |
| Automated tests | [`tests/`](tests/) |
| Discrepancy register | [discrepancies.md](discrepancies.md) |
| Integration proposal | [integration-proposal.md](integration-proposal.md), prototype in [`s15ref/interface.py`](s15ref/interface.py) |
| Hebrew executive summary | [executive-summary-he.md](executive-summary-he.md) |

## Run it

Python 3.11 or later (the tools ran on 3.11 to 3.13, the tests on 3.12 and 3.13). The references and the comparison need no package; the tests need pytest, and some of them NumPy.

```bash
python3 -m pytest -q research/s15
```

```bash
python3 research/s15/tools/compare_saved.py --check --markdown
```

| Tool | Purpose |
|---|---|
| [`compare_saved.py`](tools/compare_saved.py) | Compares the saved results with the references; keeps [`reference/comparison.json`](reference/comparison.json) |
| [`make_grid.py`](tools/make_grid.py) | Writes [`reference/grid.json`](reference/grid.json), 294 input and output pairs for functions of the laboratory |
| [`reproduce_tie.py`](tools/reproduce_tie.py) | Shows the cause of the NumPy version difference in a few seconds (needs NumPy) |
| [`compare_runs.py`](tools/compare_runs.py) | Lists how another run of the ten experiments differs from the committed one |
| [`tolerance_audit.py`](tools/tolerance_audit.py) | Lists numbers that the regression checks guard only loosely |

[`evidence/version-matrix.json`](evidence/version-matrix.json) holds the measured version and processor comparison. The seven expected failures (`xfail`) are findings against production code. They do not turn red when that code is corrected; remove the mark then.
