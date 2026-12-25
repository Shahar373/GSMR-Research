# 4. High-speed mobility

All systems here are fictional. Carriers 0.4, 1 and 2 GHz are laboratory values; geometry, timers and cells are invented. Marks are explained in the [index](README.md#how-statements-are-marked).

## 4.1 Doppler shift

$$f_D=\frac{v f_c}{c}\cos\alpha,\qquad f_d=\frac{v f_c}{c}$$

**(textbook; [06.5](06-derivations.md#65-doppler-shift-and-its-rate))**

| Variable | Meaning | Unit |
|---|---|---|
| v | speed | m/s |
| α | angle between the velocity and the direction towards the source | rad |
| f_c | carrier | Hz |

Only the *radial* velocity counts. At the point nearest to a mast beside the track the shift is zero, whatever the speed. The relativistic term, f_c v²/2c², is below 10⁻⁴ Hz at 400 km/h and 1 GHz and is ignored.

**Rule of thumb.** 0.926 Hz per km/h per GHz.

## 4.2 Results for ten speeds

1 GHz carrier, isotropic scattering, fictional 100 ksym/s signal and 0.5 ms block. `ANALYTICALLY_VERIFIED`, source `simulations/rf-dsp/results/e06_mobility.json`.

| Speed (km/h) | f_d at 0.4 GHz (Hz) | f_d at 1 GHz (Hz) | f_d at 2 GHz (Hz) | Two-way offset (Hz) | T₅₀ (ms) | 10 dB fades per second | Mean fade (ms) | Channel correlation across 0.5 ms | Phase over 0.5 ms (°) |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | ∞ | 0 | — | 1.000 | 0 |
| 30 | 11.1 | 27.8 | 55.6 | 55.6 | 8.71 | 19.9 | 4.77 | 0.998 | 5.0 |
| 80 | 29.7 | 74.1 | 148.3 | 148.3 | 3.27 | 53.2 | 1.79 | 0.986 | 13.3 |
| 120 | 44.5 | 111.2 | 222.4 | 222.4 | 2.18 | 79.7 | 1.19 | 0.970 | 20.0 |
| 160 | 59.3 | 148.3 | 296.5 | 296.5 | 1.63 | 106.3 | 0.89 | 0.947 | 26.7 |
| 200 | 74.1 | 185.3 | 370.6 | 370.6 | 1.31 | 132.9 | 0.72 | 0.917 | 33.4 |
| 250 | 92.7 | 231.6 | 463.3 | 463.3 | 1.05 | 166.1 | 0.57 | 0.872 | 41.7 |
| 300 | 111.2 | 278.0 | 555.9 | 555.9 | 0.87 | 199.4 | 0.48 | 0.818 | 50.0 |
| 350 | 129.7 | 324.3 | 648.6 | 648.6 | 0.75 | 232.6 | 0.41 | 0.757 | 58.4 |
| 400 | 148.3 | 370.6 | 741.3 | 741.3 | 0.65 | 265.8 | 0.36 | 0.689 | 66.7 |

T₅₀ is the time after which the channel correlation has fallen to 50 %. "Two-way offset" applies to 1 GHz ([4.4](#44-frequency-uncertainty)).

At **0 km/h** the Clarke model gives a frozen channel. Real channels still move because people, trains and trees do; and a frozen channel is no comfort when the train stops in a fade.

![Doppler against speed](../../simulations/rf-dsp/figures/png/fig19_doppler_vs_speed.png)

## 4.3 Coherence time

| Definition | T_c·f_d | T_c at 300 km/h, 1 GHz | Origin |
|---|---|---|---|
| 1/f_d | 1.000 | 3.60 ms | Order of magnitude |
| 0.423/f_d | 0.423 | 1.52 ms | Geometric mean of the first and last rows |
| Correlation 50 % | 0.242 | 0.87 ms | J₀(2πf_dT) = 0.5 |
| 9/(16πf_d) | 0.179 | 0.64 ms | Common textbook approximation |

**(derived)** The spread is 5.6 : 1. The first and third rows describe the same channel. Choosing a definition decides whether a 1 ms block counts as "within coherence time" at 300 km/h. [P.1407-8] defines coherence time through a stated correlation level, which is the unambiguous way. This work uses the 50 % value and names it T₅₀.

![Coherence time](../../simulations/rf-dsp/figures/png/fig20_coherence_time_vs_speed.png)

**When does a receiver notice?** The criterion is not T_c against block length, but the size of the channel change during the interval in which one estimate is used. If an estimate from the middle is held for ±t, the mean-square error relative to the signal power is 2[1−J₀(2πf_d t)] **(derived)**. At 300 km/h and 1 GHz it is −10.3 dB at 0.25 ms, a self-made noise floor that no transmit power removes.

## 4.4 Frequency uncertainty

If the mobile locks its oscillator to the downlink it receives, it adopts the shift. Its uplink is then sent with +f_D error and shifted by f_D again, so the base station sees 2f_D, plus the mobile's residual error:

$$\Delta f_{max}=2f_d+\delta f_c$$

with δ the relative reference error. At 300 km/h and 1 GHz, 2f_d = 556 Hz; 0.1 ppm adds 100 Hz. The LTE high-speed test profile points the same way: the peak shifts of its 350 and 300 km/h scenarios (1340 and 1150 Hz) both imply twice a carrier of about 2.07 GHz [TS 36.104, Annex B.3; interpretation derived].

What an offset does:

- Phase rotates by 360°·Δf·t; 278 Hz turns 50° in 0.5 ms and 1° per symbol at 100 ksym/s.
- Coherent addition over T loses −20 log₁₀|sinc(ΔfT)|: 0.14 dB for ΔfT = 0.1, 0.9 dB for 0.25, 3.0 dB for 0.44.
- A *constant* offset can be corrected. The *spread* of Doppler across paths cannot.

## 4.5 Rate of change: passing a mast

With lateral distance d from the track, the largest rate is

$$\left|\frac{df_D}{dt}\right|_{max}=\frac{v^2f_c}{c\,d}$$

| Speed (km/h) | Largest rate at 20 m, 1 GHz (Hz/s) | Time from +0.9 f_d to −0.9 f_d (s) |
|---|---|---|
| 120 | 185 | 2.48 |
| 250 | 804 | 1.19 |
| 400 | 2059 | 0.74 |

It grows with v² and with 1/d. At 5 m and 400 km/h it is 8.2 kHz/s. A frequency tracker sized for the *range* of shifts may still be too slow for this *rate*. Mast passages also coincide with cell changes in many layouts, where the sign of the shift jumps at once. **(derived)**

![Passing a mast](../../simulations/rf-dsp/figures/png/fig21_flyby_doppler.png)

## 4.6 Fading at speed

Speed does not change fade *depth* statistics, only their tempo. Crossing rate rises and duration falls in proportion to v, so the fraction of time in a fade is constant [P.1407-8, level crossing and fade duration].

| | Low speed | High speed |
|---|---|---|
| Fades | Few and long | Many and short |
| Interleaving over 20 ms | Useless at 30 km/h: 0.6 wavelengths of travel | Effective at 300 km/h: 5.6 wavelengths |
| Power control | Can follow | Cannot follow |
| Channel estimate | Stays valid | Ages within a block |
| Differential detection | Undisturbed | Error floor |

![Speed compresses fading](../../simulations/rf-dsp/figures/png/fig13_fading_envelopes.png)

**Error floor.** For differential BPSK in Rayleigh fading, infinite signal power still leaves

$$P_{floor}=\frac{1-J_0(2\pi f_dT)}{2}\approx\frac{(\pi f_dT)^2}{2}$$

**(derived, [06.10](06-derivations.md#610-doppler-error-floor))**

| Speed (km/h) | 2.4 ksym/s | 10 ksym/s | 100 ksym/s |
|---|---|---|---|
| 80 | 0.47 % | 0.027 % | 2.7·10⁻⁶ |
| 200 | 2.9 % | 0.17 % | 1.7·10⁻⁵ |
| 300 | 6.4 % | 0.38 % | 3.8·10⁻⁵ |
| 400 | 11.1 % | 0.68 % | 6.8·10⁻⁵ |

Every value above 5·10⁻⁵ was also simulated: 19 points, 325 to 22 005 errors each, all 95 % intervals containing the formula. The lesson for railways: narrow, slow channels are the ones that suffer from speed. `SIMULATION_VERIFIED`

![Doppler error floor](../../simulations/rf-dsp/figures/png/fig18_doppler_error_floor.png)

**A direct path changes the picture.** With strong K the dominant term is a frequency *offset*, which can be tracked, and the floor drops by roughly 1/(K+1). Clarke-based results are therefore a pessimistic bound for open line and closer to the truth in stations and cuttings, where speed is often lower. **(judgement)**

## 4.7 Conceptual cell change

A radio cell change needs time to measure, decide and execute. The track length it consumes:

$$D=v\,(t_{measure}+n\,(t_{decide}+t_{execute}))$$

with n attempts. For invented times of 3, 1 and 0.5 s:

| Speed (km/h) | Track used, one attempt (m) | Two attempts (m) |
|---|---|---|
| 80 | 100 | 133 |
| 200 | 250 | 333 |
| 300 | 375 | 500 |
| 400 | 500 | 667 |

This is the zone where **both** cells must be adequate, including fading margins, before any allowance for a missing neighbour.

**Hysteresis trade-off.** Two invented sites 5 km apart, exponent 3, shadowing 4 dB with 50 m correlation, 1 s averaging, 0.5 s dwell; 150 runs per point:

| Hysteresis (dB) | Changes per passage at 80 km/h | at 200 km/h | at 400 km/h | Position of first change at 400 km/h |
|---|---|---|---|---|
| 0 | 8.7 ± 0.6 | 4.2 ± 0.4 | 2.5 ± 0.2 | 11 m after midpoint |
| 3 | 3.5 ± 0.3 | 1.6 ± 0.2 | 1.0 | 369 m |
| 6 | 1.4 ± 0.1 | 1.0 | 1.0 | 608 m |

One change is ideal. The limits are 95 % confidence for the mean. Slow trains suffer from repeated changes, fast trains from late ones: a *single* fixed setting cannot suit both. The numbers belong to the invented parameters; the direction of the trade-off is general. `SIMULATION_VERIFIED` against the case without shadowing, otherwise `NOT_VALIDATED`

![Cell change](../../simulations/rf-dsp/figures/png/fig22_cell_change.png)

This model does not reproduce the algorithm, timers or messages of any standard.

## 4.8 Effect on reliability

| Mechanism | Depends on speed as | Cured by |
|---|---|---|
| Doppler offset | v | Frequency correction |
| Doppler rate at a mast | v²/d | Faster tracking, mast further from track |
| Channel ageing inside a block | v² (error power) | Shorter blocks, more pilots, tracking |
| Fades outlasting the interleaver | 1/v | Diversity in frequency, space |
| Overlap length | v | Longer overlap, faster decision |
| Cell changes per hour | v | Longer cells |
| Late cell change | v × averaging time | Speed-dependent settings |

Each cell change interrupts service briefly. With cells of length S the train changes cell every S/v: 5 km at 300 km/h gives one change per minute. If each has an independent failure probability p, the chance of at least one failure in N changes is 1−(1−p)^N; 0.1 % per change becomes 5.8 % over 60 changes. **(derived)** The independence assumption is optimistic if a badly planned site fails every time, which is exactly what a repeated journey reveals.

## 4.9 Assumptions of this chapter

1. Straight track, constant speed, no acceleration.
2. Doppler spectra from isotropic horizontal scattering, except where a direct path is named.
3. Block length, symbol rates, timers, cells and shadowing are invented.
4. No standard's frame structure or handover procedure is modelled.
5. No measured train data entered any table.
