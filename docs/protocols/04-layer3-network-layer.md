# Layer 3: the network layer

"Network layer" is the GSM name for the signalling layer above the data link. It is not a network layer in the IP sense.

## Taxonomy

```mermaid
flowchart TB
    L3["Layer 3 signalling"] --> RR["RR: radio resources"]
    L3 --> MM0["Mobility"]
    L3 --> CM["Connection management"]
    MM0 --> MM["MM: circuit domain"]
    MM0 --> GMM["GMM: packet domain"]
    CM --> CC["CC: point-to-point calls"]
    CM --> SS["SS: supplementary services"]
    CM --> SMS["SMS: short messages"]
    CM --> GCC["GCC: group calls (ASCI)"]
    CM --> BCC["BCC: broadcast calls (ASCI)"]
    CM --> SM["SM: packet sessions"]
    SS --> USSD["USSD: free-form dialogue"]
    USSD --> FM["Follow Me, functional numbers"]
    CC --> UUS["UUS: user data inside call messages"]
```

GCC and BCC are ordinary members of the CM sublayer (PDA-L3-003). They are not a railway extension bolted on beside it.

## Protocol by protocol

| Protocol | Primary responsibility | Service model | Participants | Depends on | GSM-R use |
|---|---|---|---|---|---|
| RR | Radio connection, cell information, paging, notification, handover | Connection per mobile; shared channel for groups | Mobile, BSC (part in base station and MSC) | LAPDm, layer 1 | Fast group set-up, late entry, uplink control |
| MM | Location and identity (PDA-ARC-003) | One MM connection serves several CM users | Mobile, MSC/VLR, HLR | RR | Same as GSM |
| CC | Point-to-point call | Call states on both sides | Mobile, MSC | MM connection | Driver to dispatcher, ETCS circuit bearer |
| SS | Change other services | Call-related or independent | Mobile, MSC, HLR | CC or an MM connection | Priority, UUS, Follow Me |
| SMS | Store and forward | Control and relay layers (PDA-L3-008) | Mobile, MSC, service centre | MM or GMM | Optional |
| GCC | Voice group call | One network entity, many mobile entities | Mobiles, dispatchers, MSC, GCR | MM, RR | REC, area calls, shunting |
| BCC | Voice broadcast call | One talker, many listeners | As GCC | MM, RR | Announcements |
| GMM | Packet attach and location | Attach context | Mobile, SGSN | LLC, RLC/MAC | ETCS packet mode |
| SM | Packet sessions (PDA-L3-005) | PDP context | Mobile, SGSN, GGSN | GMM | IP path to the RBC |

## Conceptual states

| Protocol | States, simplified | Status |
|---|---|---|
| RR | idle, dedicated, group receive, group transmit, packet idle, packet transfer, dual transfer | Group receive applies only to mobiles that support listening (PDA-L3-014). Dual transfer is optional (PDA-L3-016) |
| MM | idle, with sub-states by update status; wait states during procedures; connection active | Explanatory |
| CC | null, initiated, proceeding, delivered, active, disconnecting | Explanatory |
| GCC | null, connection pending, initiated, active, present, connection requested, termination requested | Explanatory, checked against the TS 44.068 headings |
| GMM / packet mobility | A/Gb mode: IDLE, STANDBY, READY | PDA-L3-007 |
| SM | inactive, active pending, inactive pending, active, modify pending | PDA-L3-006 |

### Point-to-point call, simplified

```mermaid
stateDiagram-v2
    [*] --> Null
    Null --> Initiated: set-up sent
    Initiated --> Proceeding: network accepts the request
    Proceeding --> Delivered: called user is alerted
    Delivered --> Active: called user answers
    Proceeding --> Active: immediate answer
    Active --> Releasing: either side ends
    Initiated --> Null: rejected
    Releasing --> Null: released
```

### Group call participant, simplified

```mermaid
stateDiagram-v2
    [*] --> Null
    Null --> Present: notification received
    Present --> Listening: call joined
    Null --> Pending: user starts a call
    Pending --> Active: network connects
    Listening --> Talking: uplink granted
    Talking --> Listening: uplink released
    Active --> Listening: originator releases uplink
    Listening --> Null: call ends or user leaves area
    Talking --> Null: call ends
```

"Listening" and "Talking" combine GCC and RR behaviour for clarity. In the specifications, uplink control belongs to RR. The
contrast with the first diagram is the point: a listener never answers, and leaves without telling the network.

Dispatchers join through standard links (PDA-ASC-006), and the GCC specification does not define a dispatcher protocol
(PDA-L3-004).

## Supplementary services

Provision, that is, giving a subscriber a service, is administrative and causes no radio signalling (PDA-L3-009). A subscription can
therefore exist without leaving any trace on the air interface.

UUS service 1 carries user data inside call control messages, and the network normally does not interpret it (PDA-RWY-008). GSM-R
relies on this for functional numbers and call confirmation.

## Error handling and extension

Layer 3 is built to talk to peers from other releases:

| Mechanism | Effect | Evidence |
|---|---|---|
| Presence M, C or O | States what must be there, and when | PDA-L3-012 |
| Unknown element can be skipped | Its length can be inferred from its identifier | PDA-L3-010 |
| Comprehension required | Marks elements that must not be skipped | PDA-L3-011 |
| Faulty optional element | Treated as not present | PDA-L3-013 |

The philosophy is *tolerate what you do not know, reject what you must know*. One consequence matters for research: a receiver that
follows the rules **silently ignores** new information. If a tool shows no field, the field may have been absent, unknown to the
tool, or dropped as faulty.

## Release-dependent behaviour

| Topic | Change | Evidence |
|---|---|---|
| Group identity length | 1 to 6 digits in Rel-4 text, 1 to 8 digits in Rel-19 text. The longer form is also part of the railway baseline | PDA-ASC-007, PDA-REL-011 |
| ASCI specifications | Still published for Release 19 | PDA-ASC-010 |
| Ciphering of group calls | A later annex to the security specification; not in the Release 99 text of the railway baseline | PDA-ASC-009, PDA-REL-010 |
| Group call neighbour information | SI 10bis present in Rel-19, not in Rel-4 | PDA-SI-008 |

## Four different claims about a feature

These four are routinely mixed up. Evidence for one does not carry over to the next (PDA-MET-002).

| Claim | Meaning | Example for VGCS | Typical evidence |
|---|---|---|---|
| **Network capability** | The equipment could do it | The MSC software contains group call functions | Supplier documentation |
| **Configured feature** | The operator has set it up | A group call area exists in the Group Call Register | Network configuration |
| **Supported feature** | Network and mobile both offer it here and now | An NCH is defined in this cell; the mobile declares VGCS | Standards-defined indications |
| **Observed feature** | It was seen to happen | A group call took place | A record of the event |

```mermaid
flowchart LR
    A["Capability"] -->|"does not imply"| B["Configured"]
    B -->|"does not imply"| C["Supported here"]
    C -->|"does not imply"| D["Observed"]
    D ==>|"implies, at that place and time"| C
```

The mobile classmark shows how a signal can blur two of them: one value means "no capability **or** no notifications wanted"
(PDA-L3-015).
