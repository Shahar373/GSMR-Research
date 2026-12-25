# Railway services

## Two layers of meaning

A railway emergency call is implemented with the generic voice group call service (PDA-RWY-001). That does not make them the same
thing. VGCS is a **bearer service**: a way to connect many people. The railway emergency call is a **railway service**: it adds a
priority, an area, a confirmation, a set-up time and a button (PDA-RWY-017). Most confusion in this field comes from mixing the two.

```mermaid
flowchart TB
    subgraph R["Railway service"]
        REC["Railway emergency call"]
        SH["Shunting communication"]
        FA["Functional addressing"]
        LDA["Location dependent addressing"]
        CONF["Confirmation of high priority calls"]
    end
    subgraph G["Generic GSM service"]
        VGCS & VBS & EM["eMLPP"]
        FM["Follow Me over USSD"]
        UUS["UUS service 1"]
        MO["Mobile originated call"]
    end
    REC --> VGCS & EM
    SH --> VGCS
    FA --> FM & UUS
    LDA --> MO
    CONF --> UUS
```

## Feature matrix: GSM and GSM-R

EIRENE categories: MI = mandatory for interoperability, M = mandatory, O = optional. Where no tag is given, the category was read
from Tables 2-1, 2-3 and 2-4 of EIRENE SRS 16.1.0.

| Feature | Generic GSM origin? | Railway addition | Generic status | EIRENE status | Maintained by |
|---|---|---|---|---|---|
| VGCS | Yes | Area and group definitions, options profile | Optional | MI (PDA-RWY-010) | 3GPP; profile ETSI TC RT, UIC |
| VBS | Yes | Same | Optional | M | Same |
| eMLPP | Yes | Fixed mapping of call types (PDA-RWY-006) | Optional | MI | Same |
| Railway emergency call | No, uses VGCS | Whole service (PDA-RWY-001) | – | MI (PDA-RWY-003) | UIC |
| Shunting emergency call | No, uses VGCS | Second type of emergency call (PDA-RWY-002) | – | MI as part of REC | UIC |
| Enhanced REC | No | Sectors inside the call area (PDA-RWY-011) | – | O | UIC, ETSI |
| Shunting mode | No, uses VGCS | Roles, link assurance signal (PDA-RWY-013) | – | **Conflict**: MI in SRS, O in FRS (PDA-RWY-004) | UIC |
| Functional addressing | Mechanism yes, purpose railway (PDA-NUM-001) | Roles as numbers | Not to be offered in standard public operation (PDA-NUM-002) | MI | 3GPP for Follow Me; UIC |
| Location dependent addressing | Routing by cell is generic call handling | Functions, short codes, controller areas | – | MI (PDA-NUM-005) | UIC |
| Functional number presentation | UUS is generic (PDA-RWY-008) | Content and coding (PDA-RWY-009) | UUS optional | MI (PDA-NUM-007) | ETSI TS 102 610, UIC |
| Confirmation of high priority calls | UUS is generic | Whole service (PDA-RWY-007) | – | MI for REC (PDA-RWY-022) | UIC |
| Link assurance signal | No | Whole feature | – | Part of shunting | UIC |
| Multiple driver communications | Conference is generic | Behaviour in one train | – | MI (PDA-RWY-003) | UIC |
| Closed user groups | Yes | Extra protection where public access exists (PDA-SEC-022) | Optional | O | 3GPP |
| SMS | Yes | None | – | O | 3GPP |

**Network and terminal categories differ.** The matrix shows the network view of the SRS. For cab radios, the FRS makes reception of
broadcast calls and the text message service mandatory for interoperability (PDA-RWY-029). Both can be true at once: a radio must be
ready for a service that a network may leave out.

## Service by service

### ASCI

*Advanced Speech Call Items* is the collective name for VGCS, VBS and eMLPP. They are generic GSM features. The stage 1 texts name
railways only as an example (PDA-ASC-001, PDA-ASC-002), and all are still carried in Release 19 (PDA-ASC-010).

