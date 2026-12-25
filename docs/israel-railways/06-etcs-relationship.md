# GSM-R and ETCS Level 2

## Terms

| Term | Meaning |
|---|---|
| ERTMS | The European programme that combines ETCS with a railway radio system |
| ETCS | Train control: supervises speed and movement authority |
| Level 2 | ETCS with continuous radio contact between train and control |
| RBC | Radio Block Centre: the trackside computer that sends movement authorities |
| EDOR | ETCS data only radio: the onboard radio that serves ETCS |
| DMI | The ETCS driver display |
| Cab radio | The voice radio with its own panel, handset and loudspeaker |

## How they fit together

```mermaid
flowchart LR
    subgraph Track["Trackside"]
        IXL["Interlocking"] --> RBC["RBC"]
        CTRL["Controller"]
    end
    NET(("GSM-R network"))
    subgraph Cab["On the train"]
        EDOR["EDOR<br/>data radios"] --> EVC["ETCS computer"] --> DMI["ETCS display"]
        VR["Voice cab radio<br/>central unit"] --- MMI["Radio panel,<br/>handset, loudspeaker"]
    end
    RBC <-- "ETCS data" --> NET
    NET <-- "ETCS data" --> EDOR
    CTRL <-- "voice" --> NET
    NET <-- "voice" --> VR
```

This is a generic European diagram. It is not a drawing of the Israeli network.

## Two separate jobs

| | Driver communication | Train protection |
|---|---|---|
| Purpose | People talk to each other | The system supervises the train |
| User | Driver, controller, staff | ETCS onboard computer |
| Equipment | Voice cab radio with panel | EDOR, normally at least two units (STD-E004) (FW-E014) |
| Driver interface | Radio panel | ETCS display; the EDOR itself has none (STD-E003) |
| If it fails | Fall back to another voice channel | ETCS applies its own supervision rules |

## What is confirmed for Israel

- ERTMS links the signalling system to trains over GSM-R (ISR-E042). The State Comptroller's report says the same (ISR-E035).
- ISR bought the radio network, trackside and onboard parts separately (ISR-E010).
- TRAXX locomotives and Siemens EMUs came with ETCS, and Alstom equips the existing fleet (ISR-E027) (ISR-E025). The onboard equipment therefore differs by fleet.
- ETCS Level 2 is in passenger use on the Jerusalem line from late November 2026 (ISR-E047). A northern line was in testing in August 2026 (ISR-E046).
- INDUSI was still the system in use according to the report for 2025 (ISR-E041).

## Relationship to electrification

Electrification and ERTMS overlap in time and in rolling stock: the electric locomotives and trainsets arrive with ETCS on board. They are still separate projects. A further project, with its own budget of NIS 1,115 million, adapts signalling and communications to electrification (ISR-E063).

## European interoperability

In the EU, ETCS and GSM-R are mandatory parts of the rules for interoperable railways. Israel is not an EU member. ISR chose the European specifications in its tenders, which let it buy the three layers from different suppliers, as Globes noted when the tenders were issued (source S-NW-GL17A). No source found shows that EU rules bind ISR.

## Common mistakes

- ETCS service on a line proves that data radios work there. It does **not** prove that a GSM-R voice cab radio is installed or used.
- A GSM-R antenna or module on a vehicle may belong to ETCS alone.
- "ETCS onboard contract" does not mean "cab radio contract".
