# Handoff to the integration session

## What S3 delivers

| Path | Content |
|---|---|
| `docs/protocols/` | Documents 00 to 14 |
| `research/protocols/` | Source catalogue, release applicability, verification log |
| `requirements/protocols/` | Evidence schema, register, generated view |
| `tools/protocols/pda_evidence.py` | Validator, renderer, citation and document checks |
| `simulations/protocols/fernlab/` | Fictional laboratory |
| `tests/protocols/` | Tests for all of the above |

No file outside these six directories was created or changed.

## Repository state to know before merging

The remote had no commits and no `main` branch when S3 started. As a result:

1. This branch has its **own root commit**. If `main` is created from something else, the histories are unrelated and a plain merge is
   refused. Since the directories do not overlap, `git merge --allow-unrelated-histories` is expected to work without conflicts.
2. GitHub makes the **first branch pushed** to an empty repository its default branch. Check the default branch setting.
3. A pull request needs a base branch with shared history. See the status in the [verification log](../../research/protocols/verification-log.md).

## How to check

```bash
python3 -m pytest tests/protocols
```

```bash
python3 tools/protocols/pda_evidence.py validate
```

```bash
python3 tools/protocols/pda_evidence.py docs
```

Python 3.10 or later and pytest are required; `jsonschema` is optional and enables one more test. The folder adds its own import
paths in `tests/protocols/conftest.py`, so no root configuration is needed. If the integration session adds a root `pytest`
configuration, test file names are already prefixed to avoid clashes.

## Interfaces to the other sessions

S3 did not wait for S1 or S2 and has not read their work.

| Topic | S3 position | Check against |
|---|---|---|
| Definition of GSM-R | Profile plus railway service layer (PDA-ARC-006) | S1 |
| Baseline and releases | [Release applicability](../../research/protocols/release-applicability.md) | S1 |
| Source identifiers | `source-catalog.json` keys | S1, if it has its own catalogue |
| Boundary between layers 1 and 2 | Logical channels are here, bursts and coding are not | S2 |
| Frequency bands | PDA-REL-008, PDA-SI-014 | S1, S2 |
| Bit rate and delay values | [Railway data](08-railway-data.md) | S2, if it simulates bearers |

If S1 or S2 disagree with an entry, please record both sides as `CONFLICTING_SOURCES` until it is settled.

## Statements that must survive a merge

1. ASCI support does not establish GSM-R, and its absence does not rule it out (PDA-SI-011, PDA-SI-012).
2. Missing information is not evidence of absence (PDA-MET-001).
3. The synthetic laboratory is not evidence about real networks (PDA-MET-003).
4. EuroRadio, not the radio network, carries the safety responsibility for ETCS data (PDA-ETC-003).
5. Two source conflicts are unresolved: PDA-RWY-004 and PDA-DAT-012.

## Changing the register

Edit `evidence.json`, then run `validate` and `render`, and cite the new entry in a document. The tests fail if the generated views
are stale or an entry is not cited. Never reuse an ID.

## Suggested next steps

1. Settle questions 1, 2 and 9 in the [open questions](12-open-questions.md).
2. Have a second person review entries with requirement words.
3. Obtain TS 103 792 and the newer FRMCS documents.
