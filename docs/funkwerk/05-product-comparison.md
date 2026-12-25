# Product comparison

The extended matrix with article numbers, older panels and documented compatibility is in [funkwerk-product-comparison.md](../israel-railways/funkwerk-product-comparison.md).

Source of figures: official data sheets, listed per product in [product-catalog.csv](../../research/funkwerk/product-catalog.csv).

## Control panels

| | MMIC | MMIS | MMIT | MMIL | MMIIB |
|---|---|---|---|---|---|
| Family | MESA 26 today, MESA 23 in 2009 | MESA 23 | MESA 26 | MESA 26 | MESA 26 |
| Front, H x W (mm) | 116 x 296 | 116 x 296 | 138 x 296 | 215 x 315 | 175 x 266 |
| Depth (mm) | 81 | 118 | 39 | 85 | 111 |
| Weight (kg) | 2.1 | 3.5 | 1.4 | 3.0 | 3.3-3.5 |
| Hard keys | 10 | 9 | 6 | 6 | 2 |
| Softkeys | 14, physical | 14, physical | 14, on screen | on screen | on screen |
| Touch | no | no | yes | yes, 10" | yes, 10.1" |
| Resolution | 800 x 480 | 360 x 128 | 1024 x 600 | 1280 x 800 | 1280 x 800 |
| Evidence | FW-E006 | FW-E007 | FW-E008 | FW-E009 | FW-E010 |

MMIC and MMIS have the same front size and the same 14 softkeys. They are the pair most likely to be confused.

## Radio equipment

| Product | Kind | Voice | Data | Own driver panel | Evidence |
|---|---|---|---|---|---|
| CR26, CR26S, CR26P | Central unit, MESA 26 | yes | yes | separate | FW-E011, FW-E013, FW-E012 |
| MTRS1 RS | Central unit, MESA 23 | yes | yes | separate | FW-E017 |
| MT5E | Module | yes | yes | no | FW-E015 |
| MT6E-V | Module, DCS1800 | yes, its focus | yes | no | FW-E016 |
| MT6E-D | Module, DCS1800 | not its focus | yes | no | FW-E016 |
| EDOR 5E, RIU-ETCS 5E | ETCS data radio | no | yes | none | FW-E014 |
| focX 2 | Handheld | yes | yes | built in | FW-E018 |
| CRLT.50 | All-in-one cab radio, 3G/4G/5G | yes | yes | built in | S-FW-CRLT-WEB |

## Standard, optional and customer-specific

| Capability | Status in published material |
|---|---|
| Voice calls, emergency key, menu operation | Standard |
| Functional and location-dependent addressing | Standard in the module; needs network support |
| Analogue radio | Optional unit |
| UIC public address and intercom link | Optional or variant dependent |
| Hands-free | Optional on MMIL and MMIIB |
| 4G/5G card | Optional |
| Language, menus, key assignment | Customer specific |

Details are in [feature-matrix.csv](../../research/funkwerk/feature-matrix.csv).
