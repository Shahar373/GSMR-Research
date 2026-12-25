# Missing specifications and fixtures

## Documents reviewed for this session

| Family | Available and read (in part) | Verified claims that the decoder uses |
|---|---|---|
| ETCS language | SUBSET-026 v3.6.0 | All field definitions |
| Test sequences | SUBSET-076-6-3 v3.2.0; SUBSET-094 v3.1.0 for one example | Vectors |
| EIRENE | FRS 8.1.0, SRS 16.1.0 | Numbers, priorities, element for functional numbers |
| MORANE | F 12 T 6003 v4 (use of UUS1) | Which messages carry the functional number |
| Speech | TS 100 961 V8.2.0 with sequences | Full rate codec |
| EuroRadio | SUBSET-037 v4.0.0, reviewed in Phase 1 | None; only the boundary |

## Missing for ETCS

| Missing | Effect |
|---|---|
| SUBSET-026 v4.0.0 | System versions 2.2, 2.3 and 3.0 cannot be implemented. Messages with X = 2 and a newer Y are decoded as 2.1 with a warning |
| A reviewed definition of system version 1.x | Telegrams of version 1 are refused. 136 messages of the collection use such versions |
| 34 encrypted databases of SUBSET-076-6-3 | Not opened, and no attempt was made to get around the protection. Their content is unknown |
| Published octets of the application layer | The collection gives values, not octets. An independent sample of real octets for telegrams and messages would strengthen the evidence. SUBSET-094 contains one example, but its octets contradict its own table (DISC-46) |
| Content definitions for packet 44 | National matter; each owner of an NID_XUSER would have to supply them |
| Vectors for packet 44 to the trackside and for some variables of 18 other packets | Covered by laboratory fixtures only |

## Missing for voice

| Missing | Effect |
|---|---|
| MORANE document on the use of the user-to-user element | Unit of the inner length and filler digit are assumptions |
| UIC O-3001 | A part is in the catalogue but was not read. No claim uses it |
| MORANE specifications for functional addressing, location dependent addressing and confirmation of emergency calls | Retrieved in Phase 0, not reviewed. Registration, routing detail and the content of the confirmation are not implemented |
| GSM 04.68, 04.69 and 04.08 in the Release 1999 edition | Not reviewed here, so no call signalling and no protocol states |
| Specifications and sequences for half rate, enhanced full rate and AMR | These codecs are not supported |
| National numbering rules | Reserved codes are shown as reserved |

## Unverified claims in existing research

These were found in the review and do not affect the decoder:

- ETCS service quality figures come from SUBSET-093 v2.3.0, which is superseded.
- Whether change requests alter the Release 1999 baseline is open (RQ-F-02).
- Catalogue entries at level `RETRIEVED` were not read by anyone in this repository.

## Next documents to obtain

1. SUBSET-026 v4.0.0 with the matching test sequences.
2. SUBSET-026 v2.3.0d, for system version 1.
3. The MORANE document on the user-to-user element.
