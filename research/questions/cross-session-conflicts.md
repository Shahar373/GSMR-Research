# Cross-session conflicts

Points on which the research sessions differ, or where one session's text needs review. IDs are permanent. Background: [reconciliation report](../../docs/00-foundation/cross-session-reconciliation.md).

`STATUS`: **RESOLVED** the primary text decides; **OPEN** the primary texts disagree or are missing; **REVIEW** the owning session should look at it.

| ID | Subject | Position 1 | Position 2 | What the primary text says | Status |
|---|---|---|---|---|---|
| CONF-01 | What a missing NCH means | S3, PDA-LCH-011: mobiles assume that group calls are not available | S1: no such statement | The sentence is in 43.068 V4.6.0, 4.1, and is **absent** from the baseline 03.68 V8.6.0. The change request that probably introduced it, 03.68-A027, is not listed in TS 102 281. The baseline does say that a mobile that changes cell during a call and finds no NCH leaves group receive mode [TS-100930, 5.2.3] | RESOLVED: not a baseline rule. REVIEW by S3 |
| CONF-02 | SI 10bis and 10ter | S3, release table: "No sign of it in the baseline" | S1: optional, with a railway performance limit | Correct for the generic text. But EIRENE uses it [EIRENE-SRS, 3.3.8 to 3.3.11], and TS 102 281 lists CR 44.018-0685 as an option | RESOLVED for S1. REVIEW by S3 |
| CONF-03 | Encryption of group calls | S3, PDA-REL-010: a later generic feature, not part of the baseline text | S1: a network option | Both are partly right. The baseline offers it as an option [TS-100933, 7.3] and gives the GCR a field for the group key. The detailed mechanism (43.020, Annex F) is later. TS 103 169 does not require it | RESOLVED. REVIEW by S3 |
| CONF-04 | Why the ETCS bearer is transparent | S3, document 08: "a late message can be worse than a lost one" | S1 corrected a similar sentence in its own review | The EuroRadio layer does retransmit, end to end [SUBSET-037-1, 6.3.2]. SUBSET-093 v4.0.0 allows for this: 7 clean seconds after a disturbance [SUBSET-093-V4, 10.6.1.5]. What the transparent bearer gives is a constant delay | REVIEW by S3 |
| CONF-05 | Length of the group ID | S3: 1 to 6 digits in Release 4, 1 to 8 in Release 19, date of change unknown | S1: change request register | CR 43.068-0105 and -0116, Release 7. TS 102 281 lists both as optional. Six digits remain the interoperable limit | RESOLVED |
| CONF-06 | Which data rates ETCS needs | S1, first edition: conflict, v4.0.0 not available | S3, PDA-DAT-017: BS25 | SUBSET-093 v4.0.0, 6.2.1.1 | RESOLVED: S3 was right |
| CONF-07 | Class of shunting mode | S1, first edition: MI | S3, PDA-RWY-004: the EIRENE documents disagree | SRS Table 2-4 says MI, FRS 2.5.2 says O | OPEN: only UIC can settle it ([DISC-22](../../docs/00-foundation/discrepancies.md)) |
| CONF-08 | Editions used for the group call documents | S3: 43.068 V4.6.0, 44.018 V4.23.0 | S1: 03.68 V8.6.0, 04.18 V8.27.0 plus listed changes | EN 301 515 cites the Release 1999 editions. Release 4 contains changes that are listed and some that are not | RESOLVED: Release 1999 plus [listed changes](../../docs/00-foundation/change-request-applicability.md) |
| CONF-09 | System Information 10 | S3: required by TS 103 169 | S1: "required for interoperability", but the Release 1999 text says "optionally sent" | See [DISC-20](../../docs/00-foundation/discrepancies.md) | RESOLVED: required on a GSM-R network |

## Claims that rest on superseded editions

| Where | Edition used | Current edition | Action |
|---|---|---|---|
| S1, ETCS quality of service (four chapters, five requirements) | SUBSET-093 v2.3.0 | v4.0.0 | Corrected, see the [correction log](../../docs/00-foundation/correction-log.md) |
| S1, ETCS test methods | UIC O-2475 v3.0 | v4.0.0 | Read in part; no S1 statement depended on v3.0 |
| SUBSET-093 v4.0.0 itself | EIRENE FRS 8.0.0 and SRS 16.0.0, SUBSET-037 v3.2.0 | 8.1.0, 16.1.0, v4.0.0 | Noted; differences for the bearer were not examined |

## Still to be reviewed independently

- Statements of S3 with requirement words that were not in the sample, above all the Layer 3 and security documents. They matter for Phases 4, 5 and 8.
- S3's comparison of 87 phrases with Release 98 and 99 texts.
- Statements of S4 that rest on manufacturer or press sources.
