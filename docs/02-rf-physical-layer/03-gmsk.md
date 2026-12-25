# 3. GMSK

## Definition

GSM uses Gaussian minimum shift keying with BT = 0.3 and h = 1/2 [TS-100959, 2]. EDGE adds 8-PSK, rotated by 3π/8 per symbol. GSM-R changes neither.

**Differential encoding.** Bits $d_i$ become symbols

$$\hat d_i = d_i \oplus d_{i-1}, \qquad \alpha_i = 1 - 2\hat d_i \in \{-1,+1\}$$

A run of equal bits gives $\alpha=+1$ throughout. The all-zeros frequency correction burst is therefore a pure tone.

**Pulse shaping.** Rectangular symbols pass through a Gaussian filter:

$$h(t) = \frac{1}{\sqrt{2\pi}\,\delta T}\,e^{-t^2/(2\delta^2T^2)}, \qquad \delta = \frac{\sqrt{\ln 2}}{2\pi BT}, \qquad g(t) = h(t) * \mathrm{rect}(t/T)$$

where $B$ is the 3 dB bandwidth of the filter: 0.3 × 270.833 kHz = 81.25 kHz.

**Phase.**

$$\varphi(t) = \sum_i \alpha_i\, \pi h \int_{-\infty}^{t-iT} g(u)\,du, \qquad s(t) = \sqrt{\tfrac{2E_s}{T}}\,\cos\!\big(2\pi f_0 t + \varphi(t) + \varphi_0\big)$$

with the integral of $g$ normalised to 1. Each symbol finally turns the phase by $\pm\pi h = \pm 90°$.

## Modulation index

For frequency modulation $h = 2\Delta f\,T$, so

$$\Delta f = \frac{h}{2T} = \frac{270\,833}{4} = 67.7\ \text{kHz}$$

This is the largest deviation, and exactly the offset of the frequency correction tone. h = 1/2 is the smallest index for which the two frequencies are orthogonal over one symbol with coherent detection, hence "minimum" shift keying.

*Comparison for readers from DMR:* DMR 4FSK has h = 0.27 and 1.944 kHz outer deviation at 4800 symbols/s. Both are constant-envelope frequency modulations; GSM is about 56 times faster and needs an equaliser.

## What the Gaussian filter buys and costs

| | MSK (no filter) | GMSK, BT = 0.3 |
|---|---|---|
| Spectrum sidelobes | High | Fall quickly |
| Symbol spread | One period | About three periods: controlled intersymbol interference |
| Minimum distance (normalised, $d^2/2E_b$) | 2.0 | **1.79**, a loss of 0.49 dB |
| Envelope | Constant | Constant: amplifiers may run in saturation |

## Bandwidth: computed results

From the synthetic modulator with random data ([gmsk.py](../../simulations/gsmr_lab/gmsk.py)); values in [results.json](../../simulations/results/results.json). `DERIVED`

| Quantity | Result |
|---|---|
| Bandwidth holding 90 % of the power | 163 kHz |
| Bandwidth holding 99 % of the power | **245 kHz** |
| Power falling in the adjacent 200 kHz channel | −16.7 dB |
| Power falling in the second channel, 400 kHz away | −62 dB |

So a GSM signal is **wider than its channel spacing**. The neighbour at 200 kHz always leaks in, and the system is planned around that: the standard allows an adjacent signal only 9 dB stronger than the wanted one ([chapter 7](07-link-budget-and-interference.md)), and planners avoid adjacent carriers in the same or neighbouring cells.

The ideal modulator meets the transmit limits, measured in 30 kHz relative to the carrier centre:

| Offset | Limit [TS-100910, 4.2.1] | Ideal GMSK |
|---|---|---|
| 100 kHz | +0.5 dB | −8.5 dB |
| 200 kHz | −30 dB | −37.9 dB |
| 250 kHz | −33 dB | −41.1 dB |
| 400 kHz | −60 dB | −72.0 dB |

The remaining margin is what real transmitters may use for phase noise and amplifier distortion.

## Reception in concept

Because of the filter and the multipath channel, a receiver cannot decide symbols one by one. It estimates the channel from the training sequence and searches for the most likely symbol sequence (an MLSE equaliser with the Viterbi algorithm). The standard sets only performance; the algorithm is the maker's choice. No receiver is implemented in this project ([ADR-0002](../decisions/ADR-0002-synthetic-only.md)).
