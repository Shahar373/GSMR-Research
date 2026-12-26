# Methodology

## Question

Does the decoder read each field as the documents define it, and would a comparison notice if it stopped doing so?

## Independence

The expected result of an example is computed by `s16audit/oracle.py` from `reference/`. The oracle does not import the decoder, and a test runs it in a process where the decoder cannot be imported.

| Part of the reference | Origin | Check |
|---|---|---|
| Packet and message layouts, `definitions.txt` | Written by hand from the tables of chapters 6, 7 and 8 | `tools/extract_srs.py` reads the packet tables of the PDF files again: 170 tables compared, no difference. In 3 tables the row with the media could not be read. Message tables were not compared by program |
| Variables, `extracted-variables.json` | Extracted by program from chapters 6 and 7 of v3.6.0 and v4.0.0 | Corrections for tables that the program cannot read are in `additions.json`, each with a reason |
| Elements of X = 1 that only v2.3.0 defines | Written by hand from v2.3.0 | Read once |
| Rules | 28 rules with clause and admissible verdicts, `coverage-rules.csv` | Hand-made cases in `tests/test_s16_oracle.py` |

Limits of this independence:

- The audit and the decoder were both made with AI agents in this project. A misreading that both share is not found. No second person has read the reference.
- The author of the audit had read the decoder. The layouts were transcribed from the documents, not from its tables.
- The reference had four faults of its own. Disagreements with the decoder exposed them, and they were corrected after reading the clause again: the version inside message 32 was judged as the version of the message; packet 3 was allowed in message 159 for 2.2 and 2.3; two warnings were missing. No expected value was changed to match the decoder without a clause.
- The labels of listed values are compared by words. For 247 pairs the words differ, for instance "FS" and "Full Supervision". These pairs are in `label-synonyms.json`. One reviewer, an AI agent, judged them.

## Expected verdict

`verdicts` is a set. [SUBSET-026-V400, 3.16.1.1.1] requires that a spare value makes a message not compliant and leaves further checks to the supplier. So a rule falls in one of two groups:

- The documents decide. A spare value, a wrong length, a missing mandatory packet: REJECTED. A version that must be ignored: UNSUPPORTED.
- The documents leave the reaction open. Both verdicts are admissible, and the audit records whether the decoder reports the broken rule.

33 examples have an open verdict. They are marked as open, not as passed.

`certain_to` is the last bit up to which the fields are determined. After a wrong length or an undefined packet the position of the next element is a matter of interpretation, so nothing is asserted there.

## Two sources for the published examples

SUBSET-076-6-3 prints name, length and value of each field. It prints no octets, no offsets, no units and no verdict. The audit therefore compares three things:

1. Rows against reference: do the published names, lengths and values fit the layout? This does not involve the decoder.
2. Octets against rows: were the octets assembled from the rows? True for all examples.
3. Decoder against reference: verdict, structure, raw values, values with units, labels, validity.

Laboratory examples have no published source. Their recorded values are compared with the reference as well.

## Probes

The probes are synthetic. They are built from the reference with fixed seeds.

| Family | Content | Number |
|---|---|---:|
| value | Every variable in every version: all values of fields up to 7 bits, otherwise limits, special and spare values and neighbours | 35,893 |
| structure | Every packet and message with each branch, wrong lengths, missing, repeated, foreign and misplaced packets | 22,866 |
| damage | One flipped bit, or the end cut off | 3,000 |
| rule | Identities, combinations, senders, acknowledgement | 121 |

## Does the audit find faults?

`tests/test_s16_compare.py` changes one field of a result. `tests/test_s16_sensitivity.py` changes definitions inside the decoder, in memory only: step, unit, sign, label. The verdict stays the same in each of these cases, and the comparison names the field.

## Not examined

- Test case texts of SUBSET-076. The class DELIBERATE_INVALID_TEST in `official-differences.json` was not verified again.
- Chapters 4 and 5, and the parts of chapters 3 and 6 that describe behaviour rather than data.
- Consistency within a balise group [SUBSET-026-V360, 3.16.2], EuroRadio, telegram coding, and packet 44 content.
- Hebrew labels.
