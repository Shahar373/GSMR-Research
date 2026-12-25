# 2. Permitted combinations, and where the NCH fits

Question RQ-3-01. All of this chapter is **Generic** GSM except the NCH, which is **ASCI**.

## The combinations

Only 24 combinations may share a time slot [TS-100908, 6.4.1]. The [model](../../simulations/gsmr_lab/logical_channels.py) lays out each of them frame by frame, in both directions and on every permitted slot. A [test](../../tests/test_logical_channels.py) checks that no two channels claim the same frame and that the number of unused frames equals a count made by hand.

| | Combination | Unused frames, D | Unused frames, U | Use |
|---|---|---|---|---|
| i | TCH/F + FACCH/F + SACCH/TF | 1 of 26 | 1 of 26 | Speech, circuit data, **group channel** |
| ii | TCH/H(0,1) + FACCH/H(0,1) + SACCH/TH(0,1) | 0 of 26 | 0 of 26 | Two half-rate users |
| iii | TCH/H(0) + TCH/H(1) for one user | 0 of 26 | 0 of 26 | |
| iv | FCCH + SCH + BCCH + CCCH | 1 of 51 | 0 of 51 | Main control slot |
| v | iv + SDCCH/4 + SACCH/C4 | 1 of 51 | 0 of 51 | Main control slot of a small cell |
| vi | BCCH + CCCH | 11 of 51 | 0 of 51 | Additional control slots 2, 4, 6 |
| vii | SDCCH/8 + SACCH/C8 | 3 of 51 | 3 of 51 | Signalling |
| viii, ix, x | Multislot: main, additional, downlink only | 1 of 26 | 1, 1, none used | Several slots for one user |
| xi, xii, xiii | Packet, with and without packet control channels | 2 of 52 | 2 of 52 | GPRS, EGPRS |
| xiv to xvii | CTS | 38, 40, 50, 0 of 52 | 38, 38, none used, 2 of 52 | Not railway |
| xviii to xxi | ECSD | 1 of 26 | 1, 1, 1, 2 of 26 | Not railway |
| xxii, xxiii | COMPACT | 0, 2 of 52 | 2 of 52 | Not railway |
| xxiv | Half rate speech + half rate packet data | 1 of 26 | 1 of 26 | Dual transfer mode |

Unused frames have a purpose: on traffic channels the mobile reads the identity of neighbour cells in them. On carrier C0 the base station fills them with dummy bursts, because mobiles measure that carrier all the time [TS-100908, 6.5.1].

Rules for the control slots [TS-100908, 6.4.1, 6.5.1]:

- Slot 0 of carrier C0 carries iv or v, and no other slot may.
- v is allowed only when there is no other CCCH.
- More CCCH capacity comes from vi on slots 2, 4 and 6, in this order.

## Which of them can carry an NCH

**Combinations iv and v**, since the NCH exists on slot 0 only [TS-100908, 7, Table 3]. Combination vi contains the CCCH family by name, but the mapping table gives the NCH no place there. A cell with four CCCHs still has one NCH, and every member of a group must read it, whichever CCCH that mobile uses for paging.

The position is broadcast in SYSTEM INFORMATION TYPE 1 as a 5-bit number [TS-101503, 10.5.2.32]:

| Blocks used by the NCH | Possible first block | Codes |
|---|---|---|
| 1 | 0 to 6 | 0 to 6 |
| 2 | 0 to 5 | 7 to 12 |
| 3 | 0 to 4 | 13 to 17 |
| 4 | 0 to 3 | 18 to 21 |
| 5 | 0 to 2 | 22 to 24 |
| 6 | 0 or 1 | 25, 26 |
| 7 | 0 | 27 |

The 28 codes are exactly all contiguous runs that fit into B0 to B6 `DERIVED`. In combination v only three codes are valid: one block at 0, one block at 1, or two blocks from 0. Those are exactly the runs that fit into the two blocks that can be reserved there `DERIVED`. A mobile that receives an invalid code behaves as if there were no NCH: **a configuration mistake removes the notification channel without an error message.**

## What the NCH costs

The NCH uses blocks that are reserved for access grants. Both can share a block: one occurrence may carry a grant and the next a notification, and the mobile finds out by decoding [TS-100908, 6.5.1 v, vii, Table 5]. The network announces the number of reserved blocks as BS_AG_BLKS_RES, and paging gets the rest [TS-100908, 6.5.1, 7, Table 5].

| Reserved blocks | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Paging blocks, separate SDCCH | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 |
| Paging blocks, combined slot | 3 | 2 | 1 | not allowed | | | | |

An NCH needs at least one reserved block. A cell that reserved none before loses one paging block in nine, or **one in three on a combined slot**. A cell that already reserves blocks for access grants pays nothing for a small NCH, except that grants and notifications now compete for the same blocks. A grant may also use any other free part of the downlink CCCH [TS-101503, 3.3.1.1.3.1]. `DERIVED`

One more side effect: SYSTEM INFORMATION TYPE 1 must be sent when frequency hopping is used **or when an NCH is present** [TS-100908, 6.3.1.3]. A GSM-R cell therefore needs it even without hopping.

## How many calls fit

A NOTIFICATION/NCH message has 20 octets for its list. One entry needs 38 bits without a channel description, 63 with a description of a channel that does not hop, and 128 with a frequency short list [TS-101503, 9.1.21a, 10.5.2.22c].

| Content of each entry | Calls per message |
|---|---|
| Group call reference only | 4 |
| With channel description, no hopping | 2 |
| With channel description and frequency short list | 1 |

`DERIVED`, `calls_per_notification`. The interval between two messages in the same block is one 51-multiframe, 235 ms. TS 103 169 recommends repeating each running call within 1 s [TS-103169, 4]. That is four multiframes, so an NCH of a single block can carry **eight** running calls with channel descriptions, or four if frequency short lists are needed. For most railway cells one block is enough; frequency hopping halves the reserve. Priority of new calls, below, is not included in this count.

Next: [services step by step](03-services-step-by-step.md).
