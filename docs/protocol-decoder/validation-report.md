# Validation report

## What counts as evidence

| Kind | Meaning | Used as |
|---|---|---|
| Real parsing | Octets go in, fields come out. The decoder has no parameter for expected values | Everything below |
| Published vectors | SUBSET-076-6-3 v3.2.0, published by the European Union Agency for Railways | Independent evidence |
| Laboratory fixtures | Made here from the text of the specification, by a program that does not use the decoder's definitions | Evidence for consistency, not independent of the reader of the text |
| Mock events | None in this module. The DEMO messages of the desktop application (S6) are fictional and are not ETCS | Not evidence |

## Method

The published collection consists of six archives with 775 databases. Each database lists, for every message, the variables in order with name, length and value. It does not contain octets of the application data.

1. `tools/decoder/official_vectors.py convert` joins the published values, each in its published length, to a bit string. This step knows nothing about packets or messages.
2. The decoder receives the octets, the container type and the declared system version, and nothing else.
3. The decoded leaves are compared with the published rows: same names, same lengths, same values, same order.

So the octets were assembled here from published values, which is why the expected values and the octets are not independent of each other. What is tested independently is the structure: which field comes when, how long it is, when optional parts exist and how often groups repeat. If the decoder were wrong in any of these, it would lose the position and the comparison would fail.

What the comparison does not test is the meaning of a value, for example the unit of a speed. The meanings come from [SUBSET-026-V360, 7.5] and are tested with selected values worked out by hand.

## Source files

From `https://www.era.europa.eu/system/files/2023-01/`. The notice of the agency allows reproduction if the source is acknowledged. The complete collection is not in the repository; the committed excerpt has 189 messages and carries the acknowledgement.

| Archive | SHA-256 |
|---|---|
| `subset_076-6-3_v320_1_out_of_6.zip` | `d7a0a0f749070bef9ade4c1c046eb96ae2c1334cbba9b472cc64a5612d5d3ae3` |
| `subset_076-6-3_v320_2_out_of_6.zip` | `0d7b5a7e3213d25f3467fbec029a51e1d6cf9c89286181e56034e832415d4ff5` |
| `subset_076-6-3_v320_3_out_of_6.zip` | `cb0bb9c621c02c1d5ca92a25d321c527767064df76b0aed19cd578b4f738706b` |
| `subset_076-6-3_v320_4_out_of_6.zip` | `16e22e6c9e082c8543b96e26826180ccb1881a8e289e5d72df0644e6e56f8c29` |
| `subset_076-6-3_v320_5_out_of_6.zip` (the address ends in `_0.zip`) | `47c5cef51b3ff8a87ce488314e6ba5afcc7909c47196aeeda67ee0be93f15778` |
| `subset_076-6-3_v320_6_out_of_6.zip` | `a3d2d83599ce1cdbc88817eda07f95dec350bcbb0e37e2e3bc7beb31178081c3` |

To repeat the full run, unpack the databases into one folder, install `access-parser`, and use `official_vectors.py convert` and `verify`. The result goes to `external/etcs-vectors`, which git ignores. If it exists, the test `test_complete_collection` runs as well.

## Result for the complete collection

| Step | Count |
|---|---:|
| Databases | 775 |
| Encrypted, not opened | 34 |
| Messages converted | 10,755 (4,512 different) |
| Messages that could not be converted | 128 |
| System version not supported | 153 |
| Decoded, with at least one difference to the published rows | 23 |
| **Decoded, all published values equal** | **10,579** |
| Values compared in these | 203,584 |

The 128 messages had rows of several languages mixed (81), or values that are not numbers or do not fit the stated length.

The 23 differences are all explained:

- In 19 the published data contradicts itself or contains the unknown packet 155 on purpose. Then the decoder shows bits where the table shows variables, or stops where the published length ends.
- 4 telegrams continue after packet 255. The decoder stops there, and everything before is equal.

| Container | Accepted | Rejected | Not supported |
|---|---:|---:|---:|
| Balise | 5,633 | 36 | 84 |
| Loop | 40 | 4 | 5 |
| Radio | 4,839 | 50 | 64 |

Rejected does not mean wrongly decoded. The sequences contain deliberate errors, and the published data has some faults of its own.

## Findings about the published data

Recorded as DISC-40 to DISC-45 in the [discrepancy register](../00-foundation/discrepancies.md).

- Message 159 without the packet 2 that the specification requires: 24 of 480 instances.
- A spare value of M_DUP in about 25 telegrams, some of them in tests of plausibility.
- The operational train number written as a decimal number instead of digits: 3 times.
- Lengths that do not match the published rows: 27 messages.
- Packets repeated against the common rules in 3 messages, and an undefined Q_MEDIA in 4 loop messages.
- Fields after packet 255 in 4 telegrams.

## Coverage

There are 103 definitions: 2 headers, 37 messages, 64 packets by direction. Counting each variable once per nesting depth, 84 definitions are exercised completely by published vectors and all 103 together with laboratory fixtures. Details per definition: [capability matrix](capability-matrix.md).

Coverage counts variables, not all combinations of optional parts and not all values.

## Assumptions that turned out wrong

| Assumption | What showed it | Change |
|---|---|---|
| The spare numbers of NC_TRAIN are values | 348 published messages were rejected without reason | They are bit numbers; regression test added |
| Every radio message uses version 2.1 | Published messages for other versions | The version is now an explicit input |
| An operational number of all F is a spare value | No clause supports it | Claim removed |
| libgsm passes all ETSI sequences as it is | Sequences with homing frames failed | Homing added, all pass |

## Robustness

| Test | Result |
|---|---|
| Every vector cut at many positions | No exception; every bit accounted for |
| Random octets and random changes of valid messages | Same |
| Wrong packet and message lengths, unknown packets and messages, unsupported versions | Reported with a code and a position |
| Same input twice | Same JSON |

## Voice

The full rate codec reproduces all SEQ and HOMING sequences of ETSI TS 100 961 bit by bit, see [codec research](codec-research.md). Numbers, priorities and the user-user element are tested against values worked out from the EIRENE text; no published vectors were found for them.

## Repository checks

| Command | Result on 2026-12-25 |
|---|---|
| `python3 -m pytest -q` | 860 passed with the complete collection present. In a fresh clone 859 passed, 1 skipped |
| `python3 tools/validate_repo.py` | No problems found |
| `python3 simulations/run_all.py --check` | Results match |
| `python3 tools/decoder/build_lab_fixtures.py --check` | Current |
| `python3 tools/decoder/capabilities.py --check` | Current |

All tests run offline. Tests of the codec are skipped where libgsm is missing.
