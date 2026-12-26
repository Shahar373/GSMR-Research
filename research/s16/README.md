# Session S16: independent conformance audit of the ETCS decoder

Audit of the S7 decoder (`decoder/railproto/etcs`) with the 1,077 packaged examples and with synthetic probes. Everything is offline. Nothing outside `research/s16/` was changed.

| | |
|---|---|
| Base branch | `feature/desktop-analyzer-s14-v0.5` |
| Base commit | `88c38680db7c0e9d963a059e91a76ec6501f8c50` |
| Branch | `research/s16-conformance` |
| Documents used | SUBSET-026 v2.3.0, v3.6.0 and v4.0.0, chapters 3, 6, 7 and 8 in part |
| Result | 1,075 of 1,077 examples have the expected fields; 2 have the expected verdict but other fields. 23 items in the register, 2 of them decoder defects |

## Documents

| Document | Content |
|---|---|
| [Executive summary in Hebrew](docs/executive-summary-he.md) | Handoff in one page |
| [Audit report](docs/audit-report.md) | Results, commands, failures, assumptions, residual risks |
| [Discrepancy register](docs/discrepancy-register.md) | S16-001 to S16-023 with evidence and recommendation |
| [Methodology](docs/methodology.md) | How the expected results were established without the decoder |
| [Coverage matrices](docs/coverage-matrices.md) | Packets, messages and rules by version |
| [Fixture identity](docs/fixture-identity.md) | Scheme `fx1` |
| [Report format](docs/report-format.md) | `s16-conformance-report/1` and `s16-run-comparison/1` |
| [Integration contract](docs/integration-contract.md) | What S14 has to call, store and show |

## Run

Python 3.12 or later, no further packages. From the root of the repository:

```bash
python3 -m pytest -q research/s16/tests
```

```bash
PYTHONPATH=research/s16 python3 -m s16audit data --check
```

```bash
PYTHONPATH=research/s16 python3 -m s16audit explain "Subset-076-6-3_5170200_03_v400_SV21#66.6"
```

The first command takes about 15 s, the second runs all probes and takes about 15 s on four cores. The third shows every field of one example, reference against decoder.

## Folders

| Folder | Content |
|---|---|
| `s16audit/` | The package. `adapter.py` is the only module that imports the decoder; a test enforces it |
| `reference/` | Layouts and variables, taken from the documents |
| `register/` | Source of the discrepancy register |
| `schemas/` | JSON Schemas of the two formats |
| `data/` | Generated: stored run, identity index, inventory, coverage |
| `tools/` | Extraction from the published PDF files, which are not in the repository |
| `tests/` | Regression tests |
