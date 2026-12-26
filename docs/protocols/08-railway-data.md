# Railway data architecture

## Where each layer begins and ends

```mermaid
flowchart TB
    subgraph L["Railway operational logic"]
        OBU["On-board ETCS"]
        RBC["Radio Block Centre"]
    end
    subgraph S["Safety-related transport"]
        ER["EuroRadio safety layer"]
    end
    subgraph SEC["Communication security, ETCS over FRMCS"]
        TLS["TLS"]
    end
    subgraph CF["Communication functional module"]
        X224["Circuit mode: X.224, T.70, HDLC"]
        TCP["Packet mode: ALE, TCP, IP"]
        FCP["FRMCS: TCP, IPv6"]
    end
    subgraph NET["Network transport"]
        CSD["Circuit: MSC and fixed network"]
        PS["Packet: SGSN, GGSN, IP network"]
        F5["FRMCS transport"]
    end
    subgraph RAD["Radio transport"]
        TCH["TCH, transparent 4.8 kbit/s"]
        PDTCH["GPRS / EGPRS"]
        NR["5G radio"]
    end
    OBU & RBC --> ER
    ER --> X224 & TCP
    ER --> TLS
    X224 --> CSD --> TCH
    TCP --> PS --> PDTCH
    TLS --> FCP --> F5 --> NR
```

| Layer | Question it answers | Begins | Ends | Owner |
|---|---|---|---|---|
| Radio transport | Do bits cross the air interface? | Mobile | Base station | 3GPP |
| Network transport | Do they reach the other side? | Mobile | Fixed network edge | 3GPP, IETF |
| Communication module | Are they a connection with order and flow control? | On-board EuroRadio | Trackside EuroRadio | UNISIG |
| Communication security, FRMCS only | Is the peer genuine, and is traffic protected against outsiders? | TLS end point | TLS end point | UNISIG (SUBSET-146) |
| Safety layer | Is this message authentic and unaltered, so that it may be used for a safety decision? | On-board safety layer | Trackside safety layer | UNISIG (SUBSET-037-2) |
| Operational logic | May the train move, and how fast? | ETCS application | ETCS application | UNISIG, ERA |

These are separate responsibilities (PDA-ETC-009). The TLS layer belongs to the FRMCS branch: the application list in SUBSET-146 has
no entry for ETCS over GSM-R (PDA-SEC-024). EIRENE states the key boundary: **EuroRadio, not the radio network, ensures the
overall safety of the end-to-end transmission** (PDA-ETC-003).

## Components

| Component | Role |
|---|---|
| ERTMS | The European system: train control (ETCS) plus railway radio |
| ETCS Level 2 | Radio-based train control with full cab signalling, without required lineside signals (PDA-ETC-001) |
| On-board equipment | Supervises the train, exchanges messages with the RBC |
| RBC | Computer that composes messages for trains from trackside and on-board information (PDA-ETC-002) |
| EuroRadio | Safe connection between them |
| EDOR | ETCS data only radio |
| KMC | Manages EuroRadio keys (PDA-SEC-015) |

### EDOR

| Property | Evidence |
|---|---|
| At least two simultaneous ETCS connections | PDA-ETC-010 |
| Class B terminals in packet mode: attached to both domains, one service at a time | PDA-ETC-007 |
| No group or broadcast call capability | PDA-ETC-005 |
| Says so in its classmark | PDA-ETC-011 |

Two connections are needed at a handover between two RBCs. The explanation is ours; the number is from the source.

## Circuit-switched data

| Term | Meaning |
|---|---|
| CSD | Data over a circuit: a fixed share of the radio for the whole connection |
| Transparent | Constant rate and delay, variable errors (PDA-DAT-002) |
| Non-transparent | Errors repaired by repetition (RLP), so the delay varies |
| V.110 rate adaptation | Fits terminal rates into the network's rates; split between radio and MSC interface texts (PDA-DAT-009) |
| BS25 | Asynchronous 4.8 kbit/s, the EuroRadio bearer, used in transparent mode (PDA-DAT-001); also the only circuit bearer required by SUBSET-093 v4.0.0 (PDA-DAT-017) |

**Why transparent?** The network does not repeat anything, so the delay stays predictable. Repetition happens end to end instead: the
EuroRadio data link layer repeats unacknowledged frames (PDA-DAT-018). The sources read describe this division of work; they do not
state why it was chosen.

**A release trap.** From Release 99 the generic standard no longer requires networks to offer these bearer services (PDA-DAT-003).
ETCS still needs one of them. Buying "a standard GSM network of a later release" therefore does not provide the ETCS circuit bearer
(PDA-DAT-004).

## Packet-switched data

| Topic | Rule | Evidence |
|---|---|---|
| Radio link control | Acknowledged: radio errors are repaired locally | PDA-DAT-005 |
| Logical link control | Unacknowledged: no second repair layer | PDA-DAT-005 |
| EGPRS | Must be supported by the network under TS 103 328 | PDA-DAT-006 |
| Release reference | At least Release 4, A/Gb mode | PDA-DAT-007 |
| Access point | One dedicated to ETCS | PDA-ETC-006 |
| Guaranteed bit rate profile | Only on the ETCS access point | PDA-ETC-012 |
| Other applications | Strictly separated by QoS profile | PDA-DAT-008 |
| Network side | Packet mode is optional in SUBSET-093 | PDA-DAT-013 |

