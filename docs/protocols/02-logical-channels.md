# Logical channels

A **logical channel** is defined by what it carries. A **physical channel** is a timeslot on a sequence of frequencies. One physical
channel usually carries several logical channels in a fixed pattern, so "channel" in a requirement always needs to be read with care.

The generic specification sorts control channels into four categories: broadcast, common, dedicated and CTS (PDA-LCH-001). CTS
concerns a cordless variant and is not discussed further.

## Taxonomy

```mermaid
flowchart TB
    L["Logical channels"] --> T["Traffic"]
    L --> C["Control"]
    T --> T1["TCH speech"]
    T --> T2["TCH data"]
    T --> T3["PDTCH packet"]
    C --> B["Broadcast"]
    C --> K["Common control"]
    C --> D["Dedicated control"]
    B --> B1["FCCH"]
    B --> B2["SCH"]
    B --> B3["BCCH"]
    K --> K1["PCH"]
    K --> K2["RACH"]
    K --> K3["AGCH"]
    K --> K4["NCH: group and broadcast call notification"]
    D --> D1["SDCCH"]
    D --> D2["SACCH, associated"]
    D --> D3["FACCH, associated"]
    D --> D4["CBCH: cell broadcast"]
```

## Comparison matrix

Direction: DL = network to mobile, UL = mobile to network. "Layer 2 mode" uses U for
unacknowledged and A for acknowledged LAPDm (PDA-L2-015).

| Channel | Class | Purpose | Direction | Layer 2 mode | Main user | Presence in a cell | GSM-R note |
|---|---|---|---|---|---|---|---|
| FCCH | Broadcast | Frequency reference | DL | none | Layer 1 | Always | Same as GSM |
| SCH | Broadcast | Frame synchronisation and base station identity code (PDA-LCH-002) | DL | none | Layer 1, RR | Always | Same as GSM |
| BCCH | Broadcast | General information per base station (PDA-LCH-003) | DL | U | RR | Always | Same carrier, may point to an NCH |
| PCH | Common | Page mobiles (PDA-LCH-004) | DL | U | RR | Always | May also carry notifications |
| RACH | Common | Request a channel (PDA-LCH-005) | UL | none (PDA-L2-002) | RR | Always | Uplink access in group calls uses related bursts on the group channel |
| AGCH | Common | Assign a channel (PDA-LCH-006) | DL | U | RR | Always | Same as GSM |
| NCH | Common | Notify of group and broadcast calls (PDA-LCH-007) | DL | U | RR, GCC, BCC | **Optional**, generic | Central for REC reception |
| SDCCH | Dedicated | Signalling without a traffic channel | DL + UL | U, A | RR, MM, CM | Always | Carries registration by USSD |
| SACCH | Associated | Slow signalling beside a channel | follows its channel (PDA-LCH-008) | U, A | RR, SMS | With its channel | Carries SI 10 to all listeners of a group call (PDA-LCH-015) |
| FACCH | Associated | Fast signalling that borrows traffic capacity | follows its channel | U, A | RR, MM, CM, GCC | With its channel | Notifies users already in a call |
| CBCH | Broadcast use of an SDCCH | Cell broadcast messages (PDA-LCH-009) | DL | separate rules | SMSCB | Optional | Bearer for the optional sector check in enhanced REC |
| TCH speech | Traffic | Coded speech | DL + UL unless stated (PDA-LCH-010) | none | CC, GCC, BCC | On demand | One downlink shared by all listeners in a group call |
| TCH data | Traffic | Circuit-switched data | DL + UL | none or RLP | CC | On demand | Carries the ETCS circuit-switched bearer |
| PDTCH | Traffic | Packet data | DL or UL | RLC/MAC, LLC | GMM, SM, IP | If GPRS supported | Carries ETCS packet mode |

"Always" and "On demand" describe normal GSM operation and are explanatory. The tagged cells are verified.

## Notes by group

### Broadcast channels

