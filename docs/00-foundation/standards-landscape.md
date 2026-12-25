# Standards landscape

## The main point: GSM-R is not "the latest GSM"

GSM-R is a **frozen Release 1999 GSM baseline plus a curated list of later corrections, plus railway specifications on top**. Reading the newest 3GPP document and assuming that it describes a GSM-R network is the easiest mistake to make in this field.

| Layer | Document | What it does |
|---|---|---|
| Law (EU) | CCS TSI, Regulation (EU) 2023/1695 | Makes a list of specifications binding for interoperable railways. The text was not read here; the list was read on the ERA site [ERA-CCS-APPENDIX-A] |
| Railway functions | [EIRENE-FRS] 8.1.0 | What users must be able to do |
| Railway system | [EIRENE-SRS] 16.1.0 | How GSM is used to do it |
| Baseline selection | [EN-301515] V3.0.0 | Which Release 1999 documents apply: Table 1 mandatory, Table 2 optional |
| Later corrections | [TS-102281] V3.1.1 | Which change requests from Release 4 to Release 13 apply on top |
| Option selection | [TS-103169], [TS-103328], [TS-103389], [TS-103066], [TS-103147], [TS-10293301] | Settles options that would break interoperability: group calls, packet data, dispatcher SIP, split core, redundancy, improved receivers |
| Railway interfaces | MORANE FFFIS, FIS and FFFS documents | Addressing, SIM, EuroRadio transmission |
| Train control | SUBSET-037, SUBSET-093, SUBSET-146 | EuroRadio, bearer quality of service, end-to-end security. SUBSET-146 is for packet bearers but not for ETCS over GPRS [SUBSET-146, 3.1.1.11] |
| GSM itself | ETSI/3GPP Release 1999: series 02 to 12, and 22 to 29 for documents shared with UMTS | The radio and network protocols |

<!-- diagram: specification-hierarchy.mmd -->
```mermaid
flowchart TB
    TSI["CCS TSI<br/>Regulation (EU) 2023/1695"] --> APPA["ERA list<br/>Appendix A"]
    APPA --> FRS["EIRENE FRS 8.1.0<br/>functions"]
    APPA --> SRS["EIRENE SRS 16.1.0<br/>system"]
    APPA --> SUB["UNISIG SUBSETs<br/>037, 146"]
    APPA --> FR["FRMCS V1 set"]
    FRS --> SRS
    SRS --> EN["EN 301 515<br/>Release 99 selection"]
    SRS --> TS281["TS 102 281<br/>later change requests"]
    SRS --> OPT["ETSI TS 103 169, 103 328,<br/>103 389, 103 066, 103 147, 102 933"]
    SRS --> MOR["MORANE FFFIS / FIS / FFFS"]
    SUB --> MOR
    EN --> GSM["3GPP / ETSI Release 1999<br/>GSM 02 to 12, 3GPP 22 to 29"]
    TS281 --> GSM
    TS281 --> LATER["Individual CRs from<br/>Release 4 to Release 13"]
```

## Two numbering systems

The same document has a GSM number and an ETSI number. Release 1999 documents carry version 8.x.y in the GSM series and 3.x.y in the 22 to 29 series, such as 24.008 V3.20.0 [EN-301515, Tables 1, 2]; later releases moved to the 3GPP 4x.xxx series, where the version number equals the release.

| Subject | Release 1999 (applies to GSM-R) | Current 3GPP equivalent |
|---|---|---|
| Physical layer overview | GSM 05.01 = TS 100 573 | 45.001 |
| Multiplexing, bursts | GSM 05.02 = TS 100 908 | 45.002 |
| Channel coding | GSM 05.03 = TS 100 909 | 45.003 |
| Modulation | GSM 05.04 = TS 100 959 | 45.004 |
| Radio transmission and reception | GSM 05.05 = TS 100 910 | 45.005 |
| Radio link control | GSM 05.08 = TS 100 911 | 45.008 |
| Synchronisation | GSM 05.10 = TS 100 912 | 45.010 |
| VGCS, stage 2 | GSM 03.68 = TS 100 933 | 43.068 |
| Radio planning | GSM 03.30 = TR 101 362 | 43.030 |

Why this matters, by example: the ER-GSM 900 band is absent from the Release 1999 text of 05.05 and appears in the current 45.005 [TS-145005, 2]. The Release 1999 text of 03.68 already lets a dispatcher end a call and mute the talker's downlink by DTMF [TS-100933, 4.2.2.1, 4.2.4]. Later corrections to these functions reach GSM-R only through [TS-102281].

Both columns were retrieved. Clause numbers in this repository refer to the Release 1999 column unless the citation names a 4x.xxx document.

## Families and coverage

The catalogue holds 207 documents. "Reviewed" means that named clauses were read, never the whole document.

| Family asked for | Main documents | Coverage |
|---|---|---|
| GSM architecture | 23.002, 23.003, 43.051 | Retrieved |
| Radio transmission, physical layer | 05.01, 05.02, 05.04, 05.05, 05.08, 05.10 | Reviewed for Phase 2 topics |
| Channel coding | 05.03 | Reviewed: speech, control, RACH, SCH, 4.8 and 9.6 kbit/s data |
| Logical channels, data link, Layer 3 | 04.03, 04.05, 04.06, 04.18, 24.007, 24.008 | 04.18 reviewed for Phase 3; the others retrieved |
| Supplementary services | 23.067, 22.087, 24.030 and others | Retrieved; Phase 6 |
| Advanced speech call items | 02.68, 02.69, 03.68, 03.69, 04.68, 04.69 | 02.68 and 03.68 reviewed, with change requests to 03.68; the others retrieved |
| Railway functional and system requirements | EIRENE FRS and SRS | Reviewed in the clauses that Phases 1 and 2 need |
| Railway data, ETCS communication | TS 103 328, SUBSET-037, SUBSET-093 | Reviewed; SUBSET-093 in v4.0.0 |
| Railway security architecture | SUBSET-146, SUBSET-037-2, 03.20, 33.102 | Overview only; Phase 8 |
| FRMCS | TS 103 764, 103 792, 103 793, 22.289, UIC V1 set | Reviewed at architecture level |
| Spectrum | ECC/DEC/(20)02, CEPT Reports 74 and 90, ECC Reports 162, 294, 318, ITU-R M.2418 and M.2442-1 | Reviewed |

What could not be obtained is in [inaccessible-specs.md](inaccessible-specs.md).

## The legally current versions

As listed by ERA when read on 2026-12-25 [ERA-CCS-APPENDIX-A]: EIRENE FRS 8.1.0 (index 32) and SRS 16.1.0 (index 33), of which only the MI requirements are mandated; EN 301 515 V3.0.0 (64); TS 102 281 V3.1.1 (65); TS 103 169 (66); SUBSET-037 parts and SUBSET-146 at v4.0.0 (10); FRMCS documents at v1.0.0 (92 to 95). ERA notes that the FRMCS FRS, SRS and on-board FRS are not complete for tendering on-board equipment, while FFFIS and FIS must be implemented in full by ETCS and ATO on-board units (notes 8 and 9). The list also has railway interface documents that are not repeated here: indexes 34, 67, 68, 69 and 99.

SUBSET-093 v4.0.0 and UIC O-2475 v4.0.0 are **not** in that mandatory list. ERA publishes them as informative documents of the Application Guide, under indexes 37 and 5.
