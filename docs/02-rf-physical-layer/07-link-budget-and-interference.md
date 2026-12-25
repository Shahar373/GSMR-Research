# 7. Link budget, sensitivity and interference

## Receiver sensitivity

$$S = -174 + 10\log_{10}B + NF + \frac{E_c}{N_0}$$

With B = 271 kHz, noise figure 8 dB and $E_c/N_0$ = 8 dB (which includes a 2 dB implementation margin) this gives −103.7 dBm. The standard asks for **−104 dBm** [TS-100910, 6.2]; GSM 03.30 does the same calculation [TR-101362, Annex A.2]. Small handhelds need only −102 dBm.

Sensitivity is not one bit error rate. It is a table of error rates per channel and profile; speech, signalling and data fail at different levels.

## Coverage requirements for GSM-R

At a 0 dBi antenna on the train roof, 4 m above the track, with **95 % probability in every 100 m interval** [EIRENE-SRS, 3.2]:

| Use | Level | Field strength |
|---|---|---|
| Voice and non-safety data | −98 dBm | 38.5 dBµV/m |
| ETCS level 2, up to 220 km/h | −95 dBm | 41.5 dBµV/m |
| ETCS level 2, 220 to 280 km/h | between −95 and −92 dBm | 41.5 to 44.5 |
| ETCS level 2, above 280 km/h | −92 dBm | 44.5 dBµV/m |

**Units.** For an isotropic antenna

$$E\,[\text{dBµV/m}] = P\,[\text{dBm}] + 20\log_{10} f_{MHz} + 77.2$$

which gives 38.5 for −98 dBm at 922.5 MHz and confirms that both columns are the same requirement.

**Where the numbers come from.** The figures include up to 6 dB loss between antenna and receiver, of which 3 dB is for ageing [EIRENE-SRS, 3.2.5]. So −98 − 6 = −104 dBm, exactly the reference sensitivity. `DERIVED` The higher ETCS levels leave 3 and 6 dB on top. That they compensate for speed and for the stricter quality of data is plausible, but no document reviewed gives the reason: `HYPOTHESIS`, RQ-2-05.

**How this differs from public GSM.** Public planning commonly averages over an area, such as 90 % of the cell [TR-101362, 3.1]. The railway demand holds for *each 100 m of track*. Along a line there is no "remaining 10 %" in which users may be told to move.

## Link budget

$$P_{rx} = \underbrace{P_{tx} - L_{feeder} + G_{ant}}_{EIRP} - L_{path} - M_{shadow}$$

The shadow margin for probability $p$ and deviation $\sigma$ is $M = \sigma\,Q^{-1}(1-p)$. For 95 % and $\sigma$ = 6 dB, M = 9.9 dB.

**This margin does not meet the EIRENE requirement.** It gives 95 % as an *average over all places*, the public-network meaning. Shadowing changes slowly along the track, so its bad places cluster in some intervals. With this margin and the decorrelation distances measured by He et al. (22 m near the mast, 96 m farther away) [HE-2013-WCNC], 28 % and 16 % of the 100 m intervals stay below 95 % `DERIVED`, `interval_shortfall` in [rf_math.py](../../simulations/gsmr_lab/rf_math.py). A plan has to use a larger margin, and measurements have to confirm it interval by interval.

Path loss: the Hata model with the open-area corrections of [TR-101362, Annex B]. Our implementation matches the document's own example (143 dB corresponds to about 30.7 km).

### Fictional example

**Invented laboratory parameters:** EIRP 57 dBm, mast 30 m, antenna on the train 4 m, σ = 6 dB, quasi-open terrain. This describes no real line. The ranges use the simple margin above, so they are **upper limits** and do not show compliance with EIRENE. The Hata model is stated for 1 to 20 km [TR-101362, Annex B.1]; 23.8 km is an extrapolation.

| Level required | Largest median path loss | Range | Range if the model is 15 dB too optimistic |
|---|---|---|---|
| −98 dBm | 145.1 dB | 23.8 km | 8.9 km |
| −95 dBm | 142.1 dB | 19.5 km | 7.3 km |
| −92 dBm | 139.1 dB | 16.1 km | 6.0 km |

Lessons:

- Model uncertainty matters far more than the 3 dB steps between requirements. The 15 dB is taken from the viaduct experience reported by He et al. ([chapter 6](06-channel-and-mobility.md)) and is applied here in the unfavourable direction, which that source does not state.
- Real railway cells are often shorter than such ranges, because of terrain, handover overlap, redundancy and capacity. SUBSET-093 uses 2 km cells in an example [SUBSET-093-V2, Annex B].
- The **uplink** has to be calculated separately: cab radios transmit at most 8 W (class 2) and handhelds 2 W (class 4) [EIRENE-SRS, Table 4-2]. Whether the uplink limits the cell depends on the base station: GSM 03.30 balances an 8 W mobile with a 16 W base station [TR-101362, Annex A.2].

## Interference ratios

Minimum ratios at which reference performance must still be met [TS-100910, 6.3]:

| Interferer | Offset | C/I |
|---|---|---|
| Co-channel | 0 | 9 dB |
| Adjacent, first | 200 kHz | −9 dB |
| Adjacent, second | 400 kHz | −41 dB |
| Adjacent, third | 600 kHz | −49 dB, for information only; not tested |

The ratios apply to a wanted signal 20 dB above the reference sensitivity. Negative values mean that the interferer may be stronger than the wanted signal.

**Co-channel** interference comes from frequency reuse. A line is a one-dimensional network: only two cells at the first reuse distance matter, instead of six in a plane. For equal powers and path loss exponent $n$, with cell radius $R$ and reuse distance $D$,

$$\frac{C}{I} \approx \frac{1}{2}\left(\frac{D-R}{R}\right)^{n} \quad \text{(two interferers, simplified)}$$

For n = 3.5 and D/R = 6 this gives 21.5 dB before shadowing. `DERIVED` Junctions and cities are two-dimensional and harder.

**Adjacent channel.** The modulated signal is wider than 200 kHz ([chapter 3](03-gmsk.md)), so part of the neighbour falls in band whatever the filter does.

## Public networks beside the railway band

This is the genuinely railway-specific interference problem. ERA describes measurements in 2013 and 2014 in which both the public network and the GSM-R radio met their specifications, and the GSM-R receiver still suffered [ERA-INTERF].

Three mechanisms:

| Mechanism | Where it arises | Cure |
|---|---|---|
| Intermodulation of strong public carriers | In the train receiver | More linear receiver, filter |
| Blocking | In the train receiver | Filter |
| Wideband emissions of public base stations | In the railway band itself | Only at the source; no receiver filter helps |

The receiver-side mechanisms are addressed by the **improved receiver** [TS-10293301], now mandatory (MI) for cab radios and EDORs and optional for handhelds [EIRENE-SRS, 4.2.2.ii to 4.2.2.iv]. ERA names intermodulation as the observed problem [ERA-INTERF]; the ETSI limits are written as blocking tests. All values are for a wanted signal of −101 dBm:

| Interferer | Original limit [TS-100910, 5.1] | Improved receiver, 8 W |
|---|---|---|
| Continuous wave, 925.0-925.6 MHz | −38, −33 or −23 dBm by offset | Unchanged |
| Continuous wave, 925.6-927 MHz | same | −13 dBm |
| Continuous wave, 927-960 MHz | same | −10 dBm |
| 5 MHz LTE signal at 927.6 MHz | None specified | −13 dBm |

The first 600 kHz next to the railway band gain nothing. For 2 W handhelds the LTE value is −26 dBm. The third mechanism is a matter for spectrum regulation and local coordination [ECC-REP-162].
