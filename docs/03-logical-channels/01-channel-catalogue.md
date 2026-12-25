# 1. The logical channels and what they are for

A **logical channel** says what kind of information is carried. A **physical channel** is a time slot on a carrier. This phase describes how the first is laid out on the second, and what changes when many people listen to one channel.

Sources: the Release 1999 texts 05.02 V8.11.0 [TS-100908], 04.18 V8.27.0 [TS-101503] and 03.68 V8.6.0 [TS-100933], corrected by the [listed change requests](../00-foundation/change-request-applicability.md), and EIRENE. Later editions are quoted only where the text says so.

## Origin of each statement

Every chapter of this phase uses five labels.

| Label | Meaning |
|---|---|
| **Generic** | Any GSM network has it |
| **ASCI** | Standard 3GPP function for group calls, needed by railways |
| **Railway** | Required or limited by EIRENE, TS 103 169 or TS 103 328 |
| **Option** | Permitted, not required |
| **Release** | Depends on the edition or on a listed change request |

## Circuit-switched and common channels

Frames are counted from 0 in a multiframe of 26, 51 or 102 frames; D is downlink, U is uplink. The last column gives the clause of 05.02 with the definition, and the table of its clause 7 with the mapping (T3 = Table 3) [TS-100908, 3.2, 3.3, 7].

| Channel | Purpose | Direction | Mapping | Label | Clause |
|---|---|---|---|---|---|
| FCCH | Frequency correction | D | Frames 0, 10, 20, 30, 40; slot 0 of carrier C0 | Generic | 3.3.2.1; T3 |
| SCH | Frame number and identity of the base station | D | Frames 1, 11, 21, 31, 41; same slot | Generic | 3.3.2.2.1; T3 |
| BCCH | System information | D | Frames 2 to 5; slots 0, 2, 4, 6 of C0; an extension in frames 6 to 9 | Generic | 3.3.2.3; T3 |
| PCH | Paging | D | Blocks B0 to B8, less the reserved ones | Generic | 3.3.3.1; T3, T5 |
| AGCH | Assignment of a dedicated channel | D | Any of B0 to B8 | Generic | 3.3.3.1; T3, T5 |
| **NCH** | **Notification of group and broadcast calls** | D | **Contiguous blocks among B0 to B6, slot 0 only** | **ASCI** | 3.3.3.1, 6.5.1; T3 |
| RACH | Request for a channel | U | All 51 frames; 27 when combined with SDCCH/4 | Generic | 3.3.3.1; T3 |
| SDCCH/8 | Signalling before or without a traffic channel | D, U | Four frames per 51, eight sub-channels | Generic | 3.3.4.1; T4 |
| SDCCH/4 | The same, sharing the slot with common channels | D, U | Four frames per 51, four sub-channels | Generic | 3.3.4.1; T3 |
| SACCH/C8, /C4 | Slow signalling that accompanies an SDCCH | D, U | Four frames per 102 | Generic | 3.3.4.1; T4, T3 |
| CBCH | Cell broadcast text | D | Takes the place of SDCCH number 2 | Generic | 3.3.5; T3 |
| TCH/F | Speech or data, 22.8 kbit/s gross | D, U | 24 of 26 frames | Generic | 3.2.1; T1 |
| TCH/H | The same at 11.4 kbit/s | D, U | 12 of 26 frames | Generic | 3.2.1; T1 |
| TCH/FD, SACCH/MD | Extra downlink slots in multislot use | D | As TCH/F and SACCH/M | Generic | 3.2.1, 3.3.4.1; T1 |
| SACCH/TF, /TH, /M | Measurements, power and timing, system information during a call | D, U | One frame in 26; a block takes 104 frames | Generic | 3.3.4.1; T1 |
| FACCH/F, /H | Fast signalling; takes frames from the TCH | D, U | On the frames of its TCH | Generic | 3.3.4.1; T1 |

The common control channel, CCCH, is the family PCH + RACH + AGCH + NCH [TS-100908, 6.4.1]. The nine blocks B0 to B8 lie in frames 6-9, 12-15, 16-19, 22-25, 26-29, 32-35, 36-39, 42-45 and 46-49.

Speech variants (FS, HS, EFS, AFS, AHS) and data variants (F9.6, F4.8, F2.4, F14.4, H4.8, H2.4) are kinds of TCH, not separate slots. For railways: the ETCS bearer uses TCH/F4.8, and adaptive codecs are not used for group calls ([voice services](../01-architecture/03-voice-services.md)).

## Packet channels

They use a multiframe of 52 frames with twelve blocks of four [TS-100908, 7, Table 6].

| Channel | Purpose | Direction | Mapping | Label | Clause |
|---|---|---|---|---|---|
| PDTCH/F, /H | Packet user data | One way each | Any block, per transfer | Generic | 3.2.4; T6 |
| PACCH | Acknowledgement and control of a transfer | D, U | Any block | Generic | 3.3.4.2; T6 |
| PTCCH | Timing advance of packet mobiles | D, U | Frames 12 and 38 of each 52, in a cycle of 416 | Generic | 3.3.4.2; T6 |
| PBCCH | System information for packet mode | D | One to four of the blocks B0, B3, B6, B9 | Option | 3.3.2.4.1; T6 |
| PPCH, PAGCH, PRACH | Packet paging, assignment, access | D, D, U | Blocks on a PCCCH | Option | 3.3.3.2.1; T6 |
| PNCH | Notification of point-to-multipoint packet calls | D | Blocks on a PCCCH | Option | 3.3.3.2.1; T6 |

Without a PCCCH the ordinary CCCH does this work [TS-100908, 3.3.3.2.1]. Neither EIRENE nor TS 103 328 mentions PBCCH or PCCCH (text search of both documents). **PNCH is not the NCH**: it has nothing to do with voice group calls.

## Channels that exist in the standard but not in railway documents

Three families are in the baseline text because GSM-R inherits whole documents. They are modelled in this phase for completeness and not discussed further. No EIRENE requirement was found for any of them.

| Family | Channels | Mapping | Purpose | Clause |
|---|---|---|---|---|
| ECSD | E-TCH/F, E-IACCH/F, E-FACCH/F | D, U; like TCH/F and FACCH/F | Faster circuit data with 8-PSK | 3.2.3, 3.3.4.1; T1 |
| COMPACT | CFCCH, CSCH, CPBCCH: D. CPCCCH: D, U | 52-multiframe, slots 1, 3, 5, 7 | Packet networks in very little spectrum | 3.3.2, 3.3.3.2.2; T9 |
| CTS | CTSBCH, CTSPCH, CTSAGCH: D. CTSARCH: U. SACCH/CTS: D, U | 52-multiframe, frames 2 to 23, 25, 51 | Cordless home base stations | 3.3.6; T8, T1 |

## Which channels a railway network adds

One: the NCH. Everything else that makes group calls work is a **new use** of existing channels:

| Existing channel | New use for group calls | Source |
|---|---|---|
| TCH downlink | One transmission, any number of listeners in the cell | [TS-100933, 7.2] |
| TCH uplink | Shared: one talker at a time, or access bursts of those who want to talk | [TS-100933, 7.2], [TS-100908, 7, Table 1] |
| FACCH | Uplink free or busy; news of other calls; paging | [TS-101503, 3.4.15] |
| SACCH | Neighbour cells and list number for people who never answer | [TS-101503, 3.4.15.2.1.2] |
| PCH | Tells mobiles that something new is on the NCH | [TS-101503, 3.3.3.3] |

Next: [permitted combinations](02-channel-combinations.md).
