# Release applicability

"Applicable release" has three meanings that should not be mixed: the release whose text was **read**, the release the railway
profile **references**, and the release a product **claims**. This note covers the first two.

## How the railway baseline is built

```mermaid
flowchart LR
    R99["Release 99 texts"] --> EN["EN 301 515<br/>mandatory and optional lists"]
    LATE["Change requests from later releases"] --> TS["TS 102 281"]
    EN --- TS
    R4["Release 4 core option"] --> T66["TS 103 066"]
    R4P["Release 4 or later packet radio"] --> T328["TS 103 328"]
    EN & T66 & T328 --> P["Railway profile"]
    EI["EIRENE FRS and SRS"] --> P
```

| Rule | Evidence |
|---|---|
| Mandatory and optional specifications are listed separately | PDA-REL-001 |
| EN 301 515 and TS 102 281 are implemented together | PDA-REL-002 |
| EIRENE prevails over a listed change request | PDA-REL-003 |
| The Release 4 core is an option; Release 99 stays the baseline | PDA-REL-004 |
| Packet radio refers to Release 4 or later | PDA-DAT-007 |
| Only MI requirements are mandated by ERA Appendix A | PDA-REL-005 |
| "Which release is GSM-R?" has no single answer | PDA-REL-007 |

## Applicability by family

"Read" lists the versions held as text. A family marked generic continues to be published by 3GPP.

| Family | Specifications | Read | Role in GSM-R |
|---|---|---|---|
| Group and broadcast calls, stage 1 and 2 | TS 42.068, 42.069, 43.068, 43.069 | Rel-4, Rel-19 | Basis of ASCI |
| Group and broadcast call control | TS 44.068, 44.069 | Rel-4, Rel-19 | Basis of ASCI |
| Priority | TS 22.067, 23.067, 24.067 | Rel-4, Rel-19 | Basis of ASCI |
| Radio resource control | TS 44.018 | Rel-4, Rel-19 | Generic |
| MM, CC, GMM, SM | TS 24.008 | R99, Rel-4, Rel-19 | Generic |
| Data link | TS 44.005, 44.006 | Rel-4, Rel-19 | Generic |
| Channels and radio | TS 45.001, 45.002, 45.008, 44.003 | Rel-4, Rel-19 | Generic; railway bands still in Rel-19 (PDA-REL-008) |
| Packet domain | TS 23.060, 43.064, 44.060, 44.064 | Rel-4, Rel-19 | ETCS packet mode |
| Bearer services | TS 22.002 | Rel-4, Rel-19 | ETCS circuit mode keeps what the generic standard dropped (PDA-DAT-003) |
| Follow Me | TS 22.094 | R99 | Functional addressing |
| UUS | TS 22.087, 23.087, 24.087 | Rel-4, Rel-19 | Functional numbers, confirmation |
| Security | TS 42.009, 43.020 | Rel-4; Rel-4, Rel-19 | Generic; algorithms differ from EIRENE (PDA-SEC-006) |
| Railway system | EIRENE FRS 8.1.0, SRS 16.1.0 | These editions | Railway profile |
| Options and interoperability | TS 103 169, 102 610, 103 328 | These editions | Railway profile |
| Train control | UNISIG subsets, 4.0.0 | These editions | ETCS |
| Successor | TS 103 764, TS 22.280, 22.289, UIC FRMCS set | v1.1.1, Rel-19, v1.0.0 | FRMCS |

## Differences that were checked

| Topic | Earlier | Later | Evidence |
|---|---|---|---|
| Group identity length | 1 to 6 digits, Rel-4 | 1 to 8 digits, Rel-19 | PDA-ASC-007 |
| SI 10bis | Not in Rel-4 text | In Rel-19 | PDA-SI-008 |
| Circuit data bearers | Required from networks in earlier releases | Not required from R99 | PDA-DAT-003 |
| Ciphering algorithms in mobiles | – | Rel-19 requires A5/1, A5/3, A5/4 and forbids A5/2 | PDA-SEC-004 |

Releases 5 to 18 were not compared. A difference between Rel-4 and Rel-19 shows that something changed, not when.

Exact versions, dates, addresses and hashes are in the [source catalogue](source-catalog.md).
