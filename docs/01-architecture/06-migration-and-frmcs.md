# 6. Migration and FRMCS

## Two migrations

**From analogue radio to GSM-R** was a national matter: dual-mode cab radios and lines converted one by one. The published specifications reviewed here do not describe it, so no more is claimed.

**From GSM-R to FRMCS** is under way as a standard, not yet as a service. FRMCS (Future Railway Mobile Communication System) is the successor based on 5G and the 3GPP mission critical services.

## Why replace GSM-R

- Obsolescence. UIC expects support for GSM-R to end around 2035 [UIC-FRMCS-PAGE].
- Capacity: a 200 kHz carrier gives eight slots, and circuit-mode ETCS uses one per train.
- New applications such as automatic train operation and video need more bandwidth.

## Architecture in one picture

<!-- diagram: frmcs-architecture.mmd -->
```mermaid
flowchart TB
    subgraph ONB["On board"]
        A1["Applications<br/>ETCS, voice, ATO"] -->|OBAPP| GW1["FRMCS on-board gateway"]
    end
    subgraph SVC["Service stratum"]
        MCX["Mission critical services<br/>voice, data, group management"]
    end
    subgraph TRN["Transport stratum"]
        G5["5G system<br/>bands n100 and n101"]
        OTHER["Other access networks"]
    end
    subgraph TS["Trackside"]
        GW2["FRMCS trackside gateway"] -->|TSAPP| A2["Applications<br/>RBC, dispatcher"]
    end
    GW1 --> G5
    GW1 --> OTHER
    G5 --> GW2
    OTHER --> GW2
    GW1 -.-> MCX
    GW2 -.-> MCX
    MCX -.->|IWF| GSMR["GSM-R network"]
```

The new idea is the split between **transport stratum** (5G and other networks) and **service stratum** (mission critical services) [TS-103764, 4.2]. In GSM-R a service such as the group call is welded to the radio technology. In FRMCS it sits above it, so the radio can be replaced without changing the application.

## GSM-R and FRMCS side by side

| Railway function | GSM-R | FRMCS |
|---|---|---|
| Group call | VGCS: BSS, MSC and GCR together | Mission critical group communication, in application servers |
| Priority | eMLPP levels 0 to 4 | 5G QoS and mission critical priority |
| Functional identity | Follow Me over USSD | Identities in the service stratum |
| ETCS bearer | Circuit data or GPRS | IP session, SUBSET-037-3 |
| Protection of ETCS traffic | EuroRadio safety layer | EuroRadio plus TLS end to end [SUBSET-146] |
| Speed requirement | Up to 500 km/h | Up to 500 km/h [TS-122289] |

Requirement examples for FRMCS transport [TS-122289]: voice ≤ 100 ms at 99.9 %, critical data ≤ 500 ms at 99.9999 %, very critical data ≤ 100 ms at 99.9999 %. They are not directly comparable with the GSM-R QoS table, because the reference points and definitions differ.

## Coexistence

- **Spectrum.** GSM-R and FRMCS must run in parallel for years [ECC-REP-294]. CEPT provides 874.4-880/919.4-925 MHz, where both share, and 1900-1910 MHz.
- **Interworking.** A function connects the two for group, point-to-point and text communication [TS-103792]. The document covers GSM-R with a **Release 4** core only [TS-103792, 1]; a network with a Release 99 core is outside its scope.
- **On-board transition.** What a train does when it moves between a GSM-R and an FRMCS area is **not specified** in the architecture document, which says so itself [TS-103764, 6.4.2]. This is a real gap and is tracked as RQ-7-06.

## Status on 2026-12-25

The FRMCS v1 documents are published. ERA does not consider three of them (the functional and system requirements and the on-board FRS) complete for tendering **on-board** equipment. The two interface documents (FFFIS and FIS) must already be implemented in full by ETCS and ATO on-board equipment [ERA-CCS-APPENDIX-A, notes 8 and 9]. UIC plans a first edition for a CCS TSI in 2027, and validation in MORANE-2, started in December 2024 for 34 months [UIC-FRMCS-PAGE]. Anything written here about FRMCS can change soon; re-check before use.
