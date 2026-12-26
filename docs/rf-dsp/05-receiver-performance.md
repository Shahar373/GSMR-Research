# 5. Receiver performance

Generic theory with fictional numbers. Marks are explained in the [index](README.md#how-statements-are-marked). The running example is an invented receiver with 100 kHz noise bandwidth.

## 5.1 Thermal noise

$$N = kTB,\qquad N_0=kT_0=-173.98\ \text{dBm/Hz at }T_0=290\ \text{K}$$

$$N_{dBm}=-173.98+10\log_{10}B+NF$$

| Variable | Meaning | Unit |
|---|---|---|
| k | Boltzmann constant, 1.380649·10⁻²³ | J/K |
| T | temperature; reference T₀ = 290 K [P.372-18] | K |
| B | equivalent noise bandwidth | Hz |
| NF | noise figure, 10 log₁₀F | dB |

**Example.** 100 kHz and NF = 6 dB: −123.98 + 6 = −117.98 dBm.

B is the noise bandwidth of the filter *before the decision*, not the channel spacing. If external noise is above T₀ (traffic, traction, cities), the receiver's own noise figure matters less than the formula suggests.

## 5.2 Noise figure of a chain

$$F=F_1+\frac{F_2-1}{G_1}+\frac{F_3-1}{G_1G_2}+\dots$$

**(textbook, Friis)** F and G linear. A matched attenuator at T₀ has F equal to its loss.

**Example.** Cable 3 dB, low-noise amplifier 20 dB / 1.5 dB, mixer −7 dB / 8 dB, IF 30 dB / 5 dB:

| Order | System noise figure |
|---|---|
| Cable first | 4.97 dB |
| Amplifier at the antenna, then cable | 2.42 dB |

Every decibel before the first amplifier counts in full. Moving it to the antenna gains 2.6 dB of sensitivity and costs linearity, because the amplifier now sees every strong neighbour unfiltered.

## 5.3 Sensitivity

$$S=-173.98+10\log_{10}B+NF+SNR_{req}$$

**Example.** With SNR_req = 10 dB: −107.98 dBm. Sensitivity has meaning only together with an error rate, a channel (static or fading) and a modulation. A static value can overstate usable performance in fading by more than 15 dB.

## 5.4 Signal ratios

| Ratio | Definition | Conversion |
|---|---|---|
| SNR | signal power / noise power in B | — |
| Eb/N0 | energy per *information* bit / noise density | SNR = (Eb/N0)·(Rb/B) |
| Es/N0 | energy per symbol / noise density | (Eb/N0)·log₂M·(code rate) |
| SINR | signal / (noise + interference) | powers add linearly |

**Example.** Signal −90 dBm, noise −112 dBm, co-channel −100 dBm, adjacent −80 dBm with 30 dB rejection: SINR = 9.3 dB, although SNR alone is 22 dB. This link is limited by interference; more power on every transmitter changes nothing.

## 5.5 Error rates

| Quantity | Meaning |
|---|---|
| BER | wrong bits / bits |
| SER | wrong symbols / symbols; with Gray labels BER ≈ SER/log₂M at high SNR |
| FER | wrong frames / frames; uncoded with independent errors FER = 1 − (1 − BER)ⁿ |

**Example.** BER 10⁻⁴ and n = 456 bits: FER = 4.5 %. In fading, errors arrive in bursts, so *fewer* frames fail than this for the same BER, but those that fail are beyond repair by a weak code.

**In white noise** the closed forms (derivations in [06](06-derivations.md)):

| Scheme | Bit error rate |
|---|---|
| BPSK, QPSK (Gray) | Q(√(2Eb/N0)) |
| DBPSK | ½ e^(−Eb/N0) |
| 16-QAM (Gray) | ¾Q(a) + ½Q(3a) − ¼Q(5a), a = √(0.8 Eb/N0) |
| M-FSK, orthogonal, non-coherent | finite sum of exponentials |
| π/4-DQPSK, differential | Q₁(a,b) − ½I₀(ab)e^(−(a²+b²)/2), a², b² = 2(Eb/N0)(1 ∓ 1/√2) |

**In Rayleigh fading** for coherent BPSK

$$P_b=\frac12\left(1-\sqrt{\frac{\gamma}{1+\gamma}}\right)\approx\frac{1}{4\gamma}$$

with γ the mean Eb/N0 (linear). The exponential becomes an inverse law: each tenfold improvement costs 10 dB.

| BER | No fading | Rayleigh | Penalty |
|---|---|---|---|
| 10⁻³ | 6.8 dB | 24.0 dB | 17.2 dB |

![Fading and diversity](../../simulations/rf-dsp/figures/png/fig16_ber_fading_diversity.png)

The error events cluster in fades: the average is dominated by the few per cent of time below about 0 dB.

## 5.6 Frequency offset and phase noise

**Offset.** Three effects: rotation (needs tracking), loss of coherent sums, 20 log₁₀|sinc(ΔfT)|, and signal shifted out of the filter. A static phase error φ turns the BPSK argument into Eb/N0·cos²φ.

**Phase noise.** A free-running oscillator with Lorentzian linewidth β performs a random walk, σ²(τ) = 2πβτ. The error vector magnitude for Gaussian phase error is √(2(1−e^(−σ²/2))) ≈ σ; 5° rms gives 8.7 %. **(derived)** Real synthesisers are phase locked, so their close-in noise is flattened; the model is pessimistic for long times.

Phase noise also mixes a strong neighbour into the wanted channel (reciprocal mixing): the level is P_blocker + L(Δf) + 10 log₁₀B. **Example.** −30 dBm blocker, −125 dBc/Hz, 100 kHz: −105 dBm, 13 dB above the noise floor of the running example.

![Phase noise and gain control](../../simulations/rf-dsp/figures/png/fig36_phase_noise_agc.png)

## 5.7 Sample clock error

A clock error of δ ppm drifts δ·10⁻⁶·N symbols over N symbols: 20 ppm reaches a tenth of a symbol after 5000 symbols. For QPSK with roll-off 0.35, that tenth gives 13.7 % error vector magnitude. Short blocks with fresh timing need no clock tracking; continuous reception does.

![Clock error](../../simulations/rf-dsp/figures/png/fig34_sample_clock.png)

## 5.8 Dynamic range and linearity

| Quantity | Relation |
|---|---|
| Third-order intermodulation | grows 3 dB per dB of input |
| Cascaded IIP3 (worst case, amplitudes add) | 1/P = 1/P₁ + G₁/P₂ + G₁G₂/P₃ + … |
| Spurious-free range | ⅔ (IIP3 − noise floor) |

**(textbook)** **Example.** For the chain of 5.2 with stage intercepts 100, −5, 10 and 5 dBm (input): IIP3 = −9.9 dBm; spurious-free range 72.7 dB. Two −30 dBm signals would create products at −70 dBm, 49 dB above the noise floor. This is why a railway receiver beside a public network may fail with an excellent sensitivity.

## 5.9 Interference

**Co-channel.** Same frequency, cannot be filtered. For equal powers and exponent n the ratio is C/I = (D_i/d)ⁿ per interferer. On a line only one or two cells matter at the first reuse distance, not six as in a plane.

**Adjacent channel.** Two contributions: leakage from the neighbour's spectrum (its transmitter's fault) and finite selectivity (the receiver's). A perfect receive filter removes only the second. The leakage of ideal GMSK is tabulated in [01](01-modulation-and-signal-theory.md#15-gmsk).

For orientation, GSM reference performance assumes C/I_c = 9 dB co-channel and C/I_a1 = −9 dB for the first adjacent channel [TS 45.005].

**Noise-like treatment.** Adding interference to noise is accurate for many interferers and pessimistic for a single constant-envelope one, which never reaches the peaks of Gaussian noise. **(textbook)**

![Adjacent leakage](../../simulations/rf-dsp/figures/png/fig08_adjacent_channel.png)

## 5.10 Quantisation and clock jitter

- Full-scale sine through N ideal bits: 6.02N + 1.76 dB; 12 bits give 74.0 dB.
- Oversampling by R gives 10 log₁₀R more after filtering: 10 MS/s for 100 kHz gives 20 dB.
- Jitter limits a sampled sine to −20 log₁₀(2πfσ): 1 ps allows 64.0 dB at 100 MHz and only 44.0 dB at 1 GHz.
- Back-off matters. A noise-like signal 12 dB below full scale loses resolution, but clips so rarely that this is close to optimum at high resolution. In the laboratory its ratio saturates near 53 dB from clipping alone, whatever the number of bits.

![Quantisation](../../simulations/rf-dsp/figures/png/fig35_quantization_jitter.png)

The converter must hold the *strongest* signal in its band and resolve the *weakest*. The spread of levels, not the modulation, fixes the number of bits.

## 5.11 Automatic gain control

A logarithmic loop, g[n+1] = g[n] + μ(target − level[n] − g[n]) in dB, is linear in decibels. Its time constant −1/ln(1−μ) samples does not depend on level **(derived; tested over 80 dB)**.

| Loop | Effect at speed |
|---|---|
| Fast compared with fading | Constant level, but amplitude information is gone and noise is lifted in fades |
| Slow compared with fading | Channel statistics survive; converter needs headroom for peaks and fades |

In the laboratory, with f_d = 60 Hz and a 30 dB step, the output varies by 1.1 dB (0.5 ms loop) or 4.7 dB (20 ms loop). A burst receiver usually sets gain from the previous burst; at high speed that value may be stale.

## 5.12 Equalisation and channel estimation

An echo longer than a fraction of a symbol creates intersymbol interference.

| Method | Principle | Strength | Weakness |
|---|---|---|---|
| Zero forcing | Inverse filter | Simple | Amplifies noise at spectral nulls |
| Linear MMSE | Balances noise and residual echo | Simple, adaptive | Same limit, softer |
| Decision feedback | Subtracts decided echoes | Handles nulls | Error propagation. Not implemented here |
| Sequence detection (Viterbi) | Best sequence through a trellis | Optimal in white noise | Complexity Mᴸ |

In a test channel [0.6, 1, 0.6] with a spectral null, the MMSE equaliser with 21 taps still made 5.2 % errors at 12 dB, where sequence detection made fewer than 0.002 %. CPM with partial response already needs a trellis, so radio echoes only lengthen it. This is a systematic reason why GMSK and sequence detection belong together. **(judgement)**

![Equalisation](../../simulations/rf-dsp/figures/png/fig31_equalization.png)

**Estimation.** Least squares with known pilots, r = Ah + n:

$$\hat h=(A^HA)^{-1}A^Hr,\qquad E\|\hat h-h\|^2=\sigma^2\,\mathrm{tr}(A^HA)^{-1}\ \ge\ \frac{\sigma^2L}{N}$$

for unit-power pilots, L taps and N usable outputs **(derived)**. Equality needs pilots with ideal autocorrelation. Random pilots of 8 symbols are 1.8 dB worse than the bound, of 64 symbols 0.2 dB. Standards use designed sequences for this reason; none is included here.

**Trade-off at speed.** More pilots lower the noise in the estimate but not its age ([04](04-high-speed-mobility.md#43-coherence-time)).

## 5.13 Diversity

| Combiner | Output SNR (independent, equal Rayleigh branches) | Mean gain, 2 branches |
|---|---|---|
| Selection | max γ_i | 1.8 dB |
| Equal gain | (Σr_i)²/L | 2.5 dB |
| Maximal ratio | Σγ_i | 3.0 dB |

**(derived, simulated)** The mean gain is the smaller benefit. The slope is the larger one: the probability that both of two branches are 10 dB down is 0.9 % (selection) or 0.5 % (maximal ratio) instead of 9.5 %.

**Correlation.** Branches 50 % correlated in power still give most of the gain. For isotropic scattering half a wavelength of spacing suffices; a mast antenna sees a narrow range of angles and needs many wavelengths, or two polarizations.

**Railway use.** Two roof antennas, metres apart *along* the train, see the same fading displaced in time, plus different shadowing and different positions at a cell border. **(judgement)**

![Diversity](../../simulations/rf-dsp/figures/png/fig17_diversity_outage.png)

## 5.14 Link budget

$$P_{rx}=P_{tx}-L_{f,t}+G_t-L_{path}-L_{pen}+G_r-L_{f,r}$$
$$M=P_{rx}-N-SNR_{req}-(M_{fade}+M_{shadow}+M_{int})$$

**Invented example**, 1 GHz, 5 km, RMa line-of-sight loss:

| Item | Value | Running total |
|---|---|---|
| Transmit power | 40.0 dBm | 40.0 |
| Transmit feeder | −3.0 dB | 37.0 |
| Transmit antenna | +15.0 dBi | 52.0 |
| Path loss | −116.8 dB | −64.8 |
| Receive antenna | 0 dBi | −64.8 |
| Receive feeder | −2.0 dB | **−66.8 dBm** received |
| Noise floor | −118.0 dBm | 51.1 dB SNR |
| Required SNR | −10.0 dB | 41.1 |
| Fading margin | −20.0 dB | 21.1 |
| Shadowing margin | −9.9 dB | 11.3 |
| Interference margin | −3.0 dB | **8.2 dB** left |

| Variant | Residual margin |
|---|---|
| As above | +8.2 dB |
| Two receive branches (fading margin 10 dB) | +18.2 dB |
| 3 dB more transmit power | +11.2 dB |
| Inside the carriage, plain glass, 10 dB | +0.2 dB |
| Inside the carriage, coated glass, 28 dB | −17.8 dB |

A 15 dB error in the path loss model would erase the first case, and an error of that size is reported for Hata on a high-speed line [He et al., TAP 2013, clause I, at second hand]. The budget is as good as its least certain line.

![Link budget](../../simulations/rf-dsp/figures/png/fig37_link_budget_waterfall.png)

### Coverage probability

With margin m, deviation σ and exponent n, the probability at the cell edge is Φ(m/σ). Averages look better:

| Edge design (σ = 6 dB, n = 3) | Edge | Average over a disc | Average along a track |
|---|---|---|---|
| No margin | 50 % | 77.3 % | 85.6 % |
| 9.9 dB | 95 % | 98.6 % | 99.2 % |

**(derived; track value also simulated with 200 000 positions)** "98.6 % coverage" and "95 % at the worst place" are the same design. A train cannot avoid the worst place, so a railway specification has to name the interval over which probability is counted.

![Coverage](../../simulations/rf-dsp/figures/png/fig39_coverage_probability.png)
