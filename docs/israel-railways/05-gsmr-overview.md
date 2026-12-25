# GSM-R overview

This page explains the technology in general. Statements about Israel are marked and carry evidence IDs. No site, frequency, channel, identifier or topology data is included, by design.

## What GSM-R is

GSM-R is GSM adapted for railways. The EIRENE specifications define what the railway needs, and they are applied worldwide although they were written for Europe. GSM-R carries two kinds of traffic:

- **Voice** between drivers, controllers, train staff and track workers.
- **Data**, above all the radio link of ETCS Level 2 (STD-E007).

## If you know DMR or P25

| Topic | DMR / P25 | GSM-R |
|---|---|---|
| Origin | Professional mobile radio | Public cellular GSM with railway extensions |
| Group calls | Core function | Added by the ASCI extensions |
| Priority | System dependent | Priority and pre-emption are part of the railway profile |
| Addressing | Radio ID or talkgroup | Also by role and by location |
| Data | Short data, some packet data | Circuit and packet data suitable for train control |
| Access | TDMA or FDMA, depending on type | TDMA with eight timeslots per carrier |

## Railway features

- **Functional addressing.** A controller calls "the driver of train X" rather than a telephone number (STD-E005). This is needed because the train number changes between journeys while the cab equipment stays the same (STD-E010).
- **Location-dependent addressing.** The network routes a driver's call to the controller responsible for the train's area (STD-E005).
- **Group and broadcast calls** for several users in an area (STD-E001).
- **Railway emergency call**, defined in a train and a shunting version (STD-E006).

## Radio technology evolution

```mermaid
flowchart LR
    A["Analogue train radio<br/>VHF / 450 MHz"] --> B["GSM-R<br/>voice + ETCS data"]
    B --> C["FRMCS<br/>5G based"]
    B -. "considered in some countries" .-> D["LTE-R"]
    subgraph IL["Publicly documented for Israel"]
        A1["VHF<br/>private network"] --> B1["GSM-R<br/>Nokia + Motorola, 2017 award"]
        B1 -. "2022 budgeting statement only" .-> D1["LTE-R"]
        P1["MIRS, then PTT over cellular<br/>separate from GSM-R"]
    end
```

Evidence for the Israeli part: ISR-E003, ISR-E016, ISR-E051, ISR-E053, ISR-E056.

## Generic architecture and Israeli facts

| Element | Generic GSM-R | Confirmed for Israel |
|---|---|---|
| Dedicated railway network | Yes | Yes, described by ISR as an independent cellular network (ISR-E046) |
| Carries ETCS data | Yes | Yes (ISR-E042) |
| Carries operational voice | Yes | Intended: VHF is described as the backup for voice (ISR-E017). Present use is not established. |
| Voice cab radios | Yes | Probable for TRAXX: panel, control unit and handset are listed spare parts (ISR-E065) (ISR-E066). Use for voice is not established. |
| Functional and location-dependent addressing | Yes | Not established |
| Emergency call function | Yes | Not established |

For standards and system architecture in depth, see the work of Session S1. For RF and protocol topics, see S2 and S3.
