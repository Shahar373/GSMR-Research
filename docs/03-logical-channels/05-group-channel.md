# 5. The group channel: talker, listener, dispatcher

Questions RQ-3-04, RQ-3-05 and RQ-3-06. The mechanisms are **ASCI** unless marked otherwise.

## Three positions

| | Talker | Listener | Dispatcher |
|---|---|---|---|
| Mode | Group transmit, or dedicated | Group receive | Ordinary call |
| Downlink | Muted against the own echo, opened when a dispatcher talks | Speech | Own connection |
| Uplink | Speech | Silent; access bursts when asking to talk | Own connection |
| Signalling | Acknowledged link on FACCH and SACCH | Receives unacknowledged messages only, never answers | Own link |
| Measurements and power control | As in a normal call | None reported | As in a normal call |
| Cell change | Handover by the network | **Own reselection** | As in a normal call |
| If the radio link fails | Uplink is released | Searches the channel positions it knows [TS-101503, 3.4.15.3], or goes to idle mode and reselects a cell [TS-100911, 5.2]; see [DISC-30](../00-foundation/discrepancies.md) | Own call ends |

[TS-100933, 7.2, 11.3.5], [TS-101503, 3.4.15], [TS-100930, 5.2].

Two rules make this work with many listeners. Everything meant for listeners is sent in the format without acknowledgement (UI), and listeners ignore every other format. A message for both the talker and the listeners must therefore be sent **twice** [TS-101503, 3.4.15.2.1.1].

## Asking to talk (RQ-3-04)

<!-- diagram: uplink-access.mmd -->
```mermaid
sequenceDiagram
    participant M as Listener who wants to talk
    participant B as Network, one cell
    participant A as Network, all cells of the call
    A-->>M: UPLINK FREE, repeated (FACCH)
    Note over M: Last FREE less than 480 ms ago,<br/>no BUSY since: uplink is free
    M->>B: UPLINK ACCESS, after a random 0 to 20 ms
    M->>B: repeated every 100 to 120 ms, same random number
    B->>M: VGCS UPLINK GRANT with this random number
    A-->>M: UPLINK BUSY to everybody
    M->>B: SABM with TALKER INDICATION: who I am
    B->>M: UA with the same content: collision resolved
    Note over M: Group transmit mode
    M->>B: Speech
    M->>B: UPLINK RELEASE
    A-->>M: UPLINK FREE, repeated
```

| Detail | Value | Source |
|---|---|---|
| Uplink counts as free | Last FREE less than 480 ms old and no BUSY since | [TS-101503, 3.3.1.2.1.1] |
| Waiting for a busy uplink | 1 s (T3128), then rejection | [TS-101503, 3.3.1.2.1.1, 11.1.1] |
| First request | Random delay 0 to 20 ms | [TS-101503, 3.3.1.2.1.2] |
| Repetition | 100 ms plus 0 to 20 ms, stops 480 ms after the first | same |
| Requests per attempt | 4 or 5 | `DERIVED` from the two values above |
| Next attempt | After 5 s without an answer (T3130), three attempts at most | same, 11.1.1 |
| Goal of the service | Uplink assigned in less than 300 ms under normal conditions | [TS-100925, 4] |

UPLINK ACCESS is an access burst: eight bits, three of them fixed for "somebody wants to talk", five random. It is coded like a RACH burst with the colour code of the cell, or with a separate uplink identity code if the network has given one. The railway profile does not require that code [TS-103169, 4].

The talker is identified only in the TALKER INDICATION. Until then the network knows a five-bit random number. Two mobiles that chose the same number both send their identity; the network repeats one of them, and the other recognises the collision and gives up. This is the ordinary contention resolution of GSM.

**What happens to those who lose** is described differently in two baseline documents. 04.18 rejects the request as soon as the grant goes to somebody else; 03.68 makes the mobile wait 1 s first. Release 19 waits. No listed change was found that decides for GSM-R: [DISC-24](../00-foundation/discrepancies.md), RQ-3-08.

**Railway choices** [TS-103169, 4]: the talker stays on the uplink of the group channel; moving the talker by handover, assignment or mode change is not required. The baseline permits it [TS-100933, 7.2].

## Uplink reply

The network can ask "is anybody here?" by a bit in UPLINK FREE. Each listener answers with two access bursts that do not identify it [TS-101503, 3.4.15.1.3]. An empty cell can then be switched off. **Option.** The listed changes that complete it (43.068-0151, 44.018-0683, -0986) are optional too, and for the interoperable railway functions it shall not be used [EIRENE-SRS, 2.7.3]. An emergency call is therefore transmitted in every cell of its area, listeners or not.

## Following the call into the next cell

The network does not know the listener, so the mobile must find its own way.

