# Source quality assessment

## Scale

| Grade | Meaning | Use |
|---|---|---|
| A | Issued by the body responsible for the subject, versioned, retrieved from its own site | Can support `VERIFIED_PRIMARY` |
| B | Reviewed research, or an official descriptive (non-normative) document | Can support `VERIFIED_SECONDARY` and models |
| C | Expert opinion, talk, web page, press material | Starting point and context only |
| D | Search snippet or citation in another document | Never supports a claim by itself |

## Assessment

| Source | Grade | Strengths | Weaknesses to keep in mind |
|---|---|---|---|
| 3GPP/ETSI GSM Release 1999 | A | Normative, precise, free, stable | Test cases and vendor choices are elsewhere; a few editorial slips ([DISC-13](discrepancies.md)) |
| 3GPP Release 19 (4x series) | A | Current text with ER-GSM | **Not** the GSM-R baseline |
| ETSI TC RT documents | A | Settle GSM-R options | Mix of requirements and tutorial text |
| EIRENE FRS and SRS | A | The authority on railway functions; clause-by-clause classification | Many MI, M, O, I classes that change meaning; parts are national choices |
| MORANE documents | A | Railway interface detail | Old, revised unevenly; mostly only retrieved so far |
| UNISIG SUBSETs | A | The authority on ETCS communication | SUBSET-093 v4.0.0 gives the transfer delay block as 28 octets in one clause and 30 in another |
| CEPT/ECC decisions and reports | A | The authority on European spectrum designation | National implementation varies |
| ITU-R M.2418, M.2442-1 | B | World overview from administrations | Descriptive; quality of country entries varies |
| 3GPP TR 45.050, GSM 03.30 | B | Explain why the numbers are what they are | Informative; models with stated limits |
| ERA leaflet and web pages | B/C | Official position on interference and versions | Summaries without measurement data |
| UIC FRMCS page | C | Deployment figures and plans | Promotional; figures without method |
| He et al. 2013, Zhou et al. 2014 | B | Real railway channel measurements | Particular lines, antennas and bands; one is at 2.35 GHz |
| Welte, OsmoDevCall 2021 | C | Clear overview by an experienced implementer | Slides only were reviewed; dates from 2021; simplifications listed in the [cross-check](../references/welte-episode-11-cross-check.md) |

## How independent are the sources?

Less than the count suggests. EIRENE, the ETSI RT documents and the MORANE documents were written by overlapping groups of railways and suppliers. Agreement between them shows consistency of the specification, not that networks behave that way. The independent evidence in this repository is limited to the channel measurement papers and the recalculated mathematics.

## Rules that follow

- A claim about *behaviour in the field* cannot be `VERIFIED_PRIMARY` from a specification. The specification only shows what is required.
- Grade C and D sources never settle a disagreement with grade A.
- A figure from a superseded version is labelled as such wherever it is used.
