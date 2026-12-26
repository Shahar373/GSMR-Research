# 6. What is generic, what is railway, and what is still open

## Classification

**Generic GSM functions.** Frame structure, all 24 combinations, broadcast, paging, access grant, dedicated signalling, stealing, packet channels. EIRENE changes none of them.

**Functions for group calls (ASCI), used by railways.** The NCH; group receive and group transmit mode; uplink free, busy and access; notification on other channels; the group call register. Their specifications are generic 3GPP text. A public network may use them.

**Railway-specific requirements.** They select and tighten; they do not create channels.

| Requirement | Class | Source |
|---|---|---|
| Notification with a channel description | Required for interoperability | [TS-103169, 4] |
| No notification response and no uplink reply for interoperable functions | MI | [EIRENE-SRS, 2.7.3] |
| List number always sent; running calls repeated, recommended period below 1 s | Required; the 1 s is a recommendation | [TS-103169, 4] |
| Priority 0 repeated on the FACCH at intervals of 5 s or less | Required | [TS-103169, 4] |
| Paging into running group calls | Required | [TS-103169, 4] |
| SYSTEM INFORMATION 10 | Required | [TS-103169, 4] |
| Mobile's share of emergency call set-up below 750 ms | MI (cab radio) | [EIRENE-SRS, 5.5.28] |
| Speech lost at a cell change of a listener, in areas of adjacent cells only: below 8 s (95 %), 12 s (99 %) | M | [EIRENE-SRS, 3.3.7] |
| Emergency call set-up below 4 s in 95 % of cases | See the [voice chapter](../01-architecture/03-voice-services.md) | [EIRENE-FRS, 3.4.1] |

**Optional.** SYSTEM INFORMATION 10bis and 10ter, uplink reply outside interoperable functions, group encryption, reduced monitoring in the mobile, notifications on all access grant blocks, half-rate group channels, group numbers of eight digits, packet control channels.

**Dependent on the release.** See the next section.

**Not relevant.** ECSD, COMPACT and CTS channels, PNCH.

## NCH statements compared with the change requests

Each statement of this phase about the NCH and notification was looked up in the [clause index](../../standards/change-request-table.md).

| Statement | Baseline clause | Listed change | Result |
|---|---|---|---|
| Position code, 28 values | 04.18, 10.5.2.32 | None | Baseline text stands |
| Layout, slot 0, blocks B0 to B6 | 05.02, clause 7 | None: TS 102 281 lists no change for this document | Baseline text stands |
| Content of the list, bits per call | 04.18, 9.1.21a, 10.5.2.22c | 44.018-0438, -0269; -0453 (option) | -0438 and -0453 concern the FACCH message, whose length and content grow. No listed change edits 10.5.2.22c, so the count for the NCH stands |
| First three notifications, late entry | 03.68, 11.3.1.3 | 43.068-0008, -0013 | FACCH repetition added |
| Paging reorganisation is announced on the FACCH | 03.68, 11.3.1.3 | 43.068-0016 | **Baseline sentence is wrong for GSM-R**; SACCH |
| Reduced monitoring "may be used" | 04.18, 3.3.3.3 | 44.018-0032, -0033, -0034 | "Shall" for mobiles that want to save effort; mandatory support in the network |
| Listener in a new cell reads the NCH first | 04.18, 3.4.15.1.2.4.1 | 44.018-0032, -0033, -0035, -0036 | "Should" becomes "may" |
| Listener reads neighbour data from their BCCH | 03.22, 5.2.1, 5.2.2 | 43.022-0001; -0024 (option) | The network **shall** send SYSTEM INFORMATION 10; the BCCH is the fallback. With the option, no reading in the new cell |
| Paging message can carry a notification | 04.18, 3.3.3.1 | 44.018-0409 | Extended |
| Notification response | 04.18, 3.3.3.2, 3.3.3.4 | 44.018-0409 edits 3.3.3.2.2.4, which the baseline lacks | Uncertain (RQ-3-07); not used in interoperable functions |
| No NCH means no group calls in this cell | Not in the baseline | Only an unlisted change, 03.68-A027 | Not asserted here (RQ-3-07) |

The comparison rests on the cover sheets and the clause lists of the changes. The changed text itself was read for 43.022-0001 and -0024 and for the clauses quoted in this phase, not for every change.

## Unresolved disagreements

| Subject | Where | Effect on this phase |
|---|---|---|
| What happens to a mobile that asks for the uplink and loses | [DISC-24](../00-foundation/discrepancies.md), RQ-3-08 | Two behaviours are described side by side |
| Who starts the new connection after a cell change without a channel description | [DISC-29](../00-foundation/discrepancies.md) | None for interoperable functions, which do not use this case |
| What a listener does first after losing the radio link | [DISC-30](../00-foundation/discrepancies.md), RQ-3-11 | Both reactions are named |
| Status of unlisted changes that listed ones build on | RQ-3-07 | Two rows above |

## Railway reading of the results

Three points follow from the texts together. None of them is written in a standard as a sentence, so they are `DERIVED`.

1. **The listener is the weak spot.** The network has no knowledge of listeners, cannot hand them over and cannot tell whether they hear. Every railway addition in this area moves information *towards* the listener: list numbers, FACCH notifications, SYSTEM INFORMATION 10, 10bis.
2. **A wrong NCH configuration is silent.** It produces no alarm in the described procedures, and mobiles behave as if no group call existed. The cells of an area, the position code and the reserved blocks have to be verified by planning tools or drive tests.
3. **One NCH block is normally enough, and costs little** except on a combined control slot that reserved no block before: there it takes a third of the paging blocks.

## Limits of this phase

- Failure cases, encryption and message coding are left to Phases 4, 5 and 8.
- The dispatcher interface was only described from the radio side.
- 03.69 (broadcast calls), 04.68 and 08.08 were not compared with their change requests (RQ-F-07). TS 102 281 lists many changes to 08.08, including queuing and pre-emption of group channels.
- How often each option is used in real networks is not known.

The questions of this phase and their answers are in the [question list](../../research/questions/phases-3-to-11.md).