| Step | Channel | Source |
|---|---|---|
| 1. Which neighbours exist? | SACCH of the group channel: SYSTEM INFORMATION 5; until then the list from the BCCH | [TS-100930, 5.2.2] |
| 2. Which is better? | Own measurements, criterion C2 as in idle mode | [TS-100930, 5.1, 5.2.3] |
| 3. Read basic data of the new cell, **before** selecting it | BCCH: SYSTEM INFORMATION 1 and 3 | [TS-100930, 5.2.2] |
| 4. Is the call running there, and where? | NCH of the new cell | [TS-100930, 5.2.3] |
| 5. Continue | Group channel of the new cell | |

**Where the time goes.** The mobile "must have read" SYSTEM INFORMATION 1 and 3 of a cell before it selects that cell in group receive mode, and may drop up to 6 speech frames while it reads neighbour data [TS-100930, 5.2.2]. In a planned change the gap therefore starts with the search for the call on the NCH of the new cell. It grows when the mobile had no time to prepare, for example after a sudden loss of the old cell: SYSTEM INFORMATION 1 holds the NCH position and is sent only once in eight multiframes, or 1.9 s [TS-100908, 6.3.1.3]. `DERIVED` The limit of EIRENE, for call areas of adjacent cells only, is 8 s in 95 % of cases [EIRENE-SRS, 3.3.7].

Three messages shorten it step by step:

| Message on the group channel | Gives | Status for GSM-R |
|---|---|---|
| SYSTEM INFORMATION 5, 6 | Neighbour carriers, NCH status | Network "should" send them when the area has more than one cell [TS-101503, 3.4.15.2.1.2] |
| SYSTEM INFORMATION 10 | Reselection data of neighbours, so that the mobile need not leave the group channel to read them | **Release:** optional in the baseline, "shall" after the listed change 43.022-0001. **Railway:** required [TS-103169, 4]. See [DISC-20](../00-foundation/discrepancies.md) |
| SYSTEM INFORMATION 10bis, 10ter | Position of the same call in neighbour cells; steps 3 and 4 are skipped and the mobile moves directly | **Railway option, Release:** absent from the baseline texts. The listed optional changes assume these messages (43.022-0024) or correct them (44.018-0685); the change that created them is not listed. If both sides support it, the loss must stay below 300 ms (95 %) [EIRENE-SRS, 3.3.8 to 3.3.10] |

**A border between location areas is worse.** If the new cell belongs to another location area, the mobile leaves group receive mode and sets up a dedicated connection for the location update first [TS-100930, 5.2.3], [TS-100933, 11.3.5.1]. Only then can it read the notification and rejoin. None of the sources read here gives a separate time limit for this case; the EIRENE limit speaks only of areas of adjacent cells and does not mention location areas. Where the borders of location areas lie is therefore also a question for emergency calls. `DERIVED`

If the new cell does not notify the call, the listener has left the area and drops out silently [TS-101503, 3.4.15.1.4.1], [TS-100933, 11.3.4]. **The same happens if the NCH of that cell is wrongly configured.** Nobody is told, because the network never knew the listener. For an emergency call this makes a correct NCH in every cell a condition of availability. `DERIVED`

## The group call register (RQ-3-06)

**Per group and starting cell** [TS-100933, 8.1.1]: the group call reference to use, and whether this MSC is the anchor.

**Per group call reference** [TS-100933, 8.1.2]:

| Anchor MSC receives | Relay MSC receives | Reaches the radio side? |
|---|---|---|
| Cells of its own area | Cells of its own area | **Yes**, one request per cell |
| Relay MSCs | Identity of the anchor | No |
| Cipher algorithm and group key | | Yes, if used. Not required for railways |
| Permitted codecs | | Yes, as the channel type |
| Dispatchers to connect | | No |
| Dispatchers who may start, and who may end the call | | No |
| Time without speech before release | | No |
| Default priority | | Yes: in the notification |
| Flag: this call is running | The same | No |

What the base station system finally gets for each cell is short: the group call reference, a channel type, and possibly a priority and cipher data [TS-100933, 11.3.8]. The **group call reference** is an area number plus a group number, together at most eight digits, the group part one to six digits [TS-100933, 9.1]. Longer group numbers are an **option** of Release 7.

Changes that the reader has to add: static data and data of the running call are separated (43.068-0155), and the enquiry is specified in more detail (-0114, -0115). How the register is built, and how it is connected to its MSC, is not standardised [TS-100933, 5.1].

A mistake in the list of cells has the same effect as a wrong NCH: that cell stays silent. The list is planning data, programmed by the service provider [TS-100933, 8.1.2]. No clause was found that lets the network detect a missing cell.

Next: [classification and checks](06-classification.md).