### VGCS and VBS

| | VGCS | VBS |
|---|---|---|
| Direction | One talks at a time, the right to talk moves | One talks, all others listen |
| Uplink | Requested and granted; target under 300 ms (PDA-ASC-004) | Originator only |
| Railway use | REC, area calls, shunting | Announcements |

- **Components.** Mobiles, base stations, anchor and relay MSCs, Group Call Register, dispatchers.
- **Railway profile.** TS 103 169 lists which options are needed for interoperability. Two generic options, *Uplink Reply* and
  *Notification Response*, must not be used for interoperability functions (PDA-ASC-008; tested as an option, PDA-ASC-011), probably because a mixed fleet could not
  rely on them. The reason is our reading.
- **Terminals.** All EIRENE mobiles support both, except ETCS data radios (PDA-RWY-016).
- **Codec.** AMR is not suitable for these calls (PDA-RWY-023). A network can therefore be modern in point-to-point speech and still
  use older codecs in group calls.
- **Confidentiality** on the radio path is optional in the generic service (PDA-ASC-005).

### eMLPP and priority classes

There are at most seven levels: two for network-internal use within one MSC, five for subscription (PDA-ASC-003). EIRENE maps
railway call types to the five:

| Level | EIRENE use (abridged) |
|---|---|
| 0 | Railway emergency |
| 1 | Control-command, safety |
| 2 | Public emergency, high priority calls, group calls started by drivers in an area |
| 3 | Railway operation and control-command information |
| 4 | Railway information and all other calls |

The source for the table is EIRENE SRS 10.2.1 (PDA-RWY-006). A higher priority call must be able to pre-empt a lower one
(PDA-RWY-019). Two points deserve attention. An emergency voice call outranks train control data. And priority 0 is the highest
*subscription* level, below the two internal levels of the network.

### Railway emergency call

| Aspect | Requirement |
|---|---|
| Implementation | VGCS (PDA-RWY-001) |
| Types | Train and shunting (PDA-RWY-002), chosen automatically from the radio's mode (PDA-RWY-020) |
| Phases | Warning, information, termination (PDA-RWY-015) |
| Set-up time | Under 4 s, the shortest of all types (PDA-RWY-026), met in 95 % of cases (PDA-RWY-005) |
| Late entry | A train entering the area joins automatically (PDA-RWY-018) and gets the same warning (PDA-RWY-028) |
| Area and controllers | Fixed in the Group Call Register of the anchor MSC (PDA-RWY-021) |
| Opt-out | Not possible while operational (PDA-RWY-014) |
| Confirmation | Always, for later analysis (PDA-RWY-022) |

```mermaid
stateDiagram-v2
    [*] --> Quiet
    Quiet --> Warning: emergency button (fictional train "Heron 9")
    Warning --> Information: warning tone ends
    Information --> Terminated: authorised user ends the call
    Quiet --> Warning: another train enters the area later
    Terminated --> Confirming: each mobile reports receipt
    Confirming --> Quiet
```

The diagram shows one mobile. A call that is already in its information phase still gives a late entrant the warning first.

**Enhanced REC** answers a known weakness: a cell can cover parallel lines, so trains that are not affected stop too. It divides the
area into sectors (PDA-RWY-011). Networks must serve both kinds of mobile at once (PDA-RWY-025).

### Shunting

Shunting mode gives a small team a shared channel. Membership is limited by operating rules, not by technology (PDA-RWY-027): a
deliberate choice that puts availability first. A link assurance signal tells a driver who cannot see the route that silence does not
mean a broken link (PDA-RWY-013).

Whether shunting mode is mandatory for interoperability is unresolved. SRS 16.1.0 says MI, FRS 8.1.0 says optional, and the
difference was already there in the previous editions (PDA-RWY-004). The conflict concerns support by the network: for the cab radio
both documents say MI (PDA-RWY-030). The UIC cross reference table repeats the SRS and does not settle the question.

