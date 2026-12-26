# Integration contract for S14

Status: proposal. This session changed nothing in `apps/` or `decoder/`.

## What S14 gets

Pure functions without Qt, without files other than the packaged ones, and without network access.

| Function | Input | Output |
|---|---|---|
| `identity.content_id(container, session_version, bit_length, data)` | One example | Content id, or `ValueError` |
| `identity.occurrence_id(entry)` | Entry | Occurrence id |
| `oracle.effective_version(session, onboard)` | Two versions with X.Y | Version to pass to the decoder |
| `oracle.expect(data, container, bit_length, system_version)` | Octets | Admissible verdicts, fields, broken rules |
| `compare.from_observation(result)` | Object with `verdict`, `leaves`, `issues` | Reading |
| `compare.compare(expected, actual, issues=False)` | Two readings | Outcome and all differences |
| `compare.digests(reading)` | Reading | Three digests |
| `report.compare_reports(old, new)` | Two reports | Changes |

`adapter.observe` shows how a `DecodeResult` becomes an observation. A run over all 1,077 examples, with expectation, decoding and comparison, took 0.7 s on the machine of this session. This is one measurement, not a guarantee.

## Obligations of S14

1. **Do not show MATCH for an equal verdict alone.** Show the outcome. Suggested text: "identical", "same verdict, different fields", "same verdict, different issues", "different verdict", "no expectation".
2. **Tell two comparisons apart.** Against an earlier run: "has it changed?" Against the reference: "is it right?" Never call the first one conformance.
3. **Show open verdicts as open.** If `verdicts` has two members, neither value is a pass or a failure.
4. **Identify fixtures by `content_id` and `occurrence_id`.** `sample` may stay as a column for display.
5. **Do not store decoder output as an expected result.** A stored run is a baseline.
6. **Pass the effective version for radio.** The version of message 32 alone is not enough (S16-012).
7. **Say where the data comes from.** "Published rows, octets assembled in this project", with a mark on the values listed in `values_not_published`.

## Schedule and event file

New columns. A reader must accept files without them and show "no field comparison" in that case.

| Column | Content |
|---|---|
| `content_id` | Scheme `fx1` |
| `occurrence_id` | Scheme `fx1` |
| `structure`, `raw`, `semantics` | Digests of the run |
| `issues` | Issue codes, sorted, separated by `;` |

When the columns are present:

| Situation | Behaviour |
|---|---|
| No packaged entry with the occurrence id | Error for this row: unknown fixture |
| Entry found, other content id | "Input changed". Do not compare the results |
| `sample` points to another entry | Ignore `sample` |
| Several entries with the same occurrence and content | Use the one with a recorded expectation |
| Unknown identity scheme | Error for the file |

`comparison` in the event file becomes the outcome. Today's MATCH and CHANGED must not be reused with another meaning.

## Where the code should live

A program must not import from `research/`. After review, move `identity.py` and `compare.py` to the decoder package or to the core of the application, together with their tests. The oracle and the reference can stay here: the application needs only their result, the columns `expected_verdicts` and `rules` of `data/inventory.csv`.

`compare.py` reads `reference/label-synonyms.json` for the comparison with the reference. For the comparison of two runs it is not needed.

## Acceptance tests

S14 is integrated when these cases are visible in the application:

| Case | Expected |
|---|---|
| Any fault of `tests/test_s16_compare.py`, for example a unit changed from km/h to m/s | Same verdict, different fields |
| Schedule written before a fixture file is added | Every row still finds its fixture |
| `Subset-076-6-3_5170200_03_v400_SV21#66.6` against the reference | Same verdict, different fields; the packet is named |
| An example with an open verdict | Shown as open |
| One octet of a fixture changed | Input changed |
| Old schedule without the new columns | Works, with the note that fields were not compared |

## Changes of the decoder

`tests/test_s16_inventory.py::test_run_equals_the_stored_run` fails when the decoder gives other fields. That is its purpose. Read the changes with `compare`, check them against the documents, then run `python3 -m s16audit data` and commit the new baseline. When S16-001 or S16-010 is corrected, the strict `xfail` tests fail too: remove the marks and close the items.