- **Purpose.** Let a mobile find, synchronise with and evaluate a cell without transmitting.
- **Layer ownership.** FCCH and SCH belong to layer 1. The BCCH carries RR messages.
- **Service relationship.** Every service depends on them. No service is *delivered* on them.
- **GSM vs GSM-R.** The structure is the same. Differences are configuration.
- **Misunderstanding.** "The BCCH says which services the network has." It says how to use the cell. See
  [System Information](05-system-information.md).

### Common control channels

- **Purpose.** Reach a mobile that has no dedicated channel, or be reached by it.
- **Layer ownership.** RR.
- **Misunderstanding.** "Paging and notification are the same." Paging addresses a subscriber and expects an answer. Notification
  announces an ongoing group call to anyone entitled to it, and expects none.

### Notification channel

- Defined in the generic 3GPP channel specification for voice group and voice broadcast calls (PDA-LCH-007).
- If a cell defines no NCH, mobiles assume VGCS is not available **in that cell** (PDA-LCH-011). The sentence is in the Rel-4 text and
  was not found in the Release 99 edition.
- When an NCH is present, SI 1 must be broadcast. SI 1 is otherwise required only for frequency hopping (PDA-LCH-012).
- Notifications may also be sent on the PCH or the FACCH (PDA-LCH-013), so "no NCH message seen" is not "no group call".
- For GSM-R interoperability, notification **with** channel description is required. Notification without it is not, and neither is
  ciphering of group calls (PDA-LCH-014).
- **Misunderstanding.** "The NCH is a railway channel." It is an optional GSM channel that railways use.

### Dedicated and associated channels

- **Purpose.** Signalling for one mobile: set-up on SDCCH, then SACCH and FACCH beside the traffic channel.
- **Rule.** An associated channel always has the same direction as the channel it accompanies (PDA-LCH-008).
- **GSM-R.** The FACCH tells a driver who is already in a call that an emergency call has started. This matters because a mobile in
  dedicated mode does not listen to the NCH.
- **Misunderstanding.** "SDCCH means a call is being set up." It also serves location updating, SMS and supplementary services.

### Traffic channels

- **Purpose.** Carry user information only (PDA-ARC-001).
- **Direction.** Bidirectional, except variants defined as downlink only (PDA-LCH-010).
- **GSM-R.** In a voice group call the listeners share one downlink and compete for one uplink. This saves capacity and is the reason
  group calls scale to many trains.
- **Misunderstanding.** "A TCH means speech." The original ETCS bearer is data on a TCH.

### Group call channels

There is no separate "group channel" type. A group call uses a traffic channel with its associated channels, plus notification on
NCH, PCH or FACCH. A listening mobile is in *group receive mode*, without a dedicated channel of its own (PDA-L3-014).

```mermaid
sequenceDiagram
    participant D as Dispatcher
    participant N as Network
    participant A as Mobile A (idle)
    participant B as Mobile B (in a call)
    D->>N: Start group call (fictional group "Meadow")
    N-->>A: Notification on NCH
    N-->>B: Notification on FACCH
    A->>A: Enter group receive mode
    B->>B: Decide by priority
    Note over N,B: One shared downlink per cell
```

## Mandatory and optional support

| Element | Generic GSM | GSM-R profile |
|---|---|---|
| BCCH, CCCH, SDCCH, SACCH, FACCH, TCH | Part of basic operation | Same |
| NCH, group call channels | Optional: GCC and BCC support is optional on both sides (PDA-L3-001, PDA-L3-002) | Needed for VGCS, which is MI (PDA-RWY-010) |
| CBCH | Optional | Optional; the bearer if enhanced REC sector validation is used |
| PDTCH | If GPRS is offered | Needed for ETCS packet mode |
| TCH for BS25 data | No longer required from R99 (PDA-DAT-003) | Required for ETCS circuit mode (PDA-DAT-001) |

The last row shows the pattern of the whole study: the railway profile fixes choices that the generic standard leaves open or has
dropped.