### Functional addressing

People call a **role**, for example "driver of train X", not a device (PDA-NUM-011).

```mermaid
sequenceDiagram
    participant D as Driver's radio
    participant N as Network
    participant F as Follow Me Function Node
    participant C as Controller
    D->>N: Register as "driver of Heron 9" (USSD)
    N->>F: Store role and device
    F-->>D: Confirmed
    C->>N: Call "driver of Heron 9"
    N->>F: Which device?
    F-->>N: This device
    N->>D: Call set-up
```

| Element | Fact |
|---|---|
| Mechanism | Follow Me, a generic specification written with railways in mind (PDA-NUM-001) |
| Public use | Must not be offered in standard public operation, because of its reduced security (PDA-NUM-002) |
| Registration | By USSD (PDA-NUM-006) |
| Storage | A function node, on the HLR platform or elsewhere (PDA-NUM-003) |
| Network realisation | Left to the implementation (PDA-NUM-008) |
| Translation | Call by call, between the functional number and the subscriber number (PDA-NUM-016) |
| Deregistration | By the associated subscription (PDA-NUM-010). Forced deregistration is a separate procedure with a notification (PDA-NUM-017) |
| Presentation | By UUS service 1 during set-up (PDA-NUM-007), as the full international number (PDA-NUM-013) |
| Presentation to fixed users | The link to the fixed network must carry the element too (PDA-NUM-014) |
| Presentation in emergency calls | Compressed on the radio, converted by the MSC for dispatchers (PDA-NUM-015) |

The generic Follow Me text also knows a supervisor who may change another user's registration. Real control strings are not
reproduced here on purpose.

### Location dependent addressing

A driver presses "controller" and reaches the controller responsible for that place. At minimum this uses short codes and routing by
cell (PDA-NUM-005), so its precision is that of the radio cell (PDA-NUM-004). Better location sources can improve it.

Consequence: near a boundary the "right" controller depends on which cell serves the train, not on where the train is. That is an
architectural limit and not a fault.

### Numbering, groups and SIM

- The numbering plan combines a call type with a functional or geographic part. EIRENE notes that the network is not fully private
  (PDA-NUM-012), so it must fit public numbering rules.
- A group call is identified by area plus group identity. Generic length rules differ between releases (PDA-ASC-007).
- Membership lives in three places: **entitlement** in the subscription, a **list on the SIM**, and the **area** in the Group Call
  Register. All three must match for a call to be heard.
- The railway SIM profile fills generic files for group calls, broadcast calls and priority, and adds a file for functional numbers
  (PDA-RWY-012). A railway SIM is a GSM SIM with a railway profile.

Actual group identities, codes and access point names are omitted on purpose.

### Dispatchers

Dispatchers are known to the network as identified fixed or mobile users and join group calls by standard links (PDA-ASC-006).
The generic group call protocol does not cover them (PDA-L3-004). ETSI TS 103 389 addresses a SIP-based interface between the
switching subsystem and fixed terminals; it is in the catalogue but was not analysed.

### Redundancy

RANFlex lets base stations use several MSCs. Group calls assume one anchor for each area, so the combination needs further
enhancements (PDA-RWY-024). It is a good example of a generic improvement that does not transfer directly.

## How the requirements evolved

| Stage | What changed |
|---|---|
| Release 96 to 99 era | ASCI added to generic GSM |
| MORANE project and EIRENE | Railway functions specified on top |
| EN 301 515 | One list of mandatory and optional specifications |
| TS 102 281 | Later corrections applied to the old baseline |
| TS 103 169 | Options of ASCI fixed for interoperability |
| EIRENE FRS 8 / SRS 16 | Enhanced REC, packet mode for ETCS |
| FRMCS | Mission-critical services in place of ASCI (PDA-FRM-002) |

The first two rows are general background and were not checked in a primary source.
