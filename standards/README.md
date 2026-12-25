# Standards data

| File | Content | How it is maintained |
|---|---|---|
| [catalog.json](catalog.json) | Every document the project uses or knows it needs | Edited by hand |
| [requirements.json](requirements.json) | Requirements and other traceable statements | Edited by hand |
| [traceability.csv](traceability.csv) | The same requirements as a table | Generated: `python3 tools/build_traceability.py` |
| [change-requests.json](change-requests.json) | Change requests to 03.68, 04.18 and 03.22 (group receive mode), with their state for GSM-R | Edited by hand |
| [change-request-table.md](change-request-table.md) | The same as a table, with an index by clause | Generated: `python3 tools/build_cr_table.py` |
| [cross-session-source-map.csv](cross-session-source-map.csv) | Which research session uses which edition of which document | Written once for the [reconciliation](../docs/00-foundation/cross-session-reconciliation.md); every catalogue entry must appear |

The documents themselves are not in the repository. `python3 tools/fetch_standards.py ID` downloads one from its official URL into a git-ignored folder and compares its hash with the copy that was reviewed.

## Review levels

The review level is the most important field in the catalogue, because "listed" and "read" are different things.

| `review_level` | Meaning |
|---|---|
| `TARGETED` | The clauses in `reviewed_clauses` were read in the original document. Other clauses were **not** reviewed. No document here was read from cover to cover. |
| `RETRIEVED` | The official file was downloaded; its cover, version and scope were checked. Its technical content must not be cited as verified. |
| `IDENTIFIED` | Known from a reference in another document or from a listing. It was not obtained. |

## Catalogue fields

| Field | Meaning |
|---|---|
| `id` | Key used in citations, for example `[EIRENE-SRS, 3.2.2]` |
| `identifier`, `alternative_identifier` | Official number, and the older or parallel number (GSM 05.05 for TS 100 910) |
| `title`, `organization`, `release`, `version`, `publication_date` | As printed on the document; `null` when it does not state one |
| `status` | `CURRENT`; `BASELINE_FROZEN` (a Release 1999 document that is still the applicable GSM-R baseline); `SUPERSEDED`; `HISTORICAL` |
| `family` | Subject group |
| `scope`, `dependencies`, `gsm_r_applicability` | What it covers, the main documents it builds on (catalogue `id`, or a plain document name if it is not in the catalogue; not exhaustive), and how it applies to GSM-R |
| `retrieved`, `review_level`, `reviewed_clauses` | What was actually done with it |
| `access`, `access_limitations` | How it can be obtained, and what stood in the way |
| `sha256`, `pages` | Fingerprint of the reviewed copy |

## Requirement fields

| Field | Values |
|---|---|
| `classification` | `NORMATIVE_MI` (EIRENE "mandatory for interoperability"), `NORMATIVE`, `OPTIONAL`, `INFORMATIVE`, `INFORMATIVE_OPTION_SELECTION`, `REGULATORY`, `HISTORICAL_FACT` |
| `origin` | `GSM_INHERITED`, `ASCI` (standard 3GPP features created mainly for railways), `RAILWAY_SPECIFIC`, `FRMCS` |
| `research_status` | An evidence class, see below |
| `section_verified` | `true` when the clause number was checked in the document |
| `confidence` | `HIGH`, `MEDIUM`, `LOW`: how likely the statement is to survive an expert review |

"Verified" always means *verified against the text of a document*. No requirement here has been verified by measurement on equipment.

## Change request fields

| Field | Meaning |
|---|---|
| `id`, `cr_spec`, `cr`, `revision` | The specification that the change was written for, and its number there |
| `baseline_spec`, `baseline_edition` | The Release 1999 document it affects |
| `listing` | `LISTED` and `LISTED_OPTIONAL` (italic in the source) in TS 102 281; `NOT_LISTED` |
| `approval`, `meeting`, `tdoc`, `incorporated_in` | Approval and the first edition that contains it |
| `baseline_status`, `baseline_mirror` | Whether the baseline edition already contains it, and through which Release 1999 twin |
| `superseded_by`, `superseded_note` | Later listed changes that rewrite part of it |
| `clauses`, `clauses_absent_from_baseline` | Clauses named on the cover sheet, and those that the baseline does not have |
| `normative` | How it applies to GSM-R |
| `verification` | `COVER_READ`, or `HISTORY_ONLY` when it was seen only as a line in a change history |
| `ambiguity` | What remains unclear |

## Evidence classes

| Class | Meaning |
|---|---|
| `VERIFIED_PRIMARY` | Read in the responsible organisation's own document |
| `VERIFIED_SECONDARY` | Read in a trustworthy document that reports it (paper, talk, press page) |
| `DERIVED` | Calculated or logically inferred here from verified statements |
| `HYPOTHESIS` | Plausible, not yet supported |
| `UNKNOWN` | Not established |
| `CONFLICTING_SOURCES` | Sources disagree; see [discrepancies](../docs/00-foundation/discrepancies.md) |
| `NOT_APPLICABLE` | Does not apply to the case |
