# Suppliers and responsibilities

Machine-readable version: [suppliers.csv](../../research/israel-railways/suppliers.csv).

## Responsibility matrix

| Role | Organization | Status | Evidence |
|---|---|---|---|
| Client and overall integration | Israel Railways, with consulting engineers | Confirmed | ISR-E010, ISR-E060 |
| GSM-R network: design, supply, installation, operation, maintenance | Nokia and Motorola Solutions Israel (consortium) | Confirmed | ISR-E016, ISR-E015, ISR-E057, ISR-E037 |
| GSM-R construction subcontractor | NextCom, for Motorola | Probable, one press source | ISR-E018 |
| GSM-R tender engineering | GCOM Group | Claimed by the company only | ISR-E019 |
| ETCS trackside | Thales, later GTS, now Hitachi | Confirmed | ISR-E022, ISR-E023 |
| ETCS onboard equipment for the existing fleet | Alstom | Confirmed | ISR-E024, ISR-E025 |
| Electric locomotives with ETCS | Bombardier, now Alstom | Confirmed | ISR-E027 |
| Electric multiple units with ETCS | Siemens Mobility | Confirmed | ISR-E027 |
| Push-to-talk over public cellular (not GSM-R) | Motorola Solutions | Confirmed | ISR-E053 |
| **Voice cab radio and driver panel, TRAXX fleet** | **Funkwerk (listed as HOERMANN)** | **Probable: listed as spare parts; no delivery record** | ISR-E065, ISR-E066, ISR-E067 |
| Voice cab radio, other fleets | not identified | Not established | ISR-E054 |
| **ETCS data radio (EDOR)** | **not identified** | **Not established** | ISR-E054 |
| Funkwerk as a direct contractor of ISR | No contract found; Funkwerk lists Israel as a reference country | Insufficient evidence | FW-E001, FW-E002, FW-E003 |

ISR says that each of the three ERTMS layers is carried out by a different supplier (ISR-E011).

```mermaid
flowchart TB
    ISR["Israel Railways<br/>client and integration"]
    subgraph C["Confirmed contracts"]
        NET["GSM-R network<br/>Nokia + Motorola Solutions"]
        TS["ETCS trackside<br/>Thales, now Hitachi"]
        OB["ETCS onboard<br/>Alstom"]
        RS["Rolling stock<br/>Bombardier/Alstom, Siemens"]
    end
    subgraph Q["Not established"]
        CAB["Contract for the voice cab radio<br/>TRAXX parts list: Funkwerk"]
        ED["ETCS data radio make"]
    end
    ISR --> NET & TS & OB & RS
    NET -. possible route .-> CAB
    OB -. possible route .-> CAB
    RS -. possible route .-> CAB
    OB -. possible route .-> ED
    RS -. possible route .-> ED
```

The dotted lines are possibilities, not findings.

## How a Funkwerk radio could have reached Israel

The separation between "Funkwerk products in Israel" and "supplier of ISR's cab radios" is explained in [procurement-evidence.md](procurement-evidence.md). The routes below are HYPOTHESIS. The second is the most plausible, because the parts are listed for the TRAXX fleet:

1. **Through the network contract.** Globes says the project includes communications hardware for ISR employees (ISR-E059). The make and type are not given.
2. **Through a vehicle builder.** Funkwerk's references name vehicle platforms from Siemens and Bombardier (source S-FW-REF26). ISR operates vehicles from both builders, but equipment differs by customer.
3. **Through the onboard ETCS retrofit.** The Alstom agreement is described as an ETCS purchase and does not mention a cab radio (ISR-E024).

## Points that are easy to confuse

- **Motorola appears twice.** It is a GSM-R consortium member and also the supplier of a separate public-cellular PTT service (ISR-E053).
- **Several companies took part in ETCS tenders without winning them,** including Siemens and Bombardier. Taking part in a tender is not an award (ISR-E062).
- **Kapsch was an unsuccessful bidder.** Its petition with Binat was dismissed (ISR-E016).
- **Hitachi has two agreements.** One is a long-standing signalling agreement; the other is the 2018 ETCS trackside agreement. They should not be merged.
- **RMR in the Alstom addenda** means remote data download in ISR's text (ISR-E026). It is not a cab radio and not FRMCS.
