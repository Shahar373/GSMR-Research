# 1. Modulation and signal theory

Marks such as **(derived)** are explained in the [index](README.md#how-statements-are-marked). Eb is energy per bit (J), Es energy per symbol (J), N0 one-sided noise density (W/Hz), T symbol period (s), Tb bit period (s), Rb bit rate (bit/s).

## 1.1 Complex baseband and I/Q

Any real band-pass signal around a carrier fc can be written

$$s(t) = \mathrm{Re}\{x(t)\,e^{j2\pi f_c t}\} = I(t)\cos 2\pi f_c t - Q(t)\sin 2\pi f_c t, \qquad x(t) = I(t) + jQ(t) = A(t)e^{j\varphi(t)}$$

**(textbook)** The complex envelope x(t) holds everything that carries information; the carrier only decides where it sits in the spectrum. That is why the laboratory never simulates a carrier wave: carrier frequency enters only through wavelength, Doppler shift and oscillator error.

| Quantity | Definition | Unit |
|---|---|---|
| Envelope | A = \|x\| | V or normalised |
| Phase | φ = arg x | rad |
| Instantaneous frequency | f_i = (1/2π) dφ/dt, relative to fc | Hz |
| Mean power | mean of \|x\|², half of it in the band-pass signal | W (1 Ω) |

**Assumption.** The bandwidth is much smaller than fc. **Limit.** Any gain or phase difference between the I and Q branches of real hardware creates an image; it is not modelled here.

Sampled, the instantaneous frequency is best computed as the angle of x[n]·x*[n−1] times fs/2π. This avoids phase unwrapping and fails only if the phase moves more than π in one sample.

![I/Q trajectories](../../simulations/rf-dsp/figures/png/fig03_iq_trajectories.png)

## 1.2 Linear modulation

$$x(t) = \sum_k a_k\,p(t-kT)$$

with complex symbols a_k from a constellation and a transmit pulse p. Three facts matter for mobile use:

- **Spectrum follows the pulse.** With independent, zero-mean symbols the PSD is \|P(f)\|²·E\|a\|²/T. **(textbook)** The constellation does not change the shape.
- **Pulse shaping creates envelope variation.** A root-raised-cosine pulse with roll-off α confines the signal to (1+α)/T, but the overlapping pulses make the envelope swing. For QPSK with α = 0.35 a simulation of 400 symbols gave 3.70 dB peak-to-average power ratio, and the envelope passes within 0.4 % of zero.
- **π/4-DQPSK avoids the origin.** Consecutive symbols differ by ±45° or ±135°, never 180°. The simulated peak-to-average ratio is 3.01 dB and the envelope stays above 16 % of its rms value. It can also be detected from phase differences without a carrier reference. The cost is 2.4 dB at an error rate of 10⁻³.

Finite records understate the true peak of filtered signals; treat both ratios as sample values.

## 1.3 Continuous phase modulation

$$x(t) = \exp\Big(j2\pi h\sum_i a_i\,q(t-iT)\Big), \qquad q(t)=\int_{-\infty}^{t} g(u)\,du, \qquad q(\infty)=\tfrac12$$

**(textbook)**

| Symbol | Meaning | Unit |
|---|---|---|
| a_i | data, ±1, ±3, … | none |
| g(t) | frequency pulse, duration LT | 1/s |
| q(t) | phase response | none |
| h | modulation index | none |
| L | pulse length in symbols; L = 1 full response, L > 1 partial response | none |

**Modulation index.** One isolated symbol finally turns the phase by πh·a. For a rectangular frequency pulse of one symbol the deviation is Δf = h/(2T), so h = 2ΔfT, the tone spacing in units of symbol rate. **(derived)**

**Phase continuity.** q is continuous, so φ is continuous even though the frequency may jump. Switching between two free-running oscillators would give phase steps, whose spectrum falls only as 1/f². A continuous phase with frequency steps (MSK) falls as 1/f⁴, and smoothing the frequency falls faster still. This is the basic reason for pulse shaping in CPM. **(derived)**

**Constant envelope.** \|x\| = 1 always, by construction. The laboratory test checks it to 10⁻⁹ dB for every pulse.

**Phase tree.** With h = p/q rational, the phase modulo 2π at symbol ends takes a finite number of values. Together with the last L−1 symbols this gives a finite trellis, which is what makes sequence detection practical.

![Phase trajectories](../../simulations/rf-dsp/figures/png/fig04_phase_trajectories.png)

## 1.4 MSK

MSK is CPM with a one-symbol rectangular pulse and h = 1/2. The deviation is ±1/(4T).

**Why "minimum".** Two tones spaced Δ apart, detected coherently over T, are orthogonal when Δ is a multiple of 1/(2T). The smallest value, 1/(2T), means h = 1/2. **(derived, [06.2](06-derivations.md#62-msk-minimum-tone-spacing))**

**Two views of one signal.** MSK is also offset QPSK with half-sine pulses. An automated test builds the CPM waveform and confirms that I and Q are ±cos and ±sin arcs, each constant in sign over two symbols. The second view explains why coherent MSK detection reaches the same error rate as BPSK, Q(√(2Eb/N0)).

**Spectrum** (unit area, f measured from the carrier): **(textbook)**

$$S(f) = \frac{16T}{\pi^2}\left[\frac{\cos 2\pi fT}{1-16f^2T^2}\right]^2$$

**Numerical example.** At a fictional 100 ksym/s, MSK deviates ±25 kHz. 99 % of the power lies in 1.18 × 100 = 118 kHz.

## 1.5 GMSK

GMSK passes the rectangular data stream through a Gaussian low-pass filter before frequency modulation:

$$g(t)=\frac{1}{2T}\left[Q\!\left(k\frac{t-T/2}{T}\right)-Q\!\left(k\frac{t+T/2}{T}\right)\right],\qquad k=\frac{2\pi BT}{\sqrt{\ln 2}}$$

**(derived, [06.3](06-derivations.md#63-gaussian-frequency-pulse))** Q is the Gaussian tail function; B the 3 dB bandwidth of the filter (Hz). GSM specifies BT = 0.3, h = 1/2 and 1625/6 ksym/s [TS 45.004, clause 2]; this document uses BT as a free parameter.

**What BT does.** Smaller BT spreads each bit over more symbols. That narrows the spectrum and introduces intersymbol interference by design.

| BT | 99 % bandwidth × T | Power at 1.5/T offset, in a 1/T band | Distance loss against MSK |
|---|---|---|---|
| ∞ (MSK) | 1.182 | −29.5 dB | 0 dB |
| 0.5 | 1.030 | −41.1 dB | 0.13 dB |
| 0.3 | 0.909 | −54.8 dB | 0.49 dB |
| 0.25 | 0.855 | −63.6 dB | 0.74 dB |
| 0.2 | 0.787 | −74.4 dB | 1.16 dB |
| 0.15 | 0.698 | −90.1 dB | 1.88 dB |

Bandwidth and leakage come from the exact spectrum, without simulation noise; the distance loss is −10 log₁₀(d²min/2) under ideal maximum-likelihood sequence detection. The bandwidths agree with [Murota & Hirade 1981, Table I] within 0.01 and with the GMSK rows of [SM.328-12, Table 10] within 0.01. The MSK row of that table is higher than theory; the likely cause is explained in the [quality review](11-scientific-quality-review.md#1-msk-occupied-bandwidth).

![Spectra](../../simulations/rf-dsp/figures/png/fig05_spectral_comparison.png)

**Reading the table.** Going from MSK to BT = 0.3 buys 25 dB less leakage for half a decibel. Going on to BT = 0.2 buys another 20 dB for 0.7 dB more, and a longer trellis on top of whatever memory the radio channel adds. BT = 0.3 is a balanced point, not an optimum of any single criterion. **(judgement)**

**The bandwidth can exceed the channel spacing.** For 270.833 ksym/s and BT = 0.3 the 99 % bandwidth is 0.909 × 270.833 ≈ 246 kHz **(derived)**. A 200 kHz carrier raster therefore implies overlapping neighbours, which is a system design choice and not a filtering defect.

### Error performance

With ideal sequence detection, for high Eb/N0,

$$P_b \approx Q\!\left(\sqrt{d^2_{min}\,E_b/N_0}\right),\qquad d^2_{min}=1.787 \text{ for } BT=0.3$$

where d² is squared Euclidean distance divided by 2Eb and antipodal signalling has 2. **(derived, [06.4](06-derivations.md#64-cpm-distance-and-union-bound))** The simulated Viterbi detector reaches 4.84·10⁻⁴ at 8 dB against a union bound of 4.74·10⁻⁴.

> **A common misquotation.** Many texts give P_b = Q(√(2·0.68·Eb/N0)) as "the" GMSK error rate. In [Murota & Hirade 1981] 0.68 is a fit to *measured* error rates of their coherent hardware at BT = 0.25 (16 kbit/s, Gaussian receive filter with B_iT ≈ 0.63), with 0.85 for the same hardware sending MSK. It contains implementation loss. The ideal factor at BT = 0.25 is d²/2 = 0.84. The two differ by 0.9 dB. The paper gives no measured factor for BT = 0.3.

## 1.6 Occupied bandwidth and spectral efficiency

**Occupied bandwidth** contains the fraction 1−β of the mean power, with β/2 beyond each edge; β = 1 % unless stated otherwise [SM.328-12]. It depends on the chosen percentage: MSK needs 1.3 times the bandwidth of GMSK (BT = 0.3) at 99 %, but 2.4 times at 99.9 %. Never quote a bandwidth without the percentage.

**Spectral efficiency** η = Rb/B (bit/s/Hz) needs the same care, since B may be occupied bandwidth, channel spacing or noise bandwidth. For linear modulation with roll-off α, η = log₂M/(1+α).

**Shannon limit.** Reliable communication needs Eb/N0 ≥ (2^η − 1)/η, or −1.59 dB as η → 0. **(textbook)**

## 1.7 Comparison

Eb/N0 for a bit error rate of 10⁻³ in white noise, uncoded. "Leakage-safe" means the spectrum survives a saturated amplifier.

| Scheme | Eb/N0 (dB) | Bandwidth efficiency (bit/s/Hz) | Envelope | Detection used | Leakage-safe |
|---|---|---|---|---|---|
| BPSK, RRC 0.35 | 6.79 | 0.74 | varies | coherent | no |
| QPSK, RRC 0.35 | 6.79 | 1.48 | varies | coherent | no |
| π/4-DQPSK, RRC 0.35 | 9.20 | 1.48 | varies less | differential | no |
| 8-PSK, RRC 0.35 | 10.01 | 2.22 | varies | coherent | no |
| 16-QAM, RRC 0.35 | 10.52 | 2.96 | varies, carries data | coherent | no |
| 2-FSK, orthogonal, h = 1 | 10.94 | 0.50 | constant | non-coherent | yes |
| 4-FSK, orthogonal, h = 1 | 8.35 | 0.50 | constant | non-coherent | yes |
| MSK | 7.34 | 0.85 (99 %) | constant | sequence, unknown start phase | yes |
| GMSK, BT 0.3 | 7.47 | 1.10 (99 %) | constant | sequence, unknown start phase | yes |

The FSK rows use tone spacing 1/T and the approximate bandwidth M/T. The CPM rows use the union bound for the data symbols themselves, which counts two bit errors for each minimum-distance event; differential precoding removes most of that penalty, and with it MSK equals BPSK. Do not read the 0.6 dB between BPSK and MSK as a property of the waveform.

![Error rates](../../simulations/rf-dsp/figures/png/fig09_ber_awgn.png)

### Narrowband 4-FSK

Land mobile systems often use 4-level FSK with small modulation index and filtering, non-orthogonal tones and a frequency discriminator. It halves the symbol rate for a given bit rate and tolerates simple, cheap receivers. Its distance is smaller than that of orthogonal 4-FSK, so the 8.35 dB above does **not** apply to it. No such scheme was simulated here.

## 1.8 Why constant envelope suits mobile radio

A power amplifier is most efficient near saturation, where output no longer follows input. The laboratory applies a memoryless saturation model (Rapp, smoothness 2, 1 dB back-off):

| Signal | Leakage at 1.5/T before | After |
|---|---|---|
| QPSK, RRC 0.35 | −74.9 dB | −29.1 dB |
| GMSK, BT 0.3 | −54.6 dB | −54.6 dB |

![Spectral regrowth](../../simulations/rf-dsp/figures/png/fig07_spectral_regrowth.png)

The linear signal starts 20 dB cleaner and ends 25 dB dirtier. To stay clean it needs back-off (less power, more heat) or linearisation.

| Requirement of the link | Favours | Reason |
|---|---|---|
| Battery or mast amplifier efficiency, long range | Constant envelope | Full saturated power |
| Strong neighbours on adjacent carriers | Smooth-phase CPM or linear with a linear amplifier | Low leakage |
| Limited by noise at long range | Low order, coherent or sequence detection | Lowest Eb/N0 |
| Limited by spectrum at short range | High-order QAM in OFDM | Efficiency; amplifier linearity can be afforded |
| Very simple receiver | FSK with discriminator, DQPSK | No phase tracking |
| Long delay spread at high rate | OFDM | One-tap equalisation, at the price of high envelope peaks and Doppler sensitivity |
| Delay spread of a few symbols at modest rate | Single carrier with sequence detection | Turns echoes into diversity |

GMSK fitted a system of the 1980s that was limited by range and amplifier cost, with moderate data rate and room for a trellis equaliser. Modern broadband systems make the opposite choice because linearised amplifiers and spectrum pressure changed the balance. **(judgement)**

## 1.9 Symbol timing

A matched filter must be sampled at the right instant. For QPSK with α = 0.35, noise-free, a static error of 0.1 T gives an error vector magnitude of 13.7 %, and 0.2 T gives 29 %. Receivers estimate timing from transitions or known symbols; this work implements neither acquisition nor tracking and studies only the effect of an error ([05](05-receiver-performance.md#57-sample-clock-error)).
