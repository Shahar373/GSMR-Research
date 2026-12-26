# Audit report, session S16

Subject: `railproto.etcs` at commit `88c38680db7c0e9d963a059e91a76ec6501f8c50`. Evidence in this report is a test result unless it is marked as an estimate or an assumption.

## Result

The decoder places, reads and interprets the fields of the packaged examples as the documents define them. No example has a verdict that the documents exclude. Two examples have the right verdict and other fields.

The weak point is not the decoder but the comparison around it: the desktop application compares only the verdict, and it finds a fixture by its position in a list. A wrong unit, scale or label would be shown as MATCH.

| Class | Meaning | Examples |
|---|---|---:|
| AGREES | Decoder and reference agree, the data is valid | 910 |
| AGREES_FAULT | Decoder and reference agree that the data is not valid or not supported | 66 |
| OPEN_RULE | The fields agree; the documents leave the verdict open | 32 |
| SOURCE_CONTRADICTION | The rows of the example contradict the layout; decoder and reference agree with each other | 67 |
| DECODER_DIFFERENCE | Same verdict, other fields | 2 |
| **Total** | | **1,077** |

One of the two DECODER_DIFFERENCE examples (S16-009) also contradicts its rows, so 68 examples have contradicting rows in all: 65 published, 3 from the laboratory.

| Container | Published rows | Laboratory | Total |
|---|---:|---:|---:|
| BALISE | 479 | 28 | 507 |
| LOOP | 40 | 2 | 42 |
| RADIO | 520 | 8 | 528 |
| **Total** | **1,039** | **38** | **1,077** |

## Findings by topic

| Topic | Result | Register |
|---|---|---|
| Message and packet definitions | 437 packet layouts and 269 message layouts, counted for each version, agree with the reference | S16-008, S16-009 |
| Variable lengths and bit offsets | No difference in 1,077 examples and 60,880 probes, apart from the packet of S16-009 | |
| System version | 1.0 to 3.0 agree. For radio the caller must pass the effective version of the session | S16-007, S16-012, S16-018 |
| Mandatory and conditional fields | All conditions agree. A missing mandatory packet is always reported. Order, combination and identity rules are not checked | S16-002 to S16-005 |
| Invalid and unsupported input | One spare value is accepted. No probe caused an exception | S16-001, S16-011, S16-021 |
| Duplicate identifiers | 11 ids occur twice, with equal content. No id has two contents | S16-014, S16-015 |
| Official and laboratory examples | The labels are right for the rows, but the octets of the official examples were assembled here, and 107 values were inserted | S16-016, S16-017, S16-019, S16-023 |
| Semantics and units | Values and units agree. One label is missing; one label is not printed in the documents | S16-006, S16-010, S16-022 |
| Comparison in the application | Only the verdict | S16-013, S16-014, S16-020 |

The two decoder defects are S16-001 and S16-010. Neither is visible in the application today: no packaged example has the value of S16-001 in a version from 2.0, and S16-010 has the expected verdict.

## Corrections proposed first

1. S16-013 and S16-014: compare fields and use stable identities. Without this, later corrections cannot be verified in the application.
2. S16-001: one spare value in `variables_v360.json`.
3. S16-012: describe `system_version` as the effective version.
4. S16-007: an INFO issue where a result rests on edition 2.3.0 only.
5. S16-015 and S16-016: one entry for each occurrence, with an expectation or the mark "open".

## Proposed entries for the project register

`docs/00-foundation/discrepancies.md` is outside the area of this session. No DISC number is assigned here.

| Entry | Proposal |
|---|---|
| DISC-47 | Correct the column for v3.6.0: 6.5.1.5.16 says that the section for packet 76 "shall not apply". The entry says only that 6.5.1.5 does not list it |
| DISC-48 | Add that the optional packets of messages 33 and 37 also follow v2.3.0 (S16-008) |
| DISC-52 | Add the rule of v4.0.0, 6.5.2.3.3 to 6.5.2.3.6: a centre of version 2.2 or 2.3 uses the older layouts with an older train. It explains `Subset-076-6-3_3050600_01_v400_SV21#37.3` |
| New | NID_OPERATIONAL, digits A to E: "Not Used" in v2.3.0, "Spare" in v3.6.0 (S16-011) |
| New | NID_MN 901999 for X = 1: only in v4.0.0 (S16-010) |
| Catalogue | `reviewed_clauses` of SUBSET-026-V360 and SUBSET-026-V400 should name 3.16.1.1.1, which this audit read |

## Coverage

| Version | Packets defined | In published examples | Messages defined | In published examples | Variables defined | In published examples |
|---|---:|---:|---:|---:|---:|---:|
| 1.0 | 56 | 46 | 36 | 36 | 200 | 174 |
| 1.1 | 56 | 24 | 36 | 3 | 200 | 121 |
| 2.0 | 63 | 30 | 37 | 21 | 226 | 126 |
| 2.1 | 64 | 63 | 37 | 37 | 226 | 226 |
| 2.2 | 63 | 62 | 37 | 37 | 226 | 225 |
| 2.3 | 68 | 4 | 43 | 0 | 236 | 25 |
| 3.0 | 67 | 65 | 43 | 43 | 237 | 237 |

Version 2.3 has almost no published example in the packaged files: four packets and no radio message. For it the audit rests on the reference and the probes. The probes cover every packet, message and variable of every version.

Three packets have no published example in any version: 31 and 245 from the track, 44 from the train.

## Commands and results

Python 3.12 or later on Linux, commit as above.

| Command | Result |
|---|---|
| `python3 -m pytest -q research/s16/tests` | 100 passed, 3 expected failures, 18 s |
| `python3 -m pytest -q` | 3,457 passed, 13 skipped, 3 expected failures, 104 s. Skipped: 9 need scipy and matplotlib, 3 need the complete collections of SUBSET-076-6-3, 1 needs PySide6. None of these is installed here, so the user interface was not tested |
| `python3 tools/validate_repo.py` | no problems found |
| `python3 simulations/run_all.py --check` | results match |
| `PYTHONPATH=research/s16 python3 -m s16audit data --check` | generated files are current; 60,880 probes, 7 known differences |
| `python3 research/s16/tools/extract_srs.py --v360 … --v400 …` | 170 packet tables compared, 0 differences. Needs the PDF files, which are not in the repository |

The 7 known differences of the probes are S16-001 (5 versions) and S16-010 (2 versions).

The 3 expected failures (`xfail`) are S16-001 for two versions and S16-010. They are strict: when the decoder is corrected, the tests fail and ask for the mark to be removed.

## Assumptions

- The PDF files of v3.6.0 and v4.0.0 and the Word file of v2.3.0 are the published editions. They were fetched from the publisher in this session. Change requests issued later were not considered.
- For X = 1 the reference uses chapter 6 of v3.6.0. Where only v2.3.0 defines an element, both readings count as admissible.
- The declared version of a radio example is taken as given by the packaged file.

## Residual risks

- A misreading of a document that the decoder and the reference share remains hidden. See [methodology](methodology.md#independence).
- No published octets exist for these messages. The assembly of octets from rows was checked by a second program, not by an external source.
- 33 examples have an open verdict. A supplier may treat them differently.
- The message tables of chapter 8 were transcribed once and not compared by program.
- The stored run in `data/report.json` is a baseline for changes. It must not be read as expected results.
- S14, S15 and S17 work in parallel. Line numbers of the desktop application refer to the base commit.
