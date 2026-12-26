# 2. Network architecture and responsibilities

## Overview

GSM-R keeps the three GSM parts (mobile station, base station subsystem, network subsystem) and adds railway elements around them.

<!-- diagram: network-architecture.mmd -->
```mermaid
flowchart LR
    subgraph ONB["On board and in the field"]
        CAB["Cab radio"]
        EDOR["EDOR"]
        EVC["ETCS on-board"]
        HH["Handhelds: GPR, OPR, shunting"]
        EVC --- EDOR
    end
    subgraph RAN["Base station subsystem"]
        BTS["BTS"]
        BSC["BSC"]
        PCU["PCU"]
        BTS -->|Abis| BSC
        BSC --- PCU
    end
    subgraph CORE["Core network"]
        MSC["MSC / VLR<br/>or MSC server + CS-MGW"]
        GCR["GCR"]
        HLR["HLR / AuC"]
        EIR["EIR"]
        IN["Addressing functions<br/>functional and location dependent"]
        SGSN["SGSN"]
        GGSN["GGSN"]
        DNS["DNS"]
        MSC --- GCR
        MSC --- HLR
        MSC --- EIR
        MSC --- IN
        SGSN --- HLR
        SGSN --- GGSN
        GGSN --- DNS
    end
    subgraph FIXED["Railway fixed side"]
        DISP["Dispatcher terminals"]
        RBC["RBC"]
        REC["Voice recorder"]
    end
    CAB -->|Um| BTS
    EDOR -->|Um| BTS
    HH -->|Um| BTS
    BSC -->|A| MSC
    PCU -->|Gb| SGSN
    MSC -->|ISDN or SIP| DISP
    MSC -->|circuit data| RBC
    GGSN -->|IP| RBC
    DISP --- REC
    MSC --- OTHER["Other GSM-R networks,<br/>public networks"]
```

Reading the diagram: voice and circuit data go BTS, BSC, MSC. Packet data leaves the BSS through the PCU towards the SGSN and GGSN. The RBC is a customer of the network, not part of it.

## Who does what

"Origin" separates what is ordinary GSM from what exists because of railways.

| Element | Responsibility | Origin |
|---|---|---|
| **Cab radio** | Driver's voice terminal; registers functional numbers, starts and receives emergency calls | Railway terminal using GSM and ASCI |
| **EDOR** | ETCS data-only radio. At least two simultaneous ETCS connections, circuit and packet mode [EIRENE-SRS, 16.3] | Railway |
| **GPR, OPR, shunting radio** | Handhelds for general staff, operational staff and shunting teams [EIRENE-SRS, 4.1.4] | Railway profiles of a GSM mobile |
| **ETCS on-board** | Computes the permitted speed and supervises the train. Uses the radio as a bearer and protects its own messages | Railway, outside GSM-R |
| **BTS** | Radio transmission, channel coding, measurements. For group calls: one shared downlink channel per cell, notification on the NCH | GSM, extended by ASCI |
| **BSC** | Channel allocation, handover, power control. Runs the group call channels in its cells and may grant the uplink early | GSM, extended by ASCI |
| **PCU** | Packet scheduling and radio link control for GPRS and EDGE | GSM |
| **MSC / VLR** | Call control, mobility, local subscriber data. As anchor or relay MSC it runs group calls | GSM, extended by ASCI |
| **CS media gateway** | Carries and mixes speech when the core is split as in Release 4 [TS-103066] | GSM Release 4 |
| **HLR** | Permanent subscriber data, location, supplementary services. May also hold the Follow Me data, which the standard allows in another node as well [TS-123094, 3] | GSM |
| **AuC** | Creates authentication data from the subscriber key | GSM |
| **EIR** | Checks equipment identities | GSM |
| **GCR** | Group call register: for each group and area it gives the cells, dispatchers, priority and relay MSCs | ASCI. Its implementation and interface are deliberately not standardised [TS-100933, 5.1] |
| **SGSN, GGSN** | Mobility and session handling for packet data, and the gateway to IP networks | GSM, GPRS |
| **DNS** | Resolves the address of the RBC for ETCS in packet mode [EIRENE-SRS, 2.8.4] | Ordinary element, railway use |
| **Dispatcher terminal** | Controller's workplace. Connected through ISDN or SIP; joins and may end group calls | Railway |
| **RBC** | Radio block centre: trackside **safety computer** that sends movement authorities. It is not a control room, and controllers do not sit in it ([DISC-03](../00-foundation/discrepancies.md)) | Railway, outside GSM-R |

## Core network generations

The core follows Release 99 or Release 4, the radio part Release 99 [EIRENE-SRS, 2.8.1, 2.8.3]. One exception: for ETCS in packet mode the GPRS functions must follow at least the **Release 4** radio access network [TS-103328, 4.3], which the SRS makes MI [EIRENE-SRS, 2.11.3].

- **Release 99 core:** each MSC switches both signalling and speech.
- **Release 4 core:** an MSC server handles signalling and controls one or more CS media gateways, over the Mc, Nc and Nb reference points [TS-103066, 5.2].

The choice is invisible to a mobile but matters for redundancy, because the ETSI redundancy scheme, neutral in principle, assumes a Release 4 core to reach railway quality [TS-103147, 4.3].

## Group calls: anchor and relay

A group call area can span several MSCs. One of them, the **anchor MSC**, owns the call: it holds the main conference bridge and decides who may talk. The others are **relay MSCs** that copy the speech to their cells [TS-100933, 5.2, 7.1]. A relay MSC needs a secondary bridge while a talker in its own area uses the group channel; BSCs never have bridges. Each MSC involved obtains its call attributes from its own GCR [TS-100933, 5.1].

<!-- diagram: group-call-architecture.mmd -->
```mermaid
flowchart LR
    T["Talker<br/>uplink granted"] --> C1["Cell 1<br/>one shared channel"]
    C1 --> B1["BSC 1"] --> A["Anchor MSC<br/>conference bridge<br/>uplink control"]
    G["GCR"] --- A
    D["Dispatcher<br/>own duplex link"] <--> A
    A --> B1
    A --> R["Relay MSC"]
    R --> B2["BSC 2"]
    B2 --> C2["Cell 2<br/>shared channel"]
    B2 --> C3["Cell 3<br/>shared channel"]
    C1 --> L1["Listeners"]
    C2 --> L2["Listeners"]
    C3 --> L3["Listeners"]
```

Three consequences:

- Radio cost depends on the number of **cells**, not listeners: one channel per cell serves everybody in it [TS-100933, 4.2.1.1].
- Listeners normally do not transmit, so the network does not know who is listening. The confirmation procedure after emergency calls, whose stated purpose is post-incident analysis [EIRENE-SRS, 13.5.1], closes this gap afterwards. `DERIVED`
- The anchor MSC is a single point of failure for the call unless a redundancy scheme is added; see [chapter 5](05-availability-interoperability-roaming.md).

## Dispatcher interface

Controllers connect through ISDN or, on newer systems, SIP. For SIP the ETSI profile [TS-103389] covers basic calls, hold, priority, group call control and user-to-user information. Ending a group call from the controller side uses the DTMF sequence `***`, or an explicit SIP message. The message is forbidden where any Release 99 core takes part (M). `###` and `#**` switch the **downlink of the talking mobile** on and off, so that the talker can hear the dispatcher; all other listeners hear the dispatcher in any case [EIRENE-SRS, 3.7, 3.8], [TS-100933, 4.2.2.1].

## What was not examined

Message flows on the A, Abis and MAP interfaces belong to Phases 4 to 6. How a given supplier implements the GCR is vendor-specific and unknown here.
