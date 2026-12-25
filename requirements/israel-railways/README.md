# Standards versus products versus Israel

Table: [standards-vs-products.csv](standards-vs-products.csv). It covers nine functions and separates procurement evidence from deployment evidence.

## Six statements that are not equivalent

```mermaid
flowchart LR
    A["1. GSM-R defines<br/>a feature"] --> B["2. Funkwerk supports<br/>the feature"]
    B --> C["3. ISR purchased<br/>a product"]
    C --> D["4. The product<br/>was installed"]
    D --> E["5. The feature is enabled<br/>in the installed product"]
    E --> F["6. The feature is<br/>currently operational"]
```

Each arrow needs its own evidence. Nothing moves to the next step automatically.

| Step | Evidence needed | Example: railway emergency call on a Funkwerk panel | Example: ETCS data over GSM-R |
|---|---|---|---|
| 1. Defined | Standard | Yes (STD-E006) | Yes (STD-E007) |
| 2. Supported | Manufacturer document | Yes (FW-E006) | Yes, by several makers, including Funkwerk (FW-E014) |
| 3. Purchased by ISR | Contract, tender or financial report | Original purchase not found (ISR-E054). Spare parts are listed for TRAXX (ISR-E065) | Yes, as part of the ETCS contracts (ISR-E022) (ISR-E024); radio make unknown |
| 4. Installed | Delivery or acceptance document, or a verified label | **Not established** | Yes, inferred from use |
| 5. Enabled | Configuration or official statement | **Not established** | Yes, inferred from use |
| 6. Operational | Official statement or independent report | **Not established** | Yes, on the Jerusalem line (ISR-E047) (ISR-E049) |

The first example is proven to step 2. Listed spare parts make steps 3 and 4 `PROBABLE` for the TRAXX fleet, but no purchase or installation record was found. The second reaches step 6 for the function, while the make of the radio stays unknown.

## Why each jump fails

- **1 to 2:** a standard contains optional items, and a maker may leave them out.
- **2 to 3:** a catalogue describes what can be sold, not what a customer bought.
- **3 to 4:** ordered equipment may be delayed or cancelled. ISR's onboard agreement has itself been amended several times (ISR-E024).
- **4 to 5:** functions such as functional addressing depend on software and on the network.
- **5 to 6:** an enabled function may be waiting for approval or training.

## Requirements known from Israeli sources

No ISR technical specification for the cab radio was accessible. Only these requirement-level facts are public in the material read:

1. Three ERTMS layers, bought separately (ISR-E010).
2. GSM-R as the link between signalling and trains (ISR-E042).
3. VHF kept as backup for voice (2018 plan) (ISR-E017).