The two layers divide the work: one repairs, the other does not repeat the repair. TCP above them is a third mechanism, so parameters
have to be tuned together.

Packet mode exists because capacity is scarce at large stations: circuit mode holds a channel even when nothing is sent.

## Published quality requirements

From SUBSET-093 v4.0.0. ERA lists the document among the informative specifications of the application guide (PDA-REL-014). A
mandatory document, SUBSET-037-1, refers to it for the network requirements (PDA-REL-015).

Circuit mode:

| Attribute | Requirement | Relates to | Evidence |
|---|---|---|---|
| Connection establishment delay | ≤ 10 s (99 %) | Availability at start | PDA-DAT-010 |
| Connection loss rate | ≤ 0.01 per hour | Reliability | PDA-DAT-011 |
| End-to-end transfer delay | ≤ 0.5 s (99 %) | Latency; block size **28 or 30 octets, the document contradicts itself** | PDA-DAT-012, PDA-DAT-020 |
| Movement authority violation rate | ≤ 0.01 per hour | Service quality | PDA-DAT-015 |
| Registration delay | ≤ 35 s (99 %) | Recovery | PDA-DAT-016 |

Packet mode, each at 99 %:

| Attribute | Requirement | Evidence |
|---|---|---|
| Service setup, attach, context activation, name lookup | ≤ 35 s, 5 s, 3 s, 3 s | PDA-DAT-030 |
| Round trip of a transaction, 100 octets from the train | ≤ 2.6 s | PDA-DAT-031 |
| Same, 320 or 560 octets from the trackside | ≤ 3.0 s or 3.5 s | PDA-DAT-031 |

**What changed from v2.3.0.** Separate limits for interference and error-free periods (PDA-DAT-023) were replaced by the movement
authority violation rate (PDA-DAT-024). They survive only as auxiliary parameters of the test method (PDA-DAT-025). The effect on older
conclusions is in the [reconciliation](15-foundation-reconciliation.md).

These are requirements. Whether any real network meets them was not examined (PDA-DAT-014).

| Quality | Main means |
|---|---|
| Reliability | Coverage margin, acknowledged RLC in packet mode |
| Latency | Transparent bearer, guaranteed bit rate |
| Availability | Overlapping coverage, two radios on board, redundant MSCs |
| Interoperability | Only peer interfaces are mandatory; internal service interfaces are not (PDA-ETC-008) |

The table of means is explanatory.

## FRMCS

FRMCS changes the structure more than the radio:

```mermaid
flowchart TB
    A["Application stratum: ETCS, voice, others<br/>outside FRMCS"] --> B["Service stratum: 3GPP mission-critical framework"]
    B --> C["Transport stratum: 5G and other access"]
```

| Topic | Fact | Evidence |
|---|---|---|
| Structure | Service and transport strata, applications outside | PDA-FRM-001 |
| Voice and data services | Based on the 3GPP mission-critical framework, instead of ASCI | PDA-FRM-002 |
| Core | Includes a 5G core | PDA-FRM-003 |
| Goal | Strata evolve independently | PDA-FRM-007 |
| EuroRadio | IPv6 required, IPv4 for further study | PDA-FRM-006 |
| Interworking | Own reference point and specification | PDA-FRM-005 |
| Services covered by interworking | Group, emergency group and point-to-point calls, text. ETCS data is not listed | PDA-FRM-010 |
| From GSM-R to FRMCS on the move | On-board procedure in TS 103 765-3, not in the system architecture | PDA-FRM-012, PDA-FRM-009 |
| Assumption during transition | One system at a time for all applications of a train | PDA-FRM-013 |
| From FRMCS back to GSM-R, train protection | An EDOR registers in the GSM-R network | PDA-FRM-014 |
| From FRMCS back to GSM-R, voice | The call ends, functional numbers are registered again, users call again | PDA-FRM-015 |
| Voice and train protection | Change separately in SRS 2.1.0; voice by a manual switch | PDA-FRM-016 |
| GSM-R to FRMCS in SRS 2.1.0 | Required of the on-board FRMCS after a trigger | PDA-FRM-018 |
| Maturity of v1.0.0 | Parts marked "to be completed" | PDA-FRM-004 |
| Status of v2.1.0 | Minimum set for validation; V3 is meant for the TSI | PDA-FRM-017 |
| Regulatory use | ERA notes the set is not complete for tendering on-board equipment | PDA-FRM-008 |

**An open point.** TS 103 765-3 assumes one system at a time for the whole train, while SRS 2.1.0 lets voice and train protection
change at different moments. The clauses read do not explain how the two fit together
([question 6](12-open-questions.md)).

What stays the same is instructive: the safety layer is again above the network and does not trust it. That is why the radio can be
replaced at all.

| Concept | GSM-R | FRMCS |
|---|---|---|
| Group communication | VGCS in the network | Mission-critical service above the network |
| Priority | eMLPP level | QoS and priority policies |
| Role addressing | Follow Me and functional numbers | Role management in the service stratum |
| ETCS transport | BS25 or GPRS | IP over 5G |
| ETCS data protection | Radio or LLC ciphering if used, plus safety code | TLS end to end plus safety code |

The comparison is a conceptual mapping, not a statement of equivalence.
