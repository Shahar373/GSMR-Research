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

The remote had no commits and no `main` branch when S3 started, so this branch has its **own root commit**. While S3 was working,
another session pushed `research/phase-0-2-foundation`, which became the default branch, and `research/israel-railways-funkwerk`
appeared. There is still no `main`.

| Point | Consequence |
|---|---|
| None of the branches shares history with this one | A plain merge is refused, and GitHub cannot open a pull request between them |
| No path exists in both this branch and another | `git merge --allow-unrelated-histories` works without conflicts |
| Tested in a scratch clone | Results in the [verification log](../../research/protocols/verification-log.md) |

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

S3 did not wait for S1 or S2. The research was finished before `research/phase-0-2-foundation` was seen. That branch was then read in
part, to test the merge and to compare positions.

### Compared with `research/phase-0-2-foundation` (commit `e5ec43d`)

| Their item | S3 finding |
|---|---|
| Rule: newer 3GPP text is not evidence for GSM-R unless TS 102 281 lists the change | S3 cites newer texts for generic facts. 81 of 87 compared phrases stand unchanged in R98 or R99; the exceptions are in the [release note](../../research/protocols/release-applicability.md) |
| RQ-7-01, DISC-07: which data rates does SUBSET-093 v4.0.0 require? | It requires the BS25 transparent bearer (PDA-DAT-017) |
| DISC-05: is VBS mandatory? | Same reading: network and terminal differ (PDA-RWY-029) |
| RQ-7-06: GSM-R to FRMCS on the move | On-board procedure for GSM-R to FRMCS in TS 103 765-3, 7.1.4 (PDA-FRM-012). None found for the way back |
| Citation style `[CATALOG-ID, clause]` | S3 cites `PDA-…` IDs that lead to source and clause. Both can stay; a mapping of source IDs is needed for one catalogue |
| Name of the project baseline | Both say Release 99 with listed changes |

### Open contact points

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
3. Study TS 103 765 and TS 103 792 in full and obtain the newer UIC FRMCS documents.
