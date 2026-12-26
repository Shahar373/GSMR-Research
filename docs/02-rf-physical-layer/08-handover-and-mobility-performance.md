# 8. Handover and mobility performance

## Three kinds of cell change

| Mode | Who decides | Gap |
|---|---|---|
| Voice or circuit data call | Network (BSC), using measurement reports | Handover execution |
| Listener in a group call | Mobile, by reselection | Speech lost until it finds the group channel in the new cell |
| Packet mode | Mobile, assisted by the network (NACC) | Interruption of the data flow |

## Requirements

| Item | Limit | Class | Source |
|---|---|---|---|
| Handover execution, voice | < 350 ms (95 %), < 500 ms (99 %) | M | [EIRENE-SRS, 3.3.4] |
| Handover success | ≥ 99.5 % | O | [EIRENE-SRS, 3.3.1] |
| Synchronised handover | About 150 ms | I | [EIRENE-SRS, 3.3.5] |
| Speech loss when a listener reselects, in a call area **of adjacent cells only** | < 8 s (95 %), < 12 s (99 %) | M | [EIRENE-SRS, 3.3.7] |
| Same, with neighbour information sent in the group channel (SI 10bis/ter) | < 300 ms (95 %), < 450 ms (99 %) | M if both sides support it; support is O | [EIRENE-SRS, 3.3.10] |
| Packet mode, discontinuation of the data flow (cause not named; cell change is the obvious one) | < 1.5 s (95 %), < 2 s (99 %) | M | [EIRENE-SRS, 16.3.3vi] |
| ETCS, circuit mode: late movement authorities (limit 12 s) | ≤ 0.01 per hour | See [data chapter](../01-architecture/04-data-and-etcs-architecture.md) | [SUBSET-093-V4, 6.6.5.4] |

Two points deserve attention:

- **Listeners may lose several seconds of an emergency call** at a cell border under the basic requirement: up to 5 % of the cell changes may even take longer than 8 s. System information 10, which tells listeners about neighbour cells, is required for interoperability [TS-103169, 4]; its optional extensions 10bis and 10ter bring the limit down to 300 ms.
- GSM itself limits only the mobile's own part of a handover: an interruption of at most 20 ms to a synchronised cell and 120 ms to one that is not [TS-100912, 6.8]. The railway limits cover the whole execution. EIRENE proposes to measure it at the mobile, from the handover command to the handover complete message [EIRENE-SRS, 3.3.3], class I.

## Handover and the ETCS budget

At 350 km/h with 2 km cells there is a handover about every 20 s:

$$T_{HO} = \frac{d_{cell}}{v} = \frac{2000}{97.2} = 20.6\ \text{s}$$

Is that too often for ETCS? The answer depends on the version of SUBSET-093.

- **v2.3.0** required an error-free period of more than 20 s in 95 % of cases [SUBSET-093-V2, 6.3.6.5]. With one disturbance per handover, 2 km cells at 350 km/h sat at the edge of that requirement.
- **v4.0.0** dropped it. A movement authority must arrive within 12 s, and its justification assumes that a disturbance of up to 5 s followed by 7 clean seconds is harmless [SUBSET-093-V4, 10.6.1.5].

A handover that disturbs the channel for up to 1.5 s [SUBSET-093-V4, 10.6.1.3] every 20.6 s leaves 19 s clean. So the handover rate alone no longer reaches the limit. It would do so only if handovers followed each other within 8.5 s, which means cells shorter than

$$d_{min} = v\,(t_{disturb} + t_{recover}) = 97.2 \times (1.5 + 7) = 826\ \text{m}$$

at 350 km/h. `DERIVED`, from the assumptions of that annex. An earlier edition of this chapter drew the opposite conclusion from the superseded figures; see the [correction log](../00-foundation/correction-log.md).

What remains true: every handover is an opportunity for a failure, repeated attempts lengthen the disturbance, and longer cells reduce their number. That conflicts with capacity and with the higher field strength needed at speed.

## Overlap length

The overlap must allow time to measure, decide and retry:

$$d_{overlap} = v\,(t_{measure} + t_{decide} + t_{execute} + t_{margin})$$

*Example with assumed values:* averaging over 4 reports (1.92 s), 0.5 s for the decision, 0.5 s for execution, and room for one full repetition (2.92 s) gives 5.84 s: **811 m at 500 km/h** but 81 m at 50 km/h. The averaging time is a planner's choice. `DERIVED`

EIRENE notes that handover must be optimised for fast trains to avoid large overlaps, without prescribing an algorithm [EIRENE-SRS, 3.3.2]. The algorithm is vendor-specific.

## When the link is lost

The radio link counter S starts at RADIO_LINK_TIMEOUT, loses 1 for each undecodable SACCH block and gains 2 for each good one. At zero the link is declared failed [TS-100911, 5.2]. With total loss:

| Setting | Time until failure |
|---|---|
| 4 (minimum) | 1.92 s |
| 64 (maximum) | 30.7 s |

During a short tunnel gap a large value keeps the call alive; a small one releases a dead channel quickly. ETCS runs its own supervision above this, so the two timers must be tuned together. `DERIVED`

A group call **listener** whose link fails does not end the call: it returns to idle mode, selects a cell and can rejoin through late entry.
