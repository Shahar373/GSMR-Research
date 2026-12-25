# Cross-session reconciliation

Three research sessions worked on related subjects without a common starting point. This report compares their evidence. The other branches were only read; nothing in them was changed.

| Session | Branch and commit | Subject | Shares history with this branch? |
|---|---|---|---|
| S1 | `research/phase-0-2-foundation`, `a29468d` | Foundation, architecture, radio | This is its successor |
| S3 | `research/protocol-data-architecture`, `8dd6a33` | Protocol and data architecture | No, own root commit |
| S4 | `research/israel-railways-funkwerk`, `8291434`, and its copy rebased on S1, `integration/s4-israel-railways`, `1b3e8de` | Israel Railways and Funkwerk | The copy does |

No branch of a session "S2" existed at that time; see the [last section](#later-changes-in-other-branches). The conflicts are listed in [cross-session conflicts](../../research/questions/cross-session-conflicts.md), and the sources of S1 and S3 in the [source map](../../standards/cross-session-source-map.csv).

## Method

Agreement between sessions is not evidence: two sessions can copy the same mistake. So each claim that mattered was checked against the original document, downloaded again by S1 from the publisher.

- **Sources:** all 187 sources of S3 and 97 of S4 were compared with the S1 catalogue by document number, edition and SHA-256.
- **Claims:** 19 statements of S3 (18 of its 202 register entries and one sentence without an identifier) and 7 of S4 were read against the primary text. They were chosen because they touch an open question, a disagreement or a requirement word. The other 184 register entries of S3 and 92 of S4 were **not** checked.

## Main results

1. **SUBSET-093 v4.0.0 exists and S3 was right.** S1 had recorded it as unobtainable. That was an insufficient search, and it had consequences: four chapters used superseded figures.
2. **S1 lacked 13 baseline editions** that EN 301 515 cites. S3 had them. They have been downloaded again and their hashes agree.
3. **S3 often cites editions that are not the GSM-R baseline**, mostly Release 4. In most cases checked this makes no difference. In two it does (CONF-01 and CONF-02).
4. **S1 and S3 do not contradict each other on any safety or interoperability requirement that was checked**, apart from the points below that come from EIRENE itself.
5. S4 shares two sources with S1, the EIRENE specifications, and uses them correctly in the clauses checked.

## SUBSET-093 v4.0.0, verified independently

| Point | Result |
|---|---|
| Provenance | [ERA web site](https://www.era.europa.eu/system/files/2022-11/index37_reserved_document_informative_specifications.pdf), downloaded by S1 on 2026-12-25 |
| Identity | SHA-256 `42af978a30b9bfb50816d3e1d72a940e8143c43e425a03c738601ffebcc6b61b`, equal to the hash recorded by S3 |
| Version and date | 4.0.0, 4 March 2022, UNISIG, 49 pages |
| Legal status | ERA lists it in the Application Guide (index 37), not in the mandatory list of Appendix A. **Informative in law**, although it is written with "shall" |
| Editions it builds on | EIRENE FRS 8.0.0 and SRS 16.0.0, SUBSET-037 v3.2.0. Each now has a successor |
| PDA-DAT-017: BS25 required | **Confirmed**, clause 6.2.1.1: "The BS25 transparent bearer service shall be used" |
| PDA-DAT-013: packet mode optional on the network side | **Confirmed**, with a precision: the words stand in a note to clause 5.2.1.2 |
| PDA-DAT-012: 28 octets against 30 | **Confirmed**: clause 6.6.4.2 and Table 1 differ ([DISC-25](discrepancies.md)) |
| PDA-DAT-015, -016 | **Confirmed** in the clauses 6.6.5.4 and 6.6.6.2, not only in the summary table |

Consequences for S1:

- **RQ-7-01 is answered**: 4.8 kbit/s transparent only. **DISC-07 is resolved.**
- **RQ-7-02 is answered** for the limits of both modes.
- Transmission interference and error-free period no longer exist as requirements. The movement authority transmission violation rate replaces them. The conclusion that 2 km cells at 350 km/h reach the limit is **withdrawn**.
- UIC O-2475 v4.0.0, found on the same site and not held by S3, accepts a line at 99.9 % although the requirement rests on 99.995 % ([DISC-28](discrepancies.md)). Neither session had seen this.

All changes are in the [correction log](correction-log.md).

## Sources

Rows of the source map. Sources that only S4 uses are not listed in it.

| Relation | Rows | Meaning |
|---|---|---|
| `IDENTICAL_FILE` | 100 | Same hash. 15 of them were added to S1 because of this comparison |
| `DIFFERENT_EDITION` | 45 | Same document, other edition |
| `ONLY_S1` | 100 | Not used by S3 |
| `ONLY_S3` | 39 | Not held by S1 |
| `OBTAINED_AFTER_S3` | 1 | SUBSET-093 v4.0.0 |
| `OBTAINED_BY_S1` | 1 | MORANE F12T6003, which S3 lists as not obtained |
| `WEB_PAGE` | 1 | No file to compare |

No case was found in which the same address had delivered two different files.

**Useful documents that only S3 holds** and that later phases may need: the Release 98 texts 04.07, 04.08, 04.10 and 04.11, SUBSET-026-2, -038, -041 and -137 at v4.0.0, UIC O-3001-2 and the ITU-T Q.920 series. They are not in the S1 catalogue, because S1 did not read them.

**Editions.** EN 301 515 names exact Release 1999 editions. S3 uses Release 4 for 23.002, 23.003, 24.008, 24.067, 24.080, 24.087, 29.002, 43.068, 44.018, 45.002 and others. S3 states this openly and compared 87 phrases with the older texts. A citation from those documents may be used here only after the baseline edition has been checked.

## Claims checked

| S3 claim | Result | Note |
|---|---|---|
| PDA-LCH-011: without an NCH, mobiles assume that group calls are not available | **Not baseline** | CONF-01 |
| PDA-LCH-012: SI 1 is needed only with hopping or with an NCH | Confirmed | Also in the baseline [TS-100908, 6.3.1.3] |
| PDA-LCH-014 | Confirmed | [TS-103169, 4] |
| PDA-SI-008: SI 10bis is new, no sign of it in the baseline | **Incomplete** | CONF-02 |
| PDA-REL-010: ciphering of group calls is not in the baseline text | **Too strong** | CONF-03 |
| PDA-ASC-004: uplink within 300 ms | Confirmed | Same words in the baseline [TS-100925, 4] |
| PDA-ASC-007: length of the group ID | Confirmed, question answered | CONF-05 |
| PDA-ASC-008: uplink reply and notification response are not used for interoperable functions | Confirmed | [EIRENE-SRS, 2.7.3] |
| PDA-RWY-004: shunting mode | Confirmed as a real conflict | [DISC-22](discrepancies.md); S1 had missed it |
| PDA-RWY-029: VBS for network and terminal | Confirmed | Same as DISC-05 |
| PDA-DAT-001, -003, -012, -013, -015, -016, -017 | Confirmed | For -003 see [DISC-27](discrepancies.md) |
| PDA-FRM-012: on-board change from GSM-R to FRMCS | Confirmed | [TS-10376503, 7.1.4.1]. Partly answers RQ-7-06 |
| Document 08, "a late message can be worse than a lost one" | **Needs review** | CONF-04 |

| S4 claim | Result |
|---|---|
| STD-E003, STD-E004, STD-E006, STD-E007, STD-E008, STD-E010 | Confirmed in the EIRENE text. STD-E004 rests on a clause of class I, STD-E008 covers two functions: multi-driver communication (MI) and shunting, whose support is optional in the FRS |
| FW-E014, "at least two radio subsystems" | A manufacturer's statement. Consistent with [EIRENE-SRS, 16.2.1], but not evidence for it |

## Open questions answered by another session

| Question | Answered by | Accepted? |
|---|---|---|
| RQ-7-01, RQ-7-02, DISC-07 (S1) | S3 | Yes, after independent reading |
| RQ-7-06 (S1) | S3 | In part: only the direction from GSM-R to FRMCS |
| S3 question 11: when did longer group identities come in? | S1, change request register | Release 7: CR 43.068-0105 and -0116, both optional for GSM-R |
| S3 question 2: 28 or 30 octets? | S1 | Position: 28; UIC O-2475 v4.0.0 uses 28 as well |

## Not reconciled

- 184 statements of S3 and 92 of S4 were not checked. They keep the status that their session gave them and are not cited in this branch.
- S3's fictional laboratory was not reviewed.
- The evidence classes of S3 have the same names as here, but S3 has no equivalent of the review level. "VERIFIED_PRIMARY" in S3 may refer to a non-baseline edition.

## Handoff to the other sessions

Requests, for their owners to decide. This branch did not touch their files.

| To | Request | Reference |
|---|---|---|
| S3 | Add the release limit to PDA-LCH-011 | CONF-01 |
| S3 | Correct "No sign of it in the baseline" for SI 10bis | CONF-02 |
| S3 | Narrow PDA-REL-010 and separate the option from its security mechanism | CONF-03 |
| S3 | Rephrase the reason for the transparent bearer | CONF-04 |
| S3 | Close open question 11 | CONF-05 |
| S3 | Record that MORANE F12T6003 is available, and UIC O-2475 v4.0.0 | Source map |
| S4 | None. Mark STD-E004 as resting on an informative clause, if that is not yet visible | |
| Integration | Keep catalogue IDs of S1 for shared sources and use the source map to translate | Source map |

## Later changes in other branches

Seen on 2026-12-25, after the comparison above. Read only.

| Branch | Commit | What is new | Examined here? |
|---|---|---|---|
| `integration/s2-rf-dsp-laboratory` | `ff8b719` | A radio and DSP laboratory, 170 files | **No** |
| `integration/s3-protocol-data` | `1c3cf45` | S3 rebased on S1, 32 more register entries and its own reconciliation with S1 | Its reconciliation page was read |
| `integration/s4-israel-railways` | `ae72b6e` | Two more commits on Funkwerk equipment | No |

**S3 reached the same results without knowing this report.** Its page agrees on the identity, date, hash and informative status of SUBSET-093 v4.0.0, on 28 octets with a contradiction inside the document, on the disagreement about shunting mode, and on the 2 km cell argument, which no longer holds. Both used the same documents, so this confirms the reading and not the facts behind it.

| Point | State |
|---|---|
| UIC O-2875 is public | S3 was right. Verified here: v2.0.0, 22 November 2017, 46 pages, same SHA-256 (COR-54) |
| CONF-04, reason for the transparent bearer | S3 has corrected its text |
| CONF-01, CONF-02, CONF-03 and S3 question 11 (length of group IDs) | Unchanged at `1c3cf45`; the requests above stand |
| SUBSET-037-1 calculates with a set-up time of 8.5 s "from Subset-093", which now says 10 s | Reported by S3, **not verified here**; for Phase 7 |
| FRMCS SRS 2.1.0 describes the change between FRMCS and GSM-R | Reported by S3, **not verified here**; bears on RQ-7-06 |

**Effect of a merge.** None of the three branches changes a file that this branch changes, and Git reports no conflict. The *content* can still disagree: all three start from `a29468d` and may quote statements that were corrected here, above all COR-18 (EuroRadio) and COR-20 (shadow margin). A check against the [correction log](correction-log.md) is needed at integration.
