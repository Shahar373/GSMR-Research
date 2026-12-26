# Working rules for this repository

GSMR-Research is an independent research project on GSM-R and FRMCS: standards, theory, synthetic simulations. Start with [RESEARCH_STATUS.md](RESEARCH_STATUS.md) and [ROADMAP.md](ROADMAP.md).

## Limits that always apply

The project is limited to publicly documented standards, protocol architecture research, educational radio and DSP simulations, synthetic data, published conformance vectors, isolated laboratory environments, defensive security architecture analysis, and interoperability research.

Never develop, even as an example:

- interception of operational railway communications, or extraction of signalling from live networks;
- acquisition instructions for real networks, site reconnaissance or live capture procedures;
- cryptanalysis, key recovery, security circumvention or attack workflows;
- transmission into public or railway networks;
- a production receiver, an operational traffic decoder or a live SDR interface outside the isolated lab scope below.

The owner approved receive-only RSP1B measurements and public broadcast information from an authorized laboratory source only. See [ADR-0007](docs/decisions/ADR-0007-receive-only-rf-measurement.md) and [ADR-0008](docs/decisions/ADR-0008-lab-broadcast.md). All executable work uses isolated synthetic input unless the owner has reviewed an exception separately. See [ADR-0002](docs/decisions/ADR-0002-synthetic-only.md).

Never commit recordings, network captures, personal data, credentials, keys, standards documents or build artefacts.

## Evidence rules

- Do not invent identifiers, clause numbers, content or citations. If a document was not read, say so.
- Cite as `[CATALOG-ID, clause]`. Only documents with `review_level` `TARGETED` may be cited as verified, and only for clauses that were read. After reading more, update `reviewed_clauses`.
- Release 1999 is the baseline ([ADR-0003](docs/decisions/ADR-0003-release-baseline.md)). A newer 3GPP text is not evidence for GSM-R unless TS 102 281 lists the change.
- Keep the EIRENE classes MI, M, O and I. They are not interchangeable.
- Record disagreements in [discrepancies.md](docs/00-foundation/discrepancies.md); do not choose silently.
- Separate normative requirement, option, vendor behaviour, history, theory and measurement.
- Results from the older OnAir project are not evidence.
- A phase is complete when its acceptance criteria are met, not when files exist.

## Conventions

- Technical documents are in English; each phase has a Hebrew executive summary; `README_HE.md` is comprehensive. Terms follow the [glossary](docs/references/glossary.md).
- "UIC band" means 876-880/921-925 MHz. Do not call it "R-GSM".
- IDs are permanent: `REQ-XXX-nnn`, `RQ-n-nn`, `HYP-nn`, `DISC-nn`, `ADR-nnnn`. Never reuse one.
- Edit `standards/requirements.json`, then run `python3 tools/build_traceability.py`.
- Diagrams: edit `docs/diagrams/*.mmd` and copy into the chapter; the validator compares them.
- A derived number in a chapter needs a model or a test behind it.

## Checks before each commit

```bash
python3 tools/validate_repo.py
```

```bash
python3 -m pytest -q
```

```bash
python3 simulations/run_all.py --check
```

## Git

Work on research branches, push after each logical step and compare the remote commit ([procedure](docs/00-foundation/backup-and-recovery.md)). Do not merge into `main` automatically.
