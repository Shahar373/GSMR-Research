# Technical report, Phase 3: logical channels

What the phase set out to do, what it found, and how far the results carry. Clauses are in the chapters.

## 1. Question and method

Phase 3 asks which information travels on which part of the air interface, and what group calls change. It uses the Release 1999 texts that EN 301 515 names, corrected by the change requests that TS 102 281 lists, with EIRENE above both. Three steps preceded the chapters:

1. The findings of the two other research sessions were [compared with the primary texts](../00-foundation/cross-session-reconciliation.md).
2. A [register of change requests](../00-foundation/change-request-applicability.md) was built, so that statements from 03.68, 04.18 and the group receive part of 03.22 could be checked against later corrections.
3. The mapping tables of 05.02 were turned into an [offline model](../../simulations/gsmr_lab/logical_channels.py) that counts frames. It processes no signal and no message.

## 2. Results

| Question | Answer | Chapter |
|---|---|---|
| RQ-3-01 Where can the NCH be? | On slot 0 only, in combinations iv and v, on a contiguous run of blocks reserved for access grants. 28 positions exist; three on a combined slot | [2](02-channel-combinations.md) |
| RQ-3-02 Which channels does each service use? | Step tables for telephony, talker, listener, dispatcher, circuit data and packet data | [3](03-services-step-by-step.md) |
| RQ-3-03 What if a notification lacks the channel description? | Each listener needs its own connection first. Time and silence on the uplink are lost, and railways exclude this case for interoperable calls | [4](04-notification.md) |
| RQ-3-04 How is the uplink shared? | Free and busy messages on the FACCH; access bursts on the group channel itself; grant, then identification | [5](05-group-channel.md) |
| RQ-3-05 How does a listener learn of other events? | Over the FACCH and SACCH of the group channel, because it has only one receiver | [4](04-notification.md) |
| RQ-3-06 What does the register hold? | Cells, relay MSCs, dispatchers, codecs, cipher data, priority and a time limit. A cell learns only the call reference, the channel type and possibly priority and cipher data | [5](05-group-channel.md) |

## 3. What is specific to railways

GSM-R adds **one** logical channel to a normal GSM cell, and even that one is standard 3GPP. The railway documents choose among options: always describe the channel, repeat emergency calls to people who are in other calls, page into group calls, give listeners the data of neighbour cells. [Chapter 6](06-classification.md) separates generic, railway, optional and release-dependent parts.

## 4. Findings that matter later

**The network does not know its listeners.** They cannot be handed over, counted or asked whether they hear. This one fact explains almost every special rule in the area.

**Cell changes are the critical moment for a listener.** The mobile must find the call again by itself. The basic limit is 8 s of lost speech in 95 % of cases, stated for call areas of adjacent cells only. With the optional neighbour information it is 300 ms. Across a border between location areas the listener must leave the call for a location update, and no separate limit was found for that (RQ-3-09).

**A missing or wrong NCH raises no alarm in the procedures.** Mobiles behave as if there were no group call. For an emergency call, the NCH of each cell and the cell list in the register are therefore safety-relevant *planning data*, although GSM-R itself is not a safety system.

**The baseline text alone misleads.** Several sentences about notification in the Release 1999 texts are changed by listed corrections. Example: paging reorganisation is announced on the SACCH, not on the FACCH.

**One NCH block is normally enough.** It can repeat about eight running calls within one second when channels do not hop.

## 5. Disagreements that remain

| | |
|---|---|
| [DISC-24](../00-foundation/discrepancies.md) | Wait 1 s, or report rejection at once, after losing an uplink request |
| [DISC-29](../00-foundation/discrepancies.md) | Who starts a new connection after a cell change without channel description |
| [DISC-30](../00-foundation/discrepancies.md) | What a listener does first after losing the radio link |

## 6. Confidence and limits

- Layout and counts: high. Values typed in from the standard are compared with the model, and unused frames with a count made by hand.
- Procedures: good for the clauses cited. They were read in the baseline and compared with the clause lists of the changes; the full changed text was read only for some.
- Practice: unknown. No operator document was available on NCH dimensions, use of SYSTEM INFORMATION 10bis or planning checks.
- 04.68, 04.69, 08.08, 03.69 and the MAP documents have not been compared with their change requests (RQ-F-07). This should come before Phase 5.
- Nothing was measured, and nothing in the repository can receive or decode a signal.
