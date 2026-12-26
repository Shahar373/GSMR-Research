# Second independent review

Date: 2026-12-25. Scope: claims that the [first review](critical-review.md) had not sampled, and all text added since. The reviewers were AI agents. **No human expert has reviewed this repository.**

## Method

Three reviewers worked separately, each with the texts and the sources but without the authors' view of what might be wrong. They were told that a citation which points to an existing clause proves nothing: for each statement they had to read the clause and compare content, edition, condition, requirement class and unit. Derived numbers were calculated a second time with different code. The findings were then checked against the sources before any text was changed.

| Reviewer | Area | Statements checked | Findings |
|---|---|---|---|
| A | Architecture, foundation documents, comparison matrix, Hebrew overview | About 140 | 32 |
| B | Radio chapters, models, tests, findings, hypotheses | About 115 | 20 and 4 minor points |
| C | Phase 3, change request register, reconciliation, corrections, ETCS figures | About 205, and all 76 listed change requests | 16 |

| Severity | A | B | C | Total |
|---|---|---|---|---|
| Wrong | 6 | 3 | 3 | **12** |
| Misleading: true in part, but a reader would draw a wrong conclusion | 11 | 5 | 5 | **21** |
| Imprecise: a condition, class, clause or detail is missing | 13 | 8 | 7 | **28** |
| Unsupported | 2 | 4 | 1 | **7** |

Two findings were made by two reviewers. All were accepted. One, about unlisted change requests (C), was accepted for two of its three examples; the third could not be confirmed in the change history. The corrections are COR-18 to COR-53 in the [correction log](correction-log.md); outdated counts were corrected without an entry.

## What matters most

**1. Protection against late or lost data was credited to the wrong layer (COR-18).** Several documents said that EuroRadio detects delay, loss and corruption. Its specification says that protection against delay, wrong order, deletion and replay "shall be provided by the application, if required" [SUBSET-037-2, Annex A]. The conclusion that GSM-R mainly affects availability remains for ETCS. The reasoning was wrong, and it would have misled Phase 8.

**2. A sentence about ETCS was applied to GSM-R as a whole (COR-19).** For the railway emergency call no layer above the network protects the user. Its availability is a safety matter.

**3. The usual shadow margin does not meet the coverage requirement (COR-20).** EIRENE asks for 95 % in *each* 100 m. The formula used gives 95 % on average. In the synthetic model, 16 to 28 % of the intervals then fail.

**4. A baseline obligation of the listener had been overlooked (COR-51).** A mobile in a group call must have read the basic data of a neighbour cell *before* it moves there.

**5. Tests looked stronger than they were (COR-47).** The encoder tests compared lengths, so a wrong polynomial passed. The code itself was right. Now a second implementation checks it, and eight deliberate errors in a copy of the code are all detected.

## Kinds of error

| Kind | Examples | Remedy |
|---|---|---|
| Condition omitted | "Adjacent cells only"; "cab radio and EDOR only"; "Release 4 core" | Read the whole clause and the table notes; write the condition into the requirement |
| Stronger than the source | "Continuity", "costs", "by design" | Keep the verb of the source |
| Clause right, reason invented | "The seconds go here"; walking pace | Mark the reason `DERIVED` and calculate it |
| Two texts of our own disagree | Hebrew overview, diagrams, counts | Update them in the same step; counts are now compared by a test |
| Test repeats the code | Encoders, combination xxi | A second implementation, and deliberate errors |

## Rate of error

The first review found ten substantive errors in about 80 clauses. This one found 12 wrong and 21 misleading statements in about 460, roughly 7 %. The two rates are not strictly comparable, since the samples were not random and severity is a judgement. **Statements that no review has reached should be expected to contain errors at a similar rate.**

## Not checked

- Change requests to other documents that may alter cited clauses of the 05 series. TS 102 281 shows none for 05.02.
- Line by line comparison of listed changes that edit the same clause, for example 43.068-0082 and -0150.
- The viaduct papers behind the "15 and 20 dB" quotation. They were not obtained.
- How a train reacts to a lost connection (SUBSET-026), and EN 50159 itself. Neither was available here.
- Cells marked † in the comparison matrix: general knowledge, no source.
- UIC programme figures have no second source. The page was read again on 2026-12-25 and still states them.
- 184 of 202 statements of session S3 and 92 of 99 of session S4.
