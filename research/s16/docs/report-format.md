# Report formats

Two JSON formats. The schemas are in `schemas/`. Text is UTF-8 with LF. A report contains no time and no machine name, so that equal input gives an equal file.

## `s16-conformance-report/1`

`data/report.json` is an example with all 1,077 entries. Each result is one line, so a change of one fixture is a change of one line.

| Member | Content |
|---|---|
| `schema`, `identity_scheme` | Exact strings. Refuse other values |
| `subject` | Name of the decoder, base commit, SHA-256 over its source and data files |
| `reference`, `inputs` | SHA-256 of each file of the reference and of the fixtures |
| `summary` | Counts, derived from `results` |
| `results` | One object for each entry |

A result:

| Member | Content | Origin |
|---|---|---|
| `entry`, `content_id`, `occurrence_id` | [Identity](fixture-identity.md) | File |
| `evidence` | PUBLISHED_ROWS or LABORATORY | File |
| `container`, `declared_version` | As stated in the file | File |
| `applied_version` | Version whose layouts apply; null if none | Reference |
| `expected.verdicts` | All admissible verdicts. More than one: open | Reference |
| `expected.rules` | Broken rules, see `data/coverage-rules.csv` | Reference |
| `expected.certain_to` | Fields are determined up to this bit | Reference |
| `published` | Whether the rows fit the layout; first difference; number of values that nobody published | File and reference |
| `recorded` | The expectation in the file, if there is one, checked against the reference | File and reference |
| `observed` | Verdict, issue codes and three digests | **Decoder under test** |
| `outcome` | Comparison of expected and observed | Both |
| `differences` | Every difference: level, path, aspect, expected, actual | Both |
| `unreported_rules` | Broken rules that no issue mentions | Both |
| `class` | One of five classes, see the [audit report](audit-report.md) | Both |

`observed` is never an expectation. Only `expected` and `recorded` are.

### Outcome

| Outcome | Meaning |
|---|---|
| IDENTICAL | Verdict and all determined fields agree |
| SAME_VERDICT_DIFFERENT_ISSUES | Only between two runs: other issue codes |
| SAME_VERDICT_DIFFERENT_FIELDS | The verdict agrees, at least one field does not |
| DIFFERENT_VERDICT | The verdict is not admissible |

### Levels and digests

| Level | Aspects | Digest covers |
|---|---|---|
| structure | missing, unexpected, offset, bits | path, kind, offset, bits |
| raw | raw | path, offset, bits, raw value |
| semantics | value, unit, valid, label | path, raw, value, unit, validity, label |

A digest is the first 16 digits of a SHA-256. It says that something changed and at which level. `python3 -m s16audit explain <id>` shows the fields.

A path names the packet, the variable and the index of a repetition: `p2/D_LINK[1]`. `header` is the fixed part, `p1` the first packet. Paths contain no positions, so a shifted field appears as shifted and not as another field.

### What is not compared

- The value of a listed value, for instance 32767 = "unknown": the documents print a text, so the text is compared.
- Remarks of the decoder on a number.
- Hebrew text and the wording of issues.
- Fields after `certain_to`.

## `s16-run-comparison/1`

Output of `python3 -m s16audit compare OLD NEW`. The results are joined by occurrence id. The exit status is 1 if anything changed.

| Change | Meaning |
|---|---|
| ADDED, REMOVED | The occurrence is in one run only |
| INPUT_CHANGED | Same occurrence, other content. Results are not compared |
| DIFFERENT_VERDICT, SAME_VERDICT_DIFFERENT_FIELDS, SAME_VERDICT_DIFFERENT_ISSUES | The decoder behaves differently; `levels` names where |
| EXPECTATION_CHANGED | Same behaviour, other reference |

## Versions

A new optional member needs a new schema file and keeps the number only if old readers can ignore it. The schemas allow no unknown members, so today each addition means `/2`. A changed meaning always does.
