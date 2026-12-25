# Which text applies: change requests to GSM 03.68, 04.18 and 03.22

This page answers RQ-F-02 for the documents that Phase 3 depends on: 03.68 (group calls), 04.18 (radio messages) and the group receive part of 03.22 (cell change). The records are in [change-requests.json](../../standards/change-requests.json), the readable list and an index by clause in the [change request table](../../standards/change-request-table.md).

## The rule

A GSM-R network follows the Release 1999 editions that EN 301 515 names, **plus** the change requests that TS 102 281 lists, **unless** EIRENE says otherwise [TS-102281, 4.0]. Items printed in italics are optional and apply only when the option is chosen [TS-102281, 4.1].

So three texts must be kept apart:

| Text | Role |
|---|---|
| 03.68 V8.6.0, 04.18 V8.27.0, 03.22 V8.7.0 | The baseline. Incomplete on its own |
| Baseline plus listed changes | What applies to GSM-R. **No publisher sells this text**; it has to be put together |
| Newest 43.068, 44.018 and 43.022 | Contains further changes that nobody made applicable. Not the GSM-R baseline |

<!-- diagram: applicable-text.mmd -->
```mermaid
flowchart TD
    A["A sentence in a 3GPP text"] --> B{"In the Release 1999 edition<br/>named by EN 301 515?"}
    B -- yes --> C{"Changed by a CR<br/>listed in TS 102 281?"}
    B -- no --> D{"Introduced by a CR<br/>listed in TS 102 281?"}
    C -- no --> E["Applies"]
    C -- yes --> F["The changed wording applies"]
    D -- "yes" --> F
    D -- "yes, in italics" --> G["Applies only if<br/>the option is chosen"]
    D -- no --> H["Not part of GSM-R:<br/>background only"]
    E --> I{"Contradicts EIRENE?"}
    F --> I
    G --> I
    I -- yes --> J["EIRENE prevails"]
    I -- no --> K["Use it"]
```

## Result

| | 03.68 | 04.18 | 03.22 |
|---|---|---|---|
| Change requests listed in TS 102 281 | 54 | 20 | 2 |
| of these, already contained in the baseline edition | 5 | 4 | 0 |
| of these, optional | 6 | 4 | 1 |
| **To be applied to the baseline by the reader** | **43** | **12** | **1** |
| Release 1999 changes inside the baseline, for reference | 11 | 5 | not recorded |
| Approved, not listed, and recorded because later listed changes build on them | 5 (Release 4 only) | none identified, but 5 listed changes edit clauses that the baseline lacks, so such changes exist | 1, correcting the optional one |

Every listed change request was found as approved and incorporated in the change history of a 3GPP edition. For all of them the cover sheet was read, not each changed line.

## What the states mean

| State | Meaning | Evidence |
|---|---|---|
| Listed | Named in TS 102 281, so applicable to GSM-R | TS 102 281, Table 1 |
| Approved | Accepted by the responsible 3GPP or SMG plenary | Change history of the 3GPP document |
| In the baseline | Already in the edition named above, directly or through a Release 1999 twin | Change history of the baseline edition |
| Superseded in part | A later listed change rewrites part of it. Apply both, in order | Cover sheets |
| Not listed | Approved by 3GPP, but not made applicable to GSM-R | Absent from TS 102 281 |
| Text not independently verified | Seen only as a line in a change history | |

## What the listed changes do

| Subject | Changes | Effect |
|---|---|---|
| Late entry | 43.068-0008, -0013 | Periodic notification on the FACCH, so that listeners of another call hear about it; the operator sets a period of 1 to 5 s |
| Paging reorganisation | 43.068-0016 | Announced on the SACCH, not on the FACCH ([DISC-23](discrepancies.md)) |
| Notifications on the paging channel | 44.018-0409 | Already possible in the baseline [TS-101503, 3.3.3.1]; the change removes the need for extended paging and adds the global count of the cell |
| Reduced monitoring of the NCH | 44.018-0032 to -0036 | Support becomes mandatory for the network, which sends the list number and its status. Mobiles that want to save reception effort follow a firm rule |
| System Information 10 | 44.018-0031, 43.022-0001 | The network **shall** give listeners the data of neighbour cells ([DISC-20](discrepancies.md)) |
| Muting | 43.068-0014, -0072, -0131 | The talker's downlink is muted and opened by rules that fit railway operation |
| Talker's channel | 43.068-0142, -0147; 44.018-0316 | Which channel is used for uplink access, and how a talker's dedicated channel is released |
| Dispatchers | 43.068-0007, -0085, -0131, 03.68-A023 | Release by tones, start of a call, silent joining, talker information |
| Call set-up and release | 43.068-0076, -0080, -0081, -0097, -0130 | Conditions for "established", failure cases, repetition |
| Register | 43.068-0114, -0115, -0155 | Contents of the enquiry; separation of static and transient data |

Optional: group identities of 8 digits (43.068-0105, -0116), uplink reply (43.068-0151, 44.018-0683, -0986), signalled muting (43.068-0168), System Information 10bis and 10ter (44.018-0685, 43.022-0024), group ciphering information (44.018-0453), AoIP (43.068-0169), speech before the dedicated channel (43.068-0055).

## Ambiguities

1. **Gaps in the chain.** 23 listed changes edit clauses that the baseline does not have, for example 11.3.7.2 or 9.1.50b. The change that created such a clause is not listed. Whether it applies silently is not stated (RQ-3-07).
2. **Five unlisted changes** of Release 4 (03.68-A027 to -A030, 43.068-0002) sit between the baseline and the listed ones. Later releases have more such cases. From titles and dates, 43.068-0083 (Release 7, uplink requests) and 43.068-0138 (Release 8, talker channel parameter) seem to precede the listed -0142 and -0147; they are not in the register. One of the Release 4 changes probably introduced the rule that mobiles assume no group call service without an NCH.
3. **43.068-0130** is Release 6 in the list and Release 8 in the 3GPP history ([DISC-26](discrepancies.md)).
4. **43.068-0142** is listed without a revision number; the archive holds revision 2.
5. **43.068-0046:** the purpose given in the list does not match the title of the change.
6. **44.018-0442** carries the number 0412 on its cover sheet.
7. **03.68-A022** was implemented wrongly in the baseline, according to 43.068-0014.

## Consequences for this repository

- A statement from 03.68 or 04.18 must be looked up in the [clause index](../../standards/change-request-table.md) before it is used. Phase 3 has done this for each statement about the NCH.
- A statement from a later edition counts only if a listed change introduced it.

## Limits

- Done for 03.68, 04.18 and the group receive part of 03.22 only. Open for 03.69, 04.68, 04.69, 08.08, the MAP documents and 24.008 (RQ-F-07).
- Seventeen older changes to 44.018 are not in the ETSI archive. Their cover sheets come from the 3GPP file server.
- The 3GPP change request database, which TS 102 281 calls authoritative, was not queried; the change histories of the published documents were used.
- TS 102 281 V3.1.1 dates from January 2019. Changes approved later cannot be in it.
