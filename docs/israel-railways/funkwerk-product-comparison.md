# Funkwerk cab radio products: comparison matrix

Second research pass, 25 December 2026. Sources are the manufacturer's own data sheets, booklets, photographs and article list. Nothing on this page says that a product is installed in Israel; see [procurement-evidence.md](procurement-evidence.md) for that.

The status words used in the second pass are `CONFIRMED`, `PROBABLE`, `POSSIBLE_MATCH`, `INSUFFICIENT_EVIDENCE`, `CONTRADICTED` and `UNKNOWN`. They are listed claim by claim in [claim-register.csv](../../research/israel-railways/claim-register.csv).

## Driver panels

| | MMIC-1 | MMIC-3 | MMIS | MMIT | MMIL | MMIIB |
|---|---|---|---|---|---|---|
| Family today | MESA 26 | MESA 26 | MESA 23 | MESA 26 | MESA 26 | MESA 26 |
| Article number | 1428.101-00013 | 1428.101-00014, "MMIC-3/MICM" | 4440.021-1000x | 1428.103-00001 | 1428.107-00010 (one version) | not in the list |
| Front, H x W (mm) | 116 x 296 | same sheet as MMIC-1 | 116 x 296 | 138 x 296 | 215 x 315 | 175 x 266 |
| Depth (mm) | 81 | same | 118 | 39 | 85 | 111 |
| Weight (kg) | 2.1 | same | 3.5 | 1.4 | 3.0 | 3.3-3.5 |
| Hard keys + softkeys on the frame | 10 + 14 | same | 9 + 14 | 6 + 0 | 6 + 0 | 2 + 0 |
| Upper right keys | M and R side by side | not shown separately | R only | none | none | none |
| Display | 800 x 480 colour | same | 360 x 128, wide and flat | 1024 x 600 touch | 1280 x 800 touch, 10" | 1280 x 800 touch, 10.1" |
| Printed name | "MMIC" upper right | not shown separately | "gsm-R mmi" lower left | "MMIT" | none seen | none seen |
| Brightness sensor | listed | listed | listed | not listed | not listed | listed |
| Protection, front / rear | IP54 / IP44 | same | IP54 / IP41 | IP54 / IP20 | IP65 / IP20 | IP65 / IP20 |
| Evidence | FW-E006, FW-E023, FW-V001 | FW-E006, FW-E024 | FW-E007, FW-E026, FW-V002 | FW-E008, FW-V003 | FW-E009, FW-V004 | FW-E010 |

Document pages: MMIC booklet (July 2026) pp. 3-5; MMIS data sheet (09/2022) pp. 1-3; article list (28 April 2026) pp. 3, 18-19 and 45.

Funkwerk publishes one specification and one photograph for MMIC-1 and MMIC-3 together. The article list proves that they are two articles, but no document that was read says what differs (FW-E024).

## Panels from older literature

| Panel | Family | Source | Note |
|---|---|---|---|
| MMIR, MMIB | MESA 24 | 2009 brochure, p. 5 | Different front, not a look-alike |
| MMI25-1, MMI25-2 | MESA 25 (Switzerland, Norway) | 2009 brochure, p. 5 | Round symbols at the edge |
| MMI26 | MESA 26 | later brochure, 2012-2017 (FW-E027) | No photograph found; relation to the MMIC unknown |
| HMIC | "MESA Australia" | same brochure | No photograph found |
| HMI26-B, MMIE | unknown | article list | Names only |

## Central units and analogue units

| Unit | Family | Kind | Housing | Works with, as documented | Evidence |
|---|---|---|---|---|---|
| MTRS1 RS, MTRS1+A RSH | MESA 23 | Central unit | 3 U or 6 U subrack | Separate panel, handset, loudspeaker | FW-E017 |
| CR26 | MESA 26 | Central unit | 3 U / 84 HP, IP20 | "MMIC-x, MMIT" | FW-E011 |
| CR26P | MESA 26 | Central unit | IP54 housing | "Control units, handsets and loudspeakers" | FW-E012 |
| CR26S | MESA 26 | Central unit in one subrack | 3 U / 84 HP | MMIT is documented | FW-E013, FW-E008 |
| ARM26, ARM26C | MESA 26 | Analogue radio added to a CR26 | IP20 (ARM26C) | CR26 | FW-E013 |

These units are not visible on a driver's desk.

## Documented compatibility between panels and central units

| | MESA 23 | CR26 | CR26P | CR26S |
|---|---|---|---|---|
| MMIS | yes (FW-E007) | not found | not found | not found |
| MMIC | yes, in the 2009 and later brochures (FW-E005) (FW-E027) | yes, named in the booklet (FW-E031) | not stated by name | not stated by name |
| MMIT | not found | yes (FW-E008) | yes (FW-E008) | yes (FW-E008) |

"Not found" means that no published statement was found. It does not mean that the combination is impossible.

## Product generations

```mermaid
flowchart LR
    A["2009<br/>MMIC introduced as the new<br/>colour panel of MESA 23"] --> B["2012-2017<br/>brochure: MMIC still under MESA 23,<br/>MMI26 under MESA 26"]
    B --> C["Today<br/>MMIC sold for MESA 26,<br/>MMIS for MESA 23"]
```

The panel name therefore spans two radio families. The combination of article numbers is stronger evidence than the name. A CR26 is by definition MESA 26 (FW-E011).
