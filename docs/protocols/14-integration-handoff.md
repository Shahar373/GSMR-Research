# Handoff to the integration session

## What S3 delivers

| Path | Content |
|---|---|
| `docs/protocols/` | Documents 00 to 15 |
| `research/protocols/` | Source catalogue, map to the foundation catalogue, release applicability, verification log |
| `requirements/protocols/` | Evidence schema, register, generated view |
| `tools/protocols/pda_evidence.py` | Validator, renderer, citation and document checks |
| `tools/protocols/source_id_map.py` | Map between the two source catalogues |
| `simulations/protocols/fernlab/` | Fictional laboratory |
| `tests/protocols/` | Tests for all of the above |

No file outside these six directories was created or changed.

## Repository state

| Branch | Role |
|---|---|
| `research/protocol-data-architecture` | The original S3 history with its own root commit, ending at `8dd6a33`. Kept unchanged as provenance |
| `integration/s3-protocol-data` | The same six commits replayed on `research/phase-0-2-foundation` at `a29468d`, followed by later S3 updates |

Each replayed commit names its original in the message. The comparison is in the
[verification log](../../research/protocols/verification-log.md). There is no `main` branch. `research/israel-railways-funkwerk`
is not part of this integration and was not read.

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

### Compared with `research/phase-0-2-foundation` (commit `a29468d`)

The full comparison, with exact references and proposed changes, is in the
[reconciliation](15-foundation-reconciliation.md). The table below is the short form.

Nothing in that session's files was changed. These points need a decision by its owner or by the integration session.

| # | Their item | S3 finding | Suggested action |
|---|---|---|---|
| 1 | `SUBSET-093 v4.0.0` is listed as not obtained (RQ-F-01, RQ-7-01, DISC-07) | S3 read a public copy. Circuit mode requires the BS25 transparent bearer (PDA-DAT-017); QoS values are in PDA-DAT-010 to 016 and 030, 031. The limit for error-free periods was removed (PDA-DAT-024) | Revise chapter 04, radio chapter 08 and the requirements that cite v2.3.0 |
| 2 | Shunting mode is given as MI from SRS Table 2-4 | FRS 2.5.2 says optional for the network (PDA-RWY-004) | Add an entry to the discrepancy register |
| 3 | RQ-7-06: how a train moves between GSM-R and FRMCS | Both directions are described in FRMCS SRS 2.1.0 (PDA-FRM-014, 015, 018) and one in TS 103 765-3 (PDA-FRM-012) | Update the question; the catalogue there has v1.0.0 |
| 4 | Newer 3GPP text is not evidence for GSM-R unless TS 102 281 lists the change ([ADR-0003](../decisions/ADR-0003-release-baseline.md)) | S3 cites newer texts for generic facts. 81 of 87 compared phrases stand unchanged in R98 or R99; the others are in the [release note](../../research/protocols/release-applicability.md) | Decide whether to re-anchor these citations to R99 |
| 5 | Citations are written `[CATALOG-ID, clause]`, requirements `REQ-…` | S3 uses `PDA-…` IDs and a second catalogue with other source IDs | Use the [identifier map](../../research/protocols/source-id-map.md) |
| 6 | O-3001-4 is catalogued as v1.2.0 | v2.0.0 exists and was read in part | Update the catalogue |
| 7 | Its review rejected "a late message is worthless" as the reason for the transparent bearer | S3 had a similar sentence. It was wrong in the same way and has been replaced (PDA-DAT-018) | None |

Agreement was found on DISC-05 (PDA-RWY-029), on DISC-19 (PDA-ASC-008) and on Release 99 as the project baseline.

### Open contact points

| Topic | S3 position | Check against |
|---|---|---|
| Definition of GSM-R | Profile plus railway service layer (PDA-ARC-006) | S1 |
| Baseline and releases | [Release applicability](../../research/protocols/release-applicability.md) | S1 |
| Boundary between layers 1 and 2 | Logical channels are here, bursts and coding are not | S2 |
| Frequency bands | PDA-REL-008, PDA-SI-014 | S1, S2 |
| Bit rate and delay values | [Railway data](08-railway-data.md) | S2, if it simulates bearers |

If S1 or S2 disagree with an entry, please record both sides as `CONFLICTING_SOURCES` until it is settled.

## Statements that must survive a merge

1. ASCI support does not establish GSM-R, and its absence does not rule it out (PDA-SI-011, PDA-SI-012).
2. Missing information is not evidence of absence (PDA-MET-001).
3. The synthetic laboratory is not evidence about real networks (PDA-MET-003).
4. EuroRadio, not the radio network, carries the safety responsibility for ETCS data (PDA-ETC-003).
5. Three source conflicts are unresolved: PDA-RWY-004, PDA-DAT-012 and PDA-DAT-029.

## Changing the register

Edit `evidence.json`, then run `validate` and `render`, and cite the new entry in a document. The tests fail if the generated views
are stale or an entry is not cited. Never reuse an ID.

## Suggested next steps

1. Settle questions 1, 2 and 9 in the [open questions](12-open-questions.md).
2. Have a second person review entries with requirement words.
3. Study TS 103 765, TS 103 792 and the UIC FRMCS v2 set in full.
