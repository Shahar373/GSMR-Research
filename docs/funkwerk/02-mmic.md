# MMIC operating device

## What it is

The MMIC is a driver control panel. Funkwerk calls it an "operating device" that is "part of the train radio system MESA 26" (FW-E004). The driver uses it together with a handset and a loudspeaker. The published material describes no radio inside it.

## Published data

| Property | Value | Evidence |
|---|---|---|
| Keys | 10 hard keys and 14 softkeys | FW-E006 |
| Hard key functions | Emergency call, secondary controller, conductor, public address, train to train, up, down, enter, reset, menu | FW-E006 |
| Front | 116 x 296 mm | FW-E006 |
| Depth and weight | 81 mm, 2.1 kg | FW-E006 |
| Display | 800 x 480 pixels | FW-E006 |
| Protection | IP54 front, IP44 rear | S-FW-MMIC-DS |
| Operating temperature | -25 to +70 °C | S-FW-MMIC-DS |

These are labels of keys as published by the maker. This document does not explain how to operate them.

## MMIC, MMIC-1 and MMIC-3

The current booklet is titled "Operating device MMIC-1 and MMIC-3" and gives one specification for both. It does not say how they differ. No MMIC-2 was found. Funkwerk's article list shows two separate articles: 1428.101-00013 is the MMIC-1 (FW-E023) and 1428.101-00014 is the "MMIC-3/MICM" (FW-E024). A picture that matches "an MMIC" cannot tell them apart; an article number can.

## The name does not fix the radio family

In 2009 Funkwerk wrote of "Our new MESA 23 MMI with colour display (MMIC)" (FW-E005). Today the MMIC belongs to MESA 26 (FW-E004). So:

- MMIC seen → the panel model is known.
- MMIC seen → the radio may be MESA 23 or MESA 26.
- MMIC seen → the central unit (CR26, CR26S, CR26P, MTRS1) is unknown.

The current booklet names the CR26 as the central unit for the panel (FW-E031). For the comparison with the MMIS see [mmic-vs-mmis.md](../israel-railways/mmic-vs-mmis.md).

## Inconsistencies in the published material

- The booklet prints a visible display area of 171 x 61 mm. That ratio (2.8) does not fit 800 x 480 pixels (1.67) or the product photograph. The same 171 x 61 mm appears in the MMIS data sheet, so it may be a copying error. This explanation is DERIVED.
- The web page says 10 hard keys but lists nine. The booklet adds the tenth, "Menu".
- The 2020 data sheet link given in the assignment is dead (HTTP 404). The 2026 booklet replaces it.

## Official material

- [Product page](https://funkwerk.com/en/product/operating-device-mmic/)
- [Booklet, July 2026 (PDF)](https://funkwerk.com/wp-content/uploads/2025/11/MMIC-Booklet-EN-260714-WEB.pdf)
- [Product photograph](https://funkwerk.com/wp-content/uploads/2025/11/header-MMIC-2560px-1.jpg)
