# 3. Voice services

## What is mandatory

The letters are those of EIRENE: MI (interoperability), M, O.

| Service | Class | Source | Origin |
|---|---|---|---|
| Point-to-point telephony | MI | [EIRENE-SRS, Table 2-1] | GSM |
| Public emergency call (112) | M | same | GSM |
| Voice group call service, VGCS | MI | same | ASCI |
| Voice broadcast service, VBS | M; not marked MI for the network | same; see [DISC-05](../00-foundation/discrepancies.md) | ASCI |
| Short messages | O | same | GSM |
| Priority and pre-emption, eMLPP | MI | [EIRENE-SRS, Table 2-3] | ASCI |
| User-to-user signalling 1, USSD, Follow Me, multi-party, hold, waiting, line identification | MI | same | GSM |
| Functional addressing, location dependent addressing, multi-driver calls, railway emergency call | MI | [EIRENE-SRS, Table 2-4] | Railway |
| Shunting mode | MI in the SRS, O in the FRS ([DISC-22](../00-foundation/discrepancies.md)) | [EIRENE-SRS, Table 2-4], [EIRENE-FRS, 2.5.2] | Railway |
| Enhanced railway emergency call, eREC | O | same | Railway |

Speech in group and broadcast calls uses full or half rate; EIRENE states that AMR is not suitable for them [EIRENE-SRS, 2.3.2].

## VGCS and VBS

| | VBS | VGCS |
|---|---|---|
| Who may talk | Only the originator | Any member, one at a time |
| Uplink | Used by the originator | Requested, granted, released |
| Typical use | Announcement | Emergency call, shunting, maintenance |

For readers who know DMR or P25: a VGCS call resembles a trunked group call, with these differences. The channel is shared per cell but coordinated by one switch for the whole area, the caller begins on a normal duplex channel and is then moved, and dispatchers have their own full-duplex line into the bridge.

### Life of a group call

<!-- diagram: group-call-sequence.mmd -->
```mermaid
sequenceDiagram
    participant O as Originator
    participant N as BSS
    participant A as Anchor MSC and GCR
    participant L as Listeners
    participant D as Dispatcher
    O->>N: Request channel, call set-up with group ID
    N->>A: Set-up
    A->>A: Look up area, cells, priority, dispatchers
    A->>N: Set up one channel in each cell
    N-->>L: Notification with channel description, repeated
    A->>D: Call dispatcher on a normal line
    L->>L: Tune to the group channel, receive only
    O->>N: Release uplink
    N-->>L: Uplink free
    L->>N: Uplink request on the group channel
    N->>A: Uplink request
    A-->>N: Uplink granted to one talker
    Note over A,L: Ends by originator, entitled dispatcher or inactivity
```

This is a conceptual service view based on [TS-100933, 4.2]. Message names and formats belong to Phase 5.

Points that are easy to get wrong:

- **Late entry works by repetition.** The notification is repeated for as long as the call lasts, so that a mobile entering the area can join.
- **The notification channel is part of the common control channel**, on blocks reserved for access grants. It does not take an SDCCH as cell broadcast does ([DISC-04](../00-foundation/discrepancies.md)).
- **The uplink request is sent on the group channel**, with bursts coded like random access bursts, not on the RACH of the cell ([DISC-06](../00-foundation/discrepancies.md)).
- **Listeners are anonymous.** The standard notes that a mobile in group receive mode cannot be authenticated unless it had a dedicated connection before [TS-100933, 4.2.2.1].
- **Group ciphering exists as an option** but is not required for interoperability [TS-103169, 4].

### Options fixed for interoperability

The GSM documents leave many ASCI options open. ETSI chose among them [TS-103169, Table 1]:

| Option | Required for interoperability |
|---|---|
| Notification with channel description | Yes |
| Notification without channel description | No |
| Notification on the paging channel | No |
| Notification inside ongoing calls | Yes |
| Paging into ongoing group calls | Yes |
| Fast call set-up, including Immediate Setup 2 with originator-to-dispatcher information | Yes (Immediate Setup 2 depends on the MSC release indication) |
| Uplink reply | No; EIRENE forbids it for interoperable functions [EIRENE-SRS, 2.7.3] |
| VGCS ciphering | No |

## Railway emergency call

A railway emergency call is a VGCS call with the highest priority to a predefined group and area: group ID 299 for trains and 599 for shunting [EIRENE-SRS, 13.2.2, 13.4.1].

- **Set-up time:** under 4 s in 95 % of cases, and 99 % within 6 s [EIRENE-FRS, 3.4]. The SRS divides this into less than 2.5 s for the network, 750 ms for the cab radio and 500 ms for the controller equipment [EIRENE-SRS, 3.4.5, Table 3-0].
- **Effect:** lower-priority calls are pre-empted, including those of listeners who are busy.
- **Confirmation:** after the call the mobiles report through user-to-user signalling, delayed at random and at priority 4, for later analysis. This applies to cab radios and to other mobiles [EIRENE-SRS, 13.5].
- **Enhanced version:** the optional eREC adds areas defined by sectors.

## Priorities

[EIRENE-SRS, Table 10-1], all MI:

| Level | Use |
|---|---|
| 0 | Railway emergency calls |
| 1 | Control-command, safety (ETCS) |
| 2 | Public emergency, high-priority calls, and group calls between drivers of one area **started by a driver** (started by a controller: level 3) |
| 3 | Railway operation, and control-command information |
| 4 | Railway information and all other calls |

ETCS sits **below** the emergency call. An emergency call may therefore pre-empt an ETCS connection if no other channel is left. Channel dimensioning has to prevent that case. `DERIVED`

## Addressing

**Functional addressing.** The network keeps a register that maps a functional number, such as "driver of train 1234", to the subscriber who holds the role now. Mobiles register with the GSM Follow Me service over USSD [EIRENE-SRS, 11.3.2].

**Location dependent addressing.** A short code is routed according to where the caller is, primarily the cell [EIRENE-SRS, 11.7]. Cell borders do not match the borders of control areas, so routing by cell is approximate. Better location input is possible.

**Numbering plan** [EIRENE-SRS, Table 9-1]:

| Call type | Meaning |
|---|---|
| 1 | Short codes |
| 2, 3, 4 | Train, engine and coach functions |
| 50, 51 | Group and broadcast calls |
| 52 to 59 | Reserved for international, national and system use |
| 6 | Maintenance and shunting teams |
| 7 | Train controllers |
| 8 | Mobile subscriber numbers |
| 9 | Breakout and national use |
| 0 | Access to public or other GSM-R networks |
