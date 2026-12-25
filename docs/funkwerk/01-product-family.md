# Funkwerk railway radio product family

Scope: published product information only. No statement here means that a product is installed in Israel. Full table: [product-catalog.csv](../../research/funkwerk/product-catalog.csv).

## Five levels that must stay separate

| Level | Example | What it tells you |
|---|---|---|
| Product family | MESA 26 | A generation of compatible units |
| Commercial model | CR26P, MMIC-3 | A specific unit in the catalogue |
| Optional accessory | UIC interface, analogue radio unit | It can be ordered; it may not be fitted |
| Customer-specific implementation | A railway's own software and key layout | Funkwerk says CR26S is configured to customer requirements [FW-E013] |
| Confirmed installed equipment | A document or label from the vehicle | None found for Israel [ISR-E054] |

## Structure

```mermaid
flowchart TB
    FW["Funkwerk train radio"]
    FW --> M23["MESA 23<br/>earlier generation"]
    FW --> M26["MESA 26<br/>current generation"]
    FW --> ET["ETCS data radio"]
    FW --> PO["Portable"]
    FW --> FR["FRMCS / MCX line"]
    M23 --> MT["Central units<br/>MTRS1 RS, MTRS1+A RSH"]
    M23 --> MMIS["Panel: MMIS"]
    M26 --> CR["Central units<br/>CR26, CR26S, CR26P"]
    M26 --> P26["Panels: MMIT, MMIL, MMIIB"]
    MMIC["Panel: MMIC<br/>(MMIC-1, MMIC-3)"]
    M23 -- "2009 brochure" --> MMIC
    M26 -- "current booklet" --> MMIC
    ET --> RIU["RIU-ETCS 5E<br/>with 1-4 EDOR 5E"]
    PO --> FX["focX, focX 2"]
    FR --> N["NR26-1, MT18, FGW, CRLT.50"]
    MOD["Radio module MT5E"] -. "used in" .-> CR
    MOD -. "used in" .-> RIU
```

The MMIC appears under two families: MESA 23 in 2009 [FW-E005] and MESA 26 today [FW-E004].

The 2009 brochure also describes MESA 24 and MESA 25 with their own panels (MMIR and MMIB; MMI25-1 and MMI25-2).

## Modules

| Module | Band class | Main use | Evidence |
|---|---|---|---|
| MT5E | GSM-R, 8 W | Voice and data | FW-E015 |
| MT6E-V | DCS1800, 4 W | Voice functions | FW-E016 |
| MT6E-D | DCS1800, 4 W | Data | FW-E016 |

## Funkwerk and Israel

Funkwerk lists Israel among its GSM-R countries in a 2025 brochure [FW-E001] and in its reference list of February 2026 [FW-E002]. The detailed order tables in that reference list show no Israeli customer [FW-E003]. No ISR document that was read names Funkwerk [ISR-E054].

So the public record supports "Funkwerk claims some GSM-R business in Israel". It does not support "ISR trains use MESA 26".

Both Funkwerk documents come from the same publisher, so they count as one source.

## Lifecycle

- MESA 26 is the family that Funkwerk is extending towards 4G/5G and FRMCS [FW-E020] [FW-E019].
- MESA 23 products are still on the website, with data sheets from 2022.
- No official end-of-life notice was found for any product here.

## Official pages

- [Train radio portfolio](https://funkwerk.com/en/train-radio/)
- [GSM-R overview](https://funkwerk.com/en/train-radio/gsm-r/)
