# Cross-check of Welte, "GSM-R and how it differs from GSM"

Osmocom Developer Call, 13 August 2021 [WELTE-EP11-SLIDES]. The published slide source was reviewed. The recording was not, so a spoken remark may already correct some points below.

The talk is a good starting point and mostly right. It is aimed at people who implement GSM networks, and it compresses railway detail.

## Confirmed

| Statement | Checked against |
|---|---|
| Point-to-point, broadcast, group calls and train control data are the main services | [EIRENE-SRS, 2] |
| One downlink channel per cell serves all listeners; one talker at a time | [TS-100933, 4.2] |
| Notification acts as a shared assignment with group reference and channel description | [TS-100933, 4.2], [TS-103169] |
| Emergency calls use priority 0 | [EIRENE-SRS, Table 10-1] |
| MSC pooling is the way to redundancy (redundancy itself is optional) | [EIRENE-SRS, 2.9] |
| At least two mobiles in an EDOR | [EIRENE-SRS, 16.3.3] |
| USSD registers functional numbers; short code and function numbering | [EIRENE-SRS, 11.3.2, Table 9-1] |
| UUS1 and USSD are mandatory | [EIRENE-SRS, Table 2-3] |
| GPRS and SMS are optional network services | [EIRENE-SRS, Tables 2-1, 2-2] |
| Controllers connect through ISDN or SIP; DTMF ends or mutes calls | [EIRENE-SRS, 2.10, 3.7] |
| China uses E-GSM frequencies, Australia 1800 MHz | [ITU-R-M2442, Table 6.1.4]: 885-889/930-934 and 1710-1880 MHz |

## Needs correction or precision

| Slide | Issue | Entry |
|---|---|---|
| Controller is "a person in a RBC" | The RBC is a computer | DISC-03 |
| NCH steals an SDCCH/8 | NCH is part of the common control channel | DISC-04 |
| Uplink requested "via RACH" | On the group channel, with RACH-type coding | DISC-06 |
| 2.4, 4.8 and 9.6 kbit/s required | Only 4.8 is MI today | DISC-07 |
| R-GSM = 876-880 MHz | That is the UIC band | DISC-08 |
| ER-GSM = 873-876 MHz | The 3GPP ER-GSM band runs from 873 to 915; the slide names the extension | DISC-08 |
| "Each BTS with at least one participant" transmits the group call | Normally every cell of the group call area does, with or without participants | DISC-19 |
| Inter-PCU forwarding mandatory | Only within one network service entity | DISC-12 |
| Priority 4 for classic 1:1 calls | Priority follows function | DISC-14 |
| Data over a "transparent, async teleservice" | It is a **bearer service**, not a teleservice | Terminology |
| India uses P-GSM | Not confirmed | DISC-18 |

## Changed since 2021

- EIRENE moved from 8.0/16.0 to 8.1.0/16.1.0 (DISC-17).
- SUBSET-037 v4.0.0 covers packet mode and FRMCS. Today an EDOR must support circuit **and** packet mode, so "optional GPRS" is true only for the network.
- FRMCS specifications exist.
- The UIC download address on the last slide no longer works.

## Implementation facts, not GSM-R facts

The slides that list what must be added to osmo-bts, osmo-bsc, osmo-msc and osmo-mgw describe the state of one open-source implementation in 2021. They are useful as an engineering checklist but say nothing normative.
