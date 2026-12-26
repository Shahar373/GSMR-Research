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

**Safety is end to end.** The network is treated as an open transmission system in the sense of EN 50159 [SUBSET-037-2, 4.1.1]. GSM-R may lose, delay or corrupt data. Two layers share the protection:

| Threat | Protected by |
|---|---|
| Corruption, forged origin | EuroRadio safety layer, through a message authentication code [SUBSET-037-2, 6.2.3.2.1.1] |
| Delay, wrong order, deletion, replay | The ETCS **application**. SUBSET-037-2 places this duty on it explicitly [SUBSET-037-2, Annex A, a] |

For train control, GSM-R thus mainly determines **availability**: a poor bearer delays trains, and the layers above have to keep that safe. How the train reacts to a lost connection depends on ETCS application rules (SUBSET-026), which were not available here. `DERIVED`

## EuroRadio layers

SUBSET-037 v4.0.0 has three parts [SUBSET-037-1, 3.2]:

| Part | Content |
|---|---|
| 037-1 | Communication layer for circuit mode (HDLC and transport protocol) and packet mode (TCP/IP with an adaptation layer) |
| 037-2 | Safety layer: peer authentication, message authentication code, error handling. Safe *monitoring* of the connection is expected from the application [SUBSET-037-2, Annex A, b] |
| 037-3 | Communication layer for FRMCS |

Only the peer protocol between the two sides must match for interoperability; internal interfaces are free. The protection concepts are the subject of Phase 8.

## Circuit-switched data

The EDOR sets up a data call to the RBC and keeps it while it is under control of that RBC. The bearer is **transparent**: no retransmission by the network, constant delay, residual errors passed on. Correction happens end to end instead: the EuroRadio communication layer uses HDLC with selective retransmission [SUBSET-037-1, 6.3.2]. This is why the quality figures below care about the length of a disturbance and the clean time after it, not about single bit errors: a movement authority still arrives in time when a disturbance of up to 5 s is followed by 7 s without errors [SUBSET-093-V4, 10.6.1.5].

The one bearer that must be available is asynchronous transparent **4.8 kbit/s** (BS25). EIRENE marks only this rate as MI [EIRENE-SRS, Table 2-2], and SUBSET-093 v4.0.0 says "The BS25 transparent bearer service shall be used" [SUBSET-093-V4, 6.2.1.1]. The older v2.3.0 also required 9.6 kbit/s; that requirement is gone ([DISC-07](../00-foundation/discrepancies.md)).

Cost: one time slot per train for the whole session. At a large station with many trains, capacity becomes the limit. This was the reason to add packet mode.

### Quality of service

From SUBSET-093 **v4.0.0** of 4 March 2022. ERA lists it in the Application Guide of the technical specification for interoperability and not among the mandatory specifications: the figures are informative in law, although the document itself says "shall". They apply to dedicated high-speed lines, high-capacity lines and urban railways; low-capacity lines may use less strict values [SUBSET-093-V4, 5.1.1.5].

| Parameter, circuit mode | v4.0.0 | Clause | v2.3.0, superseded |
|---|---|---|---|
| Connection establishment delay | ≤ 10 s (99 %) | 6.6.1.3 | < 8.5 s (95 %), ≤ 10 s (100 %) |
| Establishment error ratio | Deleted; late set-ups count in the row above | 6.6.2 | < 10⁻² |
| Transfer delay of one block | ≤ 0.5 s (99 %), 28 octets ([DISC-25](../00-foundation/discrepancies.md)) | 6.6.4.2 | ≤ 0.5 s (99 %), 30 octets |
| Connection loss rate | ≤ 10⁻² per hour | 6.6.3.2 | < 10⁻² per hour |
| Movement authority transmission violation rate | ≤ 10⁻² per hour | 6.6.5.4 | Did not exist |
| Transmission interference and error-free period | Replaced by the row above | | < 0.8 s (95 %), < 1 s (99 %); > 20 s (95 %), > 7 s (99 %) |
| Network registration delay | ≤ 35 s (99 %) | 6.6.6.2 | ≤ 30 s (95 %), ≤ 35 s (99 %), ≤ 40 s (100 %) |

A **violation** is a 250-octet movement authority that does not arrive within 12 s, when one is sent every 20 s [SUBSET-093-V4, 6.6.5.1, 6.6.5.2]. The limit assumes that the trackside allows these 12 s [SUBSET-093-V4, 6.6.5.4].

| Parameter, packet mode | v4.0.0 (99 %) | Clause |
|---|---|---|
| Service set-up: registration, attach and context activation together | ≤ 35 s | 6.7.2.3 |
| GPRS attach | ≤ 5 s | 6.7.3.3 |
| PDP context activation | ≤ 3 s | 6.7.4.3 |
| Transaction from the train, 100 octets | ≤ 2.6 s | 6.7.5.2 |
| Transaction from the RBC, 320 / 560 octets | ≤ 3.0 s / ≤ 3.5 s. The 560-octet case is optional if movement authorities in operation do not exceed 320 octets | 6.7.5.3, 6.7.5.4, Table 2 |
| Name lookup of the RBC | ≤ 3 s | 6.7.6.3 |

Each transaction includes the 40-octet acknowledgement. Packet mode is optional on the network side, by a note in the same document [SUBSET-093-V4, 5.2.1.2].

### Requirement and acceptance test are not equally strict

The violation limit follows from a probability of 99.995 % that a movement authority arrives in time [SUBSET-093-V4, 10.6.1.7]. The test specification recommends an acceptance value of 99.9 %: at most 54 violations in 15 h of one-second samples, for a section of 100 km [UIC-O-2475-V4, 4.3, 6.4.4.2]. ERA set this value because there was not yet enough evidence, and it may be raised [UIC-O-2475-V4, 6.4.2.3]. Converted to one movement authority every 20 s, that is 0.18 violations per hour, **20 times the probability and about 18 times the hourly limit** of the requirement. `DERIVED`, `simulations/gsmr_lab/rf_math.py`. A line that passed acceptance has therefore not been shown to meet the requirement.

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
| CS-3, CS-4, EDGE MCS-1 to MCS-9 | Optional (mandatory in the mobile). For EDGE the document is not consistent: the same table and 5.1.1 require EGPRS bearer services from the network ([DISC-31](../00-foundation/discrepancies.md)) |
| Network assisted cell change (NACC) | Mandatory |
| Extended uplink TBF, delayed downlink TBF release (0 to 20 s) | Mandatory |
| Re-routing of LLC frames inside a network service entity | Mandatory |
| RAN information management | Optional |

The last lines all serve one goal: keep the radio connection ready and shorten the gap when the train changes cell. In packet mode the **mobile** reselects the cell, without the network-controlled handover of circuit mode, so cell-change gaps are the critical item.

Packet mode is optional for a network but mandatory in the EDOR. A train is thus ready for both.

## Other uses

Point-to-point data also carries automatic train operation (ATO) and key management [EIRENE-SRS, 16.3.3]. When traffic types share the packet domain, ETCS has to be protected by QoS profiles [EIRENE-SRS, 10.8]. ETCS subscribers must not have group call capability [EIRENE-SRS, 16.3.8], so that an ETCS modem is never drawn into a voice group call. `DERIVED` for the reason; the rule itself is `VERIFIED_PRIMARY`.
