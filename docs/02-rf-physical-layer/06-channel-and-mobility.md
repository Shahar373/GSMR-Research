# 6. Fading, Doppler, high speed and railway environments

## Fading models

**Noise.** Thermal noise in the GSM bandwidth: $N = -174 + 10\log_{10}(270\,833) = -119.7$ dBm, before the receiver noise figure.

**Multipath.** Echoes with delays $\tau_i$ and amplitudes $a_i$:

$$h(t,\tau) = \sum_i a_i(t)\,\delta(\tau - \tau_i)$$

**Rayleigh** describes the envelope without line of sight; **Rice** adds a direct ray, with $K$ the power ratio of direct to scattered signal. **Shadowing** is slower and close to normal in dB.

**Doppler:**

$$f_d = \frac{v}{c} f, \qquad T_c \approx \frac{9}{16\pi f_d}$$

$T_c$ is a rule of thumb for the time over which the channel stays correlated (here: until the correlation of the *envelope* has fallen to 50 %; the complex correlation is then still 0.71). Other definitions are in use; $0.423/f_d$ gives values 2.4 times larger. Only the order of magnitude has meaning.

## Numbers at 925 MHz

`DERIVED`, from [results.json](../../simulations/results/results.json).

| Speed (km/h) | Doppler (Hz) | Coherence time (ms) | Phase rotation per slot | Movement in 300 ms |
|---|---|---|---|---|
| 3 | 2.6 | 69.6 | 0.5° | 0.25 m |
| 50 | 42.9 | 4.2 | 8.9° | 4.2 m |
| 250 | 214 | 0.84 | 44.5° | 20.8 m |
| 350 | 300 | 0.60 | 62.3° | 29.2 m |
| 500 | 428.5 | **0.42** | 89° | 41.7 m |

**The key fact of high-speed GSM:** at several hundred km/h the coherence time is of the same order as a slot (0.577 ms), so the channel changes noticeably *within* a burst. The error calculation below shows this without depending on a coherence time definition.

A GSM receiver measures the channel once, in the training sequence in the middle of the burst. If it holds that estimate for the whole burst, the mean error at the data symbols (scattering without line of sight) is

| Speed | Error relative to the signal |
|---|---|
| 50 km/h | −30 dB |
| 250 km/h | −16.0 dB |
| 350 km/h | −13.1 dB |
| 500 km/h | **−10.0 dB** |

At 500 km/h this self-made disturbance is about as strong as interference at the reference co-channel ratio of 9 dB. A simple receiver would thus have an error floor at any signal level, unless it tracks the channel within the burst or the direct ray dominates. A strong direct ray causes mainly a frequency offset, which can be corrected. `DERIVED` How often a railway channel is like that is not established here. Masts stand by the track, but in cuttings the mean ratio of direct to scattered power is only 1.52 dB [HE-2013-TAP], and near the mast it is "very small" because the train is below the antenna beam. At 1.52 dB the scattered part still holds 41 % of the power.

## Gap between the standard and the requirement

| Statement | Source |
|---|---|
| EIRENE mobiles work from 0 to 500 km/h | [EIRENE-FRS, 4.1.4], MI |
| At 900 MHz the fastest specified test profile is RA250 (250 km/h, rural, Ricean) | [TS-100910, Table 1] |
| GPRS/EGPRS work to 500 km/h "accepting certain limitations of the robustness i.e. level of forward error correction" | [TS-103328, 5.1.1] network, [TS-103328, 5.1.2] mobile |

Nothing reviewed specifies receiver sensitivity between 250 and 500 km/h at 900 MHz. TS 05.05 profiles are defined by speed, so an equal Doppler at a lower carrier frequency would transfer; that does not close the gap here. How suppliers prove 500 km/h performance is open (RQ-2-01).

## Standard profiles

[TS-100910, Annex C]

| Profile | Meaning | Delay spread to | Used for |
|---|---|---|---|
| TUx | Typical urban | 5 µs | Stations, cities |
| RAx | Rural, first tap Ricean | 0.5 µs | Open line: the closest to a railway |
| HTx | Hilly terrain | 20 µs | Valleys and mountains |
| EQx | Six equal taps | 16 µs | Equaliser test |

One symbol is 3.69 µs, so RA is a nearly flat channel and HT spans more than five symbols.

## Railway environments

The superseded SUBSET-093 v2.3.0 required service in tunnels, cuttings, on viaducts, gradients, bridges and in stations [SUBSET-093-V2, 6.3.1.4]. Version 4.0.0 has no such list; it speaks of operational conditions and allows announced radio holes [SUBSET-093-V4, 6.5.1.7]. Neither version gives a propagation model. What follows combines measurements from the literature and engineering reasoning.

| Environment | Behaviour | Evidence |
|---|---|---|
| **Open line** | Direct ray, long straight cells. Masts near the track: the strongest Doppler change is at the mast | Measured at 930 MHz at 50 sites in suburban surroundings with light forest and few buildings: shadowing deviation about 3.5 dB away from the mast, but 6.3 dB in the 400-800 m near it, below the antenna beam [HE-2013-WCNC] |
| **Cutting** | Walls give reflections, bridges cross above. Fading nearly as deep as without a direct ray: depth about 17 dB against 18.5 dB for Rayleigh | Ricean K-factor: mean 1.52 dB, standard deviation 4.67 dB [HE-2013-TAP]. One study of one line; shadowing was not its subject |
| **Station, yard** | Many reflections, low speed, trains as moving walls. The worst case for slow fades and capacity | `DERIVED` from the TU profile and [chapter 5](05-channel-coding.md) |
| **Tunnel** | Not free space: the tube guides the wave and loss depends on cross-section, frequency, bends and trains. Usually served by radiating cable, repeaters or tunnel antennas | No requirement or model found in the documents reviewed `UNKNOWN`. Repeater parameters: [TS-100910, Annex E] |
| **Tunnel mouth** | Sudden change of level and serving cell | `HYPOTHESIS`, HYP-05 |

He et al. also report, from earlier **viaduct** measurements on the same line, that the Hata and Winner models "may result in 15 and 20 dB errors" respectively [HE-2013-TAP, I]. The earlier papers were not read, and the sign of the error is not stated. `VERIFIED_SECONDARY` A planning margin does not repair a wrong model; railway lines have to be measured.

## Fading statistics as a check

For Rayleigh fading the rate of fades below $\rho$ times the RMS level and their mean length are

$$N_\rho = \sqrt{2\pi}\, f_d\, \rho\, e^{-\rho^2}, \qquad \bar t_\rho = \frac{e^{\rho^2}-1}{\rho f_d \sqrt{2\pi}}$$

The synthetic channel reproduces both within about 2 %. At 500 km/h, 20 dB fades occur 106 times per second and last 0.09 ms; at 50 km/h, 11 times per second for 0.94 ms.
