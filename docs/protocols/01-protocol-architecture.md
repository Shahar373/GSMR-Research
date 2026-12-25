# Protocol architecture

How to read the documents in this folder:

- A tag such as `PDA-LCH-007` points to an entry in the [evidence register](../../requirements/protocols/evidence-register.md),
  with its source, clause, confidence and verdict.
- **Text without a tag is explanation**: general background, written to make the tagged facts understandable. It has not been
  verified clause by clause and is not a requirement.
- Requirement words (must, prohibited, mandatory) are used only with a tag.
- MI, M, O and I are the four EIRENE categories: mandatory for interoperability, mandatory, optional, information (PDA-REL-006).

## GSM-R in one sentence

GSM-R is a **profile plus a service layer**, not a different radio protocol (PDA-ARC-006). It takes the ETSI GSM standard, selects
features such as group calls, broadcast calls, eMLPP, transparent data and GPRS, and adds railway applications on top
(PDA-ARC-004). The selection is written down in EN 301 515, which separates mandatory from optional specifications
(PDA-REL-001) and works together with TS 102 281 (PDA-REL-002).

## Hierarchy

```mermaid
flowchart TB
    subgraph RA["Railway operational logic"]
        OPS["Train control decisions, dispatcher procedures, emergency rules"]
    end
    subgraph RS["Railway service layer: EIRENE, UNISIG, UIC"]
        VOICE["Voice: REC, shunting, functional addressing, LDA, call confirmation"]
        DATA["Data: ETCS messages, EuroRadio safety layer, key management"]
    end
    subgraph CM["Connection management (layer 3)"]
        CC["CC"]
        SSX["SS"]
        SMS["SMS"]
        GCC["GCC"]
        BCC["BCC"]
        SM["SM (packet)"]
    end
    subgraph MMX["Mobility management (layer 3)"]
        MM["MM"]
        GMM["GMM (packet)"]
    end
    RR["Radio resource management (layer 3)"]
    subgraph L2["Data link (layer 2)"]
        LAPDM["LAPDm: signalling"]
        RLCMAC["RLC/MAC and LLC: packet"]
        RLP["RLP: non-transparent circuit data"]
    end
    subgraph L1["Physical layer (layer 1)"]
        LCH["Logical channels mapped on physical channels"]
        RF["Coding, bursts, TDMA, frequency bands"]
    end
    OPS --> VOICE & DATA
    VOICE --> CC & GCC & BCC & SSX
    DATA --> CC & SM
    CM --> MMX --> RR --> LAPDM
    SM --> GMM --> RLCMAC
    DATA -.->|"user data path, transparent"| LCH
    LAPDM & RLCMAC & RLP --> LCH --> RF
```

The arrow means "uses the service of". Two things in the figure are easy to miss:

1. **Signalling and user data are separate columns.** Traffic channels carry no CM, MM or RR signalling (PDA-ARC-001).
2. **The ETCS circuit-switched path does not pass through LAPDm.** LAPDm carries the signalling that sets up the call. The user
   data then runs on a traffic channel.

## Components

| Component | Purpose | Responsible for | Uses | Serves |
|---|---|---|---|---|
| Physical layer | Move bits over radio | Coding, timing, power, bands, multiplexing | radio | logical channels |
| Logical channels | Give each kind of information a suitable transport | Direction, timing, mapping | physical channels | layer 2, user data |
| Data link | Deliver frames between two adjacent entities | Framing, sequence, repetition, segmentation | logical channels | layer 3 |
| RR | Create, keep and release radio connections | System information, paging, notification, assignment, handover, group channel uplink | data link | MM, group calls |
| MM / GMM | Know where the user is, and who it is | Location, identity confidentiality (PDA-ARC-003), authentication procedures | RR or LLC | CM entities |
| CC | Point-to-point calls | Call states, bearer negotiation | MM connection | telephony, circuit data |
| GCC / BCC | Group and broadcast calls | State of each participant's call entity | MM and RR | VGCS / VBS |
| SS | Change or extend other services | Invocation, registration, USSD | CC or its own transaction | forwarding, UUS, Follow Me |
| SMS | Store-and-forward text | Control and relay protocols | MM or GMM | messages |
| SM | Packet sessions | PDP contexts (PDA-L3-005) | GMM | IP transport |
| Group Call Register | Hold the shape of each group call | Area, dispatchers and attributes, per MSC area (PDA-ARC-005) | none | MSC |
| Railway services | Turn telecom services into railway functions | Roles, areas, priorities, confirmation | all of the above | railway staff |
| EuroRadio | Safe end-to-end transport for ETCS | Authenticity and integrity of messages | circuit or packet bearer | ETCS |

Layer 3 is described as elementary procedures supplied by three sublayers: RR, MM and CM (PDA-ARC-002).

## Control plane, end to end

```mermaid
flowchart LR
    subgraph MS["Mobile station"]
        a1["CM"] --- a2["MM"] --- a3["RR"] --- a4["LAPDm"] --- a5["Layer 1"]
    end
    subgraph BTS
        b4["LAPDm"] --- b5["Layer 1"]
    end
    subgraph BSC
        c3["RR (most)"]
    end
    subgraph MSC["MSC / VLR"]
        d1["CM"] --- d2["MM"]
    end
    a5 <-->|Um| b5
    b4 <-->|"Abis"| c3
    c3 <-->|"A interface"| d2
```

The peers sit in different nodes: LAPDm ends at the base station, most of RR at the BSC, and MM and CM at the MSC. A statement about
"the network" should therefore say which node is meant.

## The packet column

```mermaid
flowchart LR
    subgraph MS2["Mobile station"]
        p1["IP"] --- p2["SNDCP"] --- p3["LLC"] --- p4["RLC/MAC"] --- p5["Layer 1"]
    end
    subgraph BSS2["BSS"]
        q4["RLC/MAC"] --- q5["Layer 1"]
    end
    subgraph SGSN
        r2["SNDCP"] --- r3["LLC"]
    end
    subgraph GGSN
        s1["IP"]
    end
    p5 <-->|Um| q5
    q4 <-->|Gb| r3
    r2 <-->|"Gn: GTP"| s1
```

LLC runs from the mobile to the SGSN (PDA-L2-011). That is why packet-domain ciphering covers a longer span than circuit-switched
radio ciphering (PDA-SEC-008).

## Who defines what

| Level | Body | Documents |
|---|---|---|
| Generic GSM and ASCI | 3GPP, published by ETSI | 42, 43, 44, 45, 22, 23 and 24 series |
| Selection for railways | ETSI TC RT | EN 301 515, TS 102 281, TS 103 169, TS 102 610, TS 103 328, TS 103 066 |
| Railway functions and system | UIC | EIRENE FRS and SRS, MORANE documents, SIM FFFIS, EuroRadio transmission FFFIS |
| Train control and EuroRadio | UNISIG, ERA | SUBSET-026, 037, 038, 093, 137, 146 |
| European legal force | EU, ERA | CCS TSI and its Appendix A |
| Successor | 3GPP, ETSI, UIC | FRMCS documents |

If a change request listed in TS 102 281 contradicts EIRENE, the EIRENE requirement applies (PDA-REL-003).

## Release view

"Which release is GSM-R?" has no single answer (PDA-REL-007). The baseline mixes:

- Release 99 texts as the general baseline;
- later change requests, applied to those texts through TS 102 281;
- a Release 4 core network option that explicitly does not replace the Release 99 baseline (PDA-REL-004);
- packet radio features referenced to at least Release 4 (PDA-DAT-007).

Details are in the [release applicability note](../../research/protocols/release-applicability.md).
