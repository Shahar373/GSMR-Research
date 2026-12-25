# 4. Data and ETCS communication

## The chain

<!-- diagram: etcs-communication.mmd -->
```mermaid
flowchart LR
    subgraph TRAIN["Train"]
        APP1["ETCS on-board<br/>application"] --- SFM1["EuroRadio<br/>safety layer"] --- CFM1["EuroRadio<br/>communication layer"] --- MT["EDOR<br/>mobile terminations"]
    end
    subgraph NET["GSM-R: not trusted for safety"]
        CS["Circuit mode<br/>BTS, BSC, MSC"]
        PS["Packet mode<br/>BTS, PCU, SGSN, GGSN"]
    end
    subgraph TRACK["Trackside"]
        CFM2["EuroRadio<br/>communication layer"] --- SFM2["EuroRadio<br/>safety layer"] --- APP2["RBC<br/>application"]
    end
    MT --> CS --> CFM2
    MT --> PS --> CFM2
    SFM1 -. "end-to-end safety protection" .- SFM2
```

**Safety is end to end.** The network is treated as an open transmission system in the sense of EN 50159 [SUBSET-037-2, 4.1.1]. GSM-R may lose, delay or corrupt data; the safety layer detects this and the train reacts safely. GSM-R therefore determines **availability**, not safety. A poor network stops trains; it must not cause a collision.

## EuroRadio layers

SUBSET-037 v4.0.0 has three parts [SUBSET-037-1, 3.2]:

| Part | Content |
|---|---|
| 037-1 | Communication layer for circuit mode (HDLC and transport protocol) and packet mode (TCP/IP with an adaptation layer) |
| 037-2 | Safety layer: peer authentication, message authentication code, connection supervision |
| 037-3 | Communication layer for FRMCS |

Only the peer protocol between the two sides must match for interoperability; internal interfaces are free. The protection concepts are the subject of Phase 8.

## Circuit-switched data

The EDOR sets up a data call to the RBC and keeps it while it is under control of that RBC. The bearer is **transparent**: no retransmission by the network, constant delay, residual errors passed on. Correction happens end to end instead: the EuroRadio communication layer uses HDLC with selective retransmission [SUBSET-037-1, 6.3.2]. This explains the requirement for error-free periods below, which SUBSET-093 defines as the time to repeat damaged data [SUBSET-093-V2, 6.3.6.4].

Which rates are mandatory is not consistent between documents ([DISC-07](../00-foundation/discrepancies.md)): the EIRENE table marks only asynchronous transparent **4.8 kbit/s** as MI [EIRENE-SRS, Table 2-2], while the older SUBSET-093 v2.3.0 requires 4.8 and 9.6.

Cost: one time slot per train for the whole session. At a large station with many trains, capacity becomes the limit. This was the reason to add packet mode.

### Quality of service

From SUBSET-093 **v2.3.0**. Version 4.0.0 has replaced it and was not obtained; confirm the figures there before any use.

| Parameter | Limit | Clause |
|---|---|---|
| Establishment delay | < 8.5 s (95 %), ≤ 10 s (100 %) | 6.3.2.3 |
| Establishment error ratio | < 10⁻² | 6.3.3.6 |
| End-to-end delay, 30-byte block | ≤ 0.5 s (99 %) | 6.3.4.3 |
| Connection loss rate | < 10⁻² per hour | 6.3.5.4 |
| Transmission interference | < 0.8 s (95 %), < 1 s (99 %) | 6.3.6.3 |
| Error-free period | > 20 s (95 %), > 7 s (99 %) | 6.3.6.5 |
| Network registration | ≤ 30 s (95 %), ≤ 35 s (99 %) | 6.3.7.2 |

These are end-to-end values at the service interface, not radio values. [Radio chapter 8](../02-rf-physical-layer/08-handover-and-mobility-performance.md) connects them to handover.

## Packet-switched data

With GPRS or EDGE several trains share a time slot, and an ETCS connection becomes a TCP connection [TS-103328]. The EDOR needs [EIRENE-SRS, 16.3]:

- circuit **and** packet mode, both MI;
- mobile class B, IPv4, at least four PDP contexts;
- discontinuation of the data flow below 1.5 s (95 %) and 2 s (99 %).

Network features required for this use [TS-103328, 5.1.10]:

| Feature | Network |
|---|---|
| CS-1 and CS-2 | Mandatory |
| CS-3, CS-4, EDGE MCS-1 to MCS-9 | Optional (mandatory in the mobile) |
| Network assisted cell change (NACC) | Mandatory |
| Extended uplink TBF, delayed downlink TBF release (0 to 20 s) | Mandatory |
| Re-routing of LLC frames inside a network service entity | Mandatory |
| RAN information management | Optional |

The last lines all serve one goal: keep the radio connection ready and shorten the gap when the train changes cell. In packet mode the **mobile** reselects the cell, without the network-controlled handover of circuit mode, so cell-change gaps are the critical item.

Packet mode is optional for a network but mandatory in the EDOR. A train is thus ready for both.

## Other uses

Point-to-point data also carries automatic train operation (ATO), key management and diagnostics. When traffic types share the packet domain, ETCS has to be protected by QoS profiles [EIRENE-SRS, 10.8]. ETCS subscribers must not have group call capability [EIRENE-SRS, 16.3.8], so that an ETCS modem is never drawn into a voice group call. `DERIVED` for the reason; the rule itself is `VERIFIED_PRIMARY`.
