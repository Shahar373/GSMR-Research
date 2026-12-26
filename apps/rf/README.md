# GSMR RF Measurement

Real-time spectrum measurement for the SDRplay RSP1B on Windows x64: receive only, relative levels (dBFS), no decoding. Its place in the project is the lab scope of [ADR-0007](../../docs/decisions/ADR-0007-receive-only-rf-measurement.md).

**No RSP1B was available during development.** The adapter was tested against a stand-in library that follows the published interface of SDRplay API 3.15. See the [hardware checklist](../../docs/rf-measurement/hardware-checklist-he.md) (Hebrew).

- [Installation](../../docs/rf-measurement/installation-he.md) and [troubleshooting](../../docs/rf-measurement/troubleshooting-he.md) (Hebrew)
- [Integration contract](../../docs/rf-measurement/integration-contract.md) for the desktop application of S6
- [How it works and how it was tested](../../docs/rf-measurement/measurement-engine.md)

Run from source (Python 3.12 or later):

```bash
python -m pip install -r requirements/dev.txt
python -m gsmr_rf
```

Tests, with a C compiler for the stand-in library:

```bash
python -m pytest -q tests
```

Windows packages, with Inno Setup 6 installed:

```bash
python -m pip install -r requirements/build.txt
python packaging/build.py
```
