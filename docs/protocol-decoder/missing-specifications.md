# Missing specifications and fixtures

## Obtained in phase 2

| Document | Source | Effect |
|---|---|---|
| SUBSET-026 v4.0.0 | European Union Agency for Railways, set of specifications 4 | System versions 2.2, 2.3 and 3.0 |
| SUBSET-026 v2.3.0 with the corrections of SUBSET-108 v1.2.0 ("2.3.0d") | The same, set of specifications 1 | System version 1.0. Version 1.1 is defined by chapter 6 of v3.6.0 |
| SUBSET-076-6-3 v4.0.0 and v2.3.3 | The same | 49,389 more messages |
| SUBSET-094 v4.0.0, SUBSET-085 v4.0.0, SUBSET-103 v1.1.0 | The same | Search for published octets |
| ETSI TS 102 610 V1.3.0 | ETSI | Both assumptions on the element for functional numbers are resolved |

## The MORANE document on the user-to-user element

"Usage of the UUIE in the GSM-R environment", H 22 T 0001, is the reference in MORANE F 12 T 6003 v4 and others. **It was not obtained and not read.**

| Searched | Result |
|---|---|
| Holdings of session S3, `research/protocols/source-holdings.md` on `integration/s3-protocol-data` | Not listed, neither as held by the owner nor as missing |
| List of mandatory specifications of the agency | Entry 68 is ETSI TS 102 610. H 22 T 0001 is not in the list |
| ETSI TS 102 610 V1.1.0, bibliography | Names "H 22 T 0001 2" and an address on a UIC server |
| That address | The server name does not resolve. The same path on `gsm-r.uic.org` answered 403 (refused) |
| Web search | Only documents that refer to it |

The two open questions could still be settled, because the mandatory ETSI specification answers them itself:

| Assumption of phase 1 | Text now used | Outcome |
|---|---|---|
| The inner length counts octets | [TS-102610, 5.1]: number of octets that carry the functional number | Confirmed |
| An odd number of digits is filled with F | [TS-102610, 5.1]: filler 1111 in the last half octet | Confirmed |

**What stays open:** whether H 22 T 0001 agrees with the ETSI text in every point, and whether old equipment follows one or the other. Nothing here claims it.

## Still missing for ETCS

| Missing | Effect |
|---|---|
| Published octets of messages in versions 1.0 to 3.0 | The packing into octets has no independent test, see the [validation report](validation-report.md) |
| Published vectors for the variables of 15 definitions | They rest on laboratory fixtures and the comparison with the text |
| Vectors for version 2.3 | 8 published telegrams with two packet types. 106 of 113 definitions rest on the text alone |
| A definition of versions 3.1 and higher | The text reserves them. The decoder uses 3.0 and warns |
| 34 encrypted databases of edition 3.2.0, and the protected databases of 2.3.3 | Not opened, and no attempt was made to get around the protection. For 2.3.3 the documents with the same sequences were read instead |
| Content of packet 44 | National matter; each owner of an NID_XUSER would have to supply it |

## Still missing for voice

| Missing | Effect |
|---|---|
| Specification of the location data in tags 6 to 8, and the alphabets of tag 10 | Shown as undefined content |
| UIC O-3001 | A part is in the catalogue but was not read here. No claim uses it |
| MORANE specifications for functional addressing, location dependent addressing and confirmation of emergency calls | Not reviewed in this session. Registration and routing detail are not implemented |
| GSM 04.68, 04.69 and 04.08 in the Release 1999 edition | Not reviewed here, so no call signalling and no protocol states |
| Specifications and sequences for half rate, enhanced full rate and AMR | These codecs are not supported |
| National numbering rules | Reserved codes are shown as reserved |

## Unverified claims in existing research

- ETCS service quality figures come from SUBSET-093 v2.3.0, which is superseded.
- Whether change requests alter the Release 1999 baseline is open (RQ-F-02).
- Catalogue entries at level `RETRIEVED` were not read by anyone in this repository.
