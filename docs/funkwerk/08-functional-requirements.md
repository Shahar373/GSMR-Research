# Functional requirements and product support

Full matrix: [feature-matrix.csv](../../research/funkwerk/feature-matrix.csv).

EIRENE marks each requirement as (MI) mandatory for interoperability, (M) mandatory for the system, (O) optional or (I) information.

| Function | Defined by standard | Supported by a Funkwerk product | Optional or customer specific | Confirmed for Israel |
|---|---|---|---|---|
| Driver to controller call | Yes (STD-E001) | Yes (FW-E012) | Standard | Not established |
| Group call to drivers in the area | Yes (STD-E001) | Yes (FW-E015) | Standard | Not established |
| Railway emergency call | Yes (STD-E006) | Yes (FW-E006) | Standard | Not established |
| Call to train staff | Yes (STD-E001) | Yes (FW-E006) | Standard | Not established; a separate PTT system served this in 2020 (ISR-E055) |
| Drivers of one train | Yes (STD-E008) | Not confirmed by name | Unknown | Not established |
| Functional addressing | Yes (STD-E005) | Yes (FW-E015) | Needs the network | Not established |
| Location-dependent addressing | Yes (STD-E005) | Yes (FW-E015) | Needs the network | Not established |
| Shunting mode | Yes (STD-E008) | Yes (FW-E013) (FW-E017) | Standard | Not established |
| Public address link | Yes (STD-E001) | Yes (FW-E012) | Optional or variant | Not established |
| Analogue radio in the same unit | No | Yes (FW-E013) | Optional | Not established |
| ETCS data bearer | Yes (STD-E007) | Yes, other products (FW-E014) | Separate equipment | **Function confirmed** (ISR-E042); make not established |
| 4G/5G or FRMCS upgrade | Outside EIRENE | Yes (FW-E020) | Optional | Not established (ISR-E052) |

Only one row is confirmed for Israel, and only at the level of function. All other Israeli entries are "not established". A Funkwerk cab radio is listed as a spare part for the TRAXX fleet (ISR-E065) (ISR-E066), but no public document that was read says which functions are enabled. A product that supports a function does not prove that ISR uses it. "Not established" does not mean "absent".

The logic behind these columns is explained in [standards versus products](../../requirements/israel-railways/README.md).
