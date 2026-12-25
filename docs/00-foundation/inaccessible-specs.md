# Inaccessible and unverified documents

Nothing below was read. Statements that would need these documents are marked open, not filled in from memory.

## Documents not obtained

| Document | Why not | Effect on the research |
|---|---|---|
| SUBSET-093 v4.0.0 | Seen in a version listing; no working download found | **High.** Circuit-switched QoS figures come from v2.3.0, and there are no packet-mode QoS figures here |
| UIC O-2475 v4.0.0 (QoS tests, CS and PS) | Seen in a listing; v3.0 was retrieved | High for test methods |
| UIC O-8664 (GPRS/EGPRS for ETCS guideline) | Known from the SRS appendix | High for packet-mode dimensioning |
| UIC O-8350 (interconnection and roaming) | Download gave an error page | High: the roaming chapter describes requirements, not interface detail |
| UIC O-8300 (border functionality) | Known from the SRS appendix | High for border crossing |
| UIC O-2875 (EIRENE QoS tests) | Known from the SRS appendix | Medium: the call set-up test method is unknown |
| UIC O-8736 (radio environment report), ECC Report 229 | Known from the SRS appendix | Medium for interference practice |
| MORANE F12T7003 (mobile terminal interface) | Known from the SRS appendix | Low for Phases 1 and 2 |
| EEIG 04E117 | Not found | Medium: the origin of the SUBSET-093 figures cannot be checked |
| Regulation (EU) 2023/1695; Decision (EU) 2021/1730 | EUR-Lex answered with a script challenge | Medium: legal force is taken from ERA and CEPT documents |
| EN 50159 | Commercial standard, not bought | Medium for Phase 8 |
| SUBSET-148 (ATO) | Not retrieved | Low |
| TS 123 236 (RANflex), TS 103 368 | Not retrieved; probably available | Low; retrieve when needed |
| TS 151 010-1 (mobile conformance tests) | Not retrieved; large | Needed in Phase 10 |
| CEPT T/R 25-09 | Not retrieved | Low; historical, reported by TR 45.050 |
| EIRENE FRS 8.0.0, SRS 16.0.0 | Not retrieved | Low; superseded |
| Welte talk, recording | Audio not reviewed | Low; the slides were read, spoken remarks are not covered |

## Access conditions observed on 2026-12-25

- ETSI, CEPT/ECC and ITU-R documents were free and reachable.
- The ERA site served EIRENE, MORANE, SUBSET and FRMCS v1 files, but answered rapid requests with error pages. The [fetch tool](../../tools/fetch_standards.py) therefore pauses between requests.
- The UIC page that Welte's slides give for GSM-R documents no longer works; the current UIC area asks for a sign-in.

## Retrieved but not reviewed

117 documents are at level `RETRIEVED`. They are the working set for Phases 3 to 8. Their content is unverified here, and [the catalogue](../../standards/catalog.json) marks each one.
