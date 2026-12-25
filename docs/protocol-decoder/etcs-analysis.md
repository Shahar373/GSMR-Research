# ETCS application data

## Editions

| Document | Used here | Remark |
|---|---|---|
| SUBSET-026 v3.6.0 | Chapters 7 and 8, parts of 3 and 6 | Defines system versions 2.0 and 2.1. Not the newest edition: v4.0.0 exists and was not used |
| SUBSET-076-6-3 v3.2.0 | Test sequences | Written for the v3.6.0 generation |
| SUBSET-036, SUBSET-054 | Not needed to parse user telegrams | Retrieved, not reviewed |
| SUBSET-037 v4.0.0 (EuroRadio) | Not used by the decoder | Transport and security, reviewed for Phase 1 |

## Where the decoder sits

| Layer | Here? |
|---|---|
| ETCS functions on board or in the RBC | No |
| **Messages, packets, variables** [SUBSET-026-V360, 7 and 8] | **Yes** |
| EuroRadio safety layer: identity, integrity, keys | No |
| EuroRadio communication layer; GSM-R bearer | No |
| Balise and loop air gap: scrambling, checksum, shaping | No |

The input of a radio message is the plaintext that the application hands to the safety layer. Two facts matter for anyone who reads results: the decoder cannot tell whether a message was ever protected, and "accepted" is a statement about format only.

## Structure

All numbers are sent with the most significant bit first. Fields are not aligned to octets, so one octet often belongs to two or three fields.

- A **telegram** (balise, loop) has a header, then packets, then packet 255 as the end mark. Balise telegrams have room for 210 or 830 bits.
- A **radio message** has an identifier, its length in octets, a time stamp, fields of its own, then packets that are mandatory or optional for this message, then up to seven filler bits.
- A **packet** has an identifier. To the train, direction and length follow; to the trackside, only the length. The length allows a receiver to step over a packet that it does not know.
- **Inside a packet** fields can depend on earlier fields (qualifiers, special values), and groups repeat N_ITER times. Groups can be nested.
- **Distances** depend on Q_SCALE of the same packet: 10 cm, 1 m or 10 m.

## Decisions in the decoder

| Case | Behaviour | Reason |
|---|---|---|
| Spare or undefined value | Error at the field; decoding continues | The rest can still be read |
| Unknown packet to the train | Shown as not interpreted, skipped by its length | A receiver ignores the content of unknown packets if only Y differs [SUBSET-026-V360, 3.17.3] |
| Length of a packet does not match its content | Error; the next packet starts where the length says | The length is the only synchronisation point |
| Data ends early | Error; everything read so far is kept, the rest is marked | Useful for truncated fixtures |
| X = 2 with a newer Y | Warning, decoded as 2.1 | The same rule foresees additions for a newer Y; the additions themselves were not available here |
| Other X | Not supported; only the version field is shown | In version 1 several packets and variables differ. Guessing would give plausible wrong values |
| Packet 44 | Frame decoded, content shown as bits | The content belongs to the national owner of NID_XUSER |
| Radio message | The caller states the system version | A radio message does not carry it, except messages about the version itself |

Every bit of the input belongs to exactly one leaf of the tree. This is tested for all vectors, for truncated input and for random octets.

## Checks of the decoder against the text

`tools/decoder/check_srs.py` reads the tables from the two PDF files of the specification and compares them with the definitions in the code: 63 packet tables, 37 messages and the lengths of 226 variables show no difference. The 64th definition, packet 3 to the trackside, comes from chapter 6 and is covered by published vectors. The tool does not check conditions of optional fields and value tables. Those are covered by the vectors where they occur.

A limit remains for special values. In the PDF text the infinity sign is lost. For ten variables (D_NVSTFF, D_REVERSE, D_SR, L_MAMODE, T_CYCLOC, T_ENDTIMER, T_EMA, T_NVCONTACT, T_OL, T_SECTIONTIMER) the label "infinite" for the highest value was set by analogy with D_NVROLL, which was checked on the page. The raw values are not affected.

## Existing research in this repository

[Data and ETCS architecture](../01-architecture/04-data-and-etcs-architecture.md) covers the layers below. Nothing there contradicts this work. Its service quality figures still come from SUBSET-093 v2.3.0, which is superseded; the decoder does not depend on them.
