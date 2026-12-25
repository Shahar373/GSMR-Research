# Environments

Three environments, from [ADR-0005](../docs/decisions/ADR-0005-optional-scientific-dependencies.md). Versions are pinned. Run all commands from the repository root. On Windows use `.venv\…\Scripts\python` instead of `.venv/…/bin/python`.

| Environment | Manifest | Python | For |
|---|---|---|---|
| Foundation | [foundation.txt](foundation.txt) | 3.11 or later | Foundation models and checks |
| RF/DSP laboratory | [rf-dsp/requirements.txt](rf-dsp/requirements.txt) | 3.12 or later | Experiments, figures and laboratory tests |
| Full validation | [full.txt](full.txt) | 3.12 or later | All tests and validators of all sessions |

[dev.txt](dev.txt) holds Pytest and jsonschema. They are needed to check the models, not to run them.

## 1. Foundation

```bash
python3 -m venv .venv/foundation
```

```bash
.venv/foundation/bin/python -m pip install -r requirements/foundation.txt
```

```bash
.venv/foundation/bin/python simulations/run_all.py --check
```

To run the tests as well:

```bash
.venv/foundation/bin/python -m pip install -r requirements/dev.txt
```

```bash
.venv/foundation/bin/python -m pytest -q
```

The laboratory tests are reported as skipped here. That is expected.

## 2. RF/DSP laboratory

```bash
python3 -m venv .venv/lab
```

```bash
.venv/lab/bin/python -m pip install -r requirements/rf-dsp/requirements.txt
```

```bash
.venv/lab/bin/python tools/rf-dsp/run_experiments.py --output /tmp/rfdsp-check
```

```bash
.venv/lab/bin/python -m pytest -q tests/rf-dsp
```

## 3. Full research and validation

```bash
python3 -m venv .venv/full
```

```bash
.venv/full/bin/python -m pip install -r requirements/full.txt
```

```bash
.venv/full/bin/python -m pytest -q
```

```bash
.venv/full/bin/python tools/validate_repo.py
```

```bash
.venv/full/bin/python simulations/run_all.py --check
```

## Tested

All three were built from an empty virtual environment with `pip` on Linux x86-64, 2026-12-25.

| Environment | Python 3.11 | Python 3.12 | Python 3.13 |
|---|---|---|---|
| Foundation | works | not tested | works |
| RF/DSP laboratory | cannot install (NumPy 2.5.5) | works | works |
| Full validation | cannot install (NumPy 2.5.5) | works | works |

Windows, macOS and Raspberry Pi were not tested.
