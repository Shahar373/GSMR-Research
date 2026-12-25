# 1. Spectrum and terminology

## Three names that are often mixed up

| Name | Uplink / downlink (MHz) | Defined by |
|---|---|---|
| **UIC band** ("GSM-R band") | 876-880 / 921-925 | [EIRENE-SRS, 1.4.3.2, 3.5.3] |
| **R-GSM 900** | 876-915 / 921-960 | [TS-100910, 2]: the railway band **plus** the extended and primary GSM bands |
| **ER-GSM 900** | 873-915 / 918-960 | [TS-10293201], [TS-145005, 2] |
| E-GSM 900 | 880-915 / 925-960 | [TS-100910, 2] |
| P-GSM 900 | 890-915 / 935-960 | [TS-100910, 2] |

So "R-GSM" is the name of a wide **mobile capability band**, not of the 4 MHz that railways use. Many texts, including the Welte slides, use R-GSM for 876-880 MHz ([DISC-08](../00-foundation/discrepancies.md)). In this repository "UIC band" always means the 4 MHz.

CEPT adds further terms: **E-GSM-R** for the extension 873-876/918-921 in older reports, and **RMR** (Railway Mobile Radio), which covers GSM-R and its successors.

## Channel numbering

For the UIC band [EIRENE-SRS, 3.5.3]:

$$F_l(n) = 890 + 0.2\,(n - 1024)\ \text{MHz}, \qquad F_u(n) = F_l(n) + 45\ \text{MHz}, \qquad 955 \le n \le 973$$

| ARFCN | Uplink | Downlink |
|---|---|---|
| 955 | 876.2 | 921.2 |
| 973 | 879.8 | 924.8 |

That gives **19 carriers** in 4 MHz. Carriers sit at least 200 kHz inside the band edges. ARFCN 974 would lie exactly on 880.0 MHz, the boundary with public GSM. The ER-GSM extension adds carriers from ARFCN 940 (873.2/918.2 MHz).

Documents differ on whether 974 belongs to the railway ranges ([DISC-09](../00-foundation/discrepancies.md)).

*Example.* 19 carriers × 8 slots = 152 physical channels in total for all cells within one reuse cluster. With one control slot per cell, cells of 1 to 3 carriers and a reuse pattern along the line, a railway node has far fewer. This is the capacity problem behind packet mode and FRMCS. `DERIVED`

## Allocation history

| Step | Source |
|---|---|
| 1995: CEPT T/R 25-09 names frequencies for railways at 900 MHz | reported in [TR-145050, 10] |
| 1996: GSM radio parameters for the UIC band agreed in the GSM standards group | [TR-145050, 10] |
| 2002: ECC Decisions (02)05, (02)09 and (02)10 | listed as replaced by [ECC-DEC-20-02] |
| 2020, amended 2024: ECC Decision (20)02 for RMR | [ECC-DEC-20-02] |

## Current European designation

[ECC-DEC-20-02], amended 28 June 2024, on a **non-exclusive** basis:

- **874.4-880.0 / 919.4-925.0 MHz**, paired. GSM-R carriers at $f_{DL} = 921 + 0.2n$ MHz with $-7 \le n \le 19$.
- **1900-1910 MHz**, unpaired, for wideband systems.
- 873-876/918-921 MHz can be extended nationally.

So $n=1$ is ARFCN 955 and $n=19$ is ARFCN 973, while $n \le 0$ falls in the ER-GSM part.

## Outside Europe

| Country | Band (MHz) | Source |
|---|---|---|
| China | 885-889 / 930-934 | [ITU-R-M2442, Table 6.1.4] |
| UAE, South Africa, Mozambique, Eswatini, Russia, Zambia | 876-880 / 921-925 | same |
| Mexico | GSM-R was proposed; the listed 876-880 / 921-925 MHz system is named "Locomotive health/fuel management reporting", and 896-901 / 935-940 MHz is called suitable for GSM-R | [ITU-R-M2442, Table 6.1.4, Annex 7] |
| Thailand | 885-890 / 930-935, marked as future usage | same |
| Australia | 1710-1880 (1800 MHz band) | same |
| India | Not in the table. Welte's "P-GSM" was not confirmed | `UNKNOWN` |

This is why "GSM-R frequencies" must always be qualified by region. EIRENE itself allows other GSM bands outside the EU [EIRENE-SRS, 1.4.3.2i, 3.5.4].

## Neighbours in the spectrum

Public mobile downlinks start at 925 MHz, directly above the railway downlink. The train receives a weak railway signal beside a possibly strong public one, with no guard band. [Chapter 7](07-link-budget-and-interference.md) deals with the effects.
