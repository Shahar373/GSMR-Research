# 8. Laboratory and validation

## 8.1 What it is

An offline Python package (`rfdsplab`), ten experiments with JSON configurations, a runner and a test suite. It needs Python, NumPy, SciPy, Matplotlib and Pytest. It opens no network connection, talks to no device and reads no recorded signal; a test inspects every import to keep it so.

| Module | Content |
|---|---|
| `units` | Constants, conversions, input checks |
| `pathloss` | Free space, two-ray, log-distance, shadowing, Hata, RMa, knife edge, Fresnel, tunnel, film, polarization |
| `fading` | Rayleigh, Rice, Nakagami; two Doppler process generators; crossing statistics |
| `modulation` | PSK, QAM, π/4-DQPSK, RRC, CPM/MSK/GMSK, amplifier model |
| `spectral` | Exact CPM spectrum, Welch estimate, occupied bandwidth, adjacent power |
| `ber_theory` | Closed forms in noise and fading, CPM distance and union bound |
| `detection` | Sequence detectors for generic CPM and a known symbol-spaced channel |
| `channel` | Noise, frequency and clock offset, phase noise, quantiser, multipath, delay statistics |
| `mobility` | Doppler, coherence time, mast passage, conceptual cell change |
| `receiver` | Noise, cascades, dynamic range, impairment formulas, gain control |
| `equalization`, `diversity` | Least-squares estimation, MMSE equaliser, combining |
| `linkbudget` | Itemised budget, edge, disc and track coverage |
| `montecarlo` | Seeding, stopping, confidence intervals |

**Not included on purpose:** standard training sequences, burst or frame formats, channel acquisition, message decoding, hardware interfaces, file readers for recordings, real sites or frequencies. The sequence detectors know timing, phase and channel by construction.

## 8.2 Running it

The laboratory needs Python 3.12 or later. For a clean environment follow [requirements](../../requirements/README.md).

```bash
python -m pip install -r requirements/rf-dsp/requirements.txt
```

```bash
python tools/rf-dsp/run_experiments.py
```

```bash
python -m pytest tests/rf-dsp
```

All ten experiments take about 20 seconds on four cores, the tests about 30. `--only e07_path_loss` runs one experiment; `--output DIR` writes elsewhere and leaves the committed results alone.

## 8.3 Reproducibility

- Each configuration holds one seed. A random stream is derived from the seed **and** a label (experiment, scheme, sweep point), so adding a point does not change the others.
- Repeating the run gives byte-identical PNG, SVG and JSON files on the same machine and library versions. This was checked for all 90 files.
- Across machines, floating-point libraries may differ in the last digits. The regression test therefore compares numbers with a relative tolerance of 10⁻⁶.
- A separate test changes the seed and confirms that random results change while theoretical values do not.

## 8.4 Experiments

| ID | Subject | Figures | Main check |
|---|---|---|---|
| E01 | Waveforms, I/Q, phase | 01–04 | Deviation, envelope |
| E02 | Spectra, bandwidth, amplifier | 05–08 | Published tables, closed form |
| E03 | Error rates in noise | 09–11 | Exact theory, union bound |
| E04 | Fading statistics | 12–15 | Distribution tests, J₀, crossing theory |
| E05 | Error rates in fading, diversity, Doppler floor | 16–18 | Closed forms |
| E06 | Doppler, coherence time, mast passage, cell change | 19–22 | Derivatives, limit without shadowing |
| E07 | Path loss, diffraction, tunnel, penetration | 23–28 | Standards, characteristic equation |
| E08 | Multipath, equalisation, estimation | 29–32 | Exponential profile, error covariance |
| E09 | Offsets, clock, converter, phase noise, gain control | 33–36 | Closed forms |
| E10 | Link budget, coverage, Monte Carlo behaviour | 37–40 | Integration, interval coverage |

## 8.5 Validation results

320 automated tests pass (NumPy 2.5.5, SciPy 1.18.1, Matplotlib 3.11.2, Python 3.13).

| Kind | Examples | Tolerance |
|---|---|---|
| Unit | Conversions, mappings, noiseless detection | Exact or 10⁻⁹ |
| Dimensional consistency | Lengths × s and frequency ÷ s leave loss, ν and dB-per-length × length unchanged for s = 0.01, 3, 250 | 10⁻⁶ dB |
| Analytical identities | Rice K→0 is Rayleigh; two-branch combining equals Nakagami m = 2; duration × rate = probability | 10⁻⁶ relative |
| Published values | Occupied bandwidth against two publications; P.525, P.526 and P.530 forms; tunnel closed form against the characteristic equation | Rounding of the source |
| Distribution | Kolmogorov-Smirnov at 0.1 %, 50 000 samples; plus a test that the check *can* reject | p > 0.001 |
| Simulation against theory | Error rates, outage, correlation, crossings, estimation error | 3.5–4.5 standard errors or stated % |
| Regression | All experiment results | 10⁻⁶ relative |
| Edge and invalid input | Zero speed, single tap, zero errors, NaN, negative, out-of-range | Defined result or `ValueError` |
| Documentation | 64 worked numbers and the ten-speed table recomputed | Last printed digit |

### Monte Carlo sample counts

Bits simulated per curve, 95 % Clopper-Pearson intervals:

| Curve | Points | Total bits | Fewest errors at a point | Points containing theory |
|---|---|---|---|---|
| QPSK, white noise | 5 | 2.7 M | 402 | 5 |
| π/4-DQPSK | 6 | 1.8 M | 415 | 6 |
| 16-QAM | 7 | 4.6 M | 423 | 7 |
| 2-FSK, 4-FSK | 13 | 7.5 M | 211 | 12 |
| MSK, GMSK 0.3, GMSK 0.2 | 21 | 6.3 M | 44 | bound only |
| BPSK, Rayleigh and Rice | 15 | 10.6 M | 409 | 14 |
| Combining, 1, 2, 4 branches | 12 | 6.0 M | 419 | 12 |
| Doppler floor | 19 | 18.2 M | 325 | 19 |
| Equalisers | 24 | 6.7 M | 0 | no closed form |

77 points have an exact theoretical value and 75 intervals contain it. If all is correct, about four misses are expected on average, and anything from one to eight is ordinary. Two misses neither prove the code nor cast doubt on it.

**How to read an interval.** "95 %" describes the method: over many repetitions, about 95 % of such intervals contain the true value *of the simulated model*. It is not a 95 % probability that this one does, and it says nothing about a real radio. Errors in the model, its assumptions or its parameters are outside every interval in this work.

The method was tested in two ways. In E10, 95.1 % of 2000 intervals contained the true value; that figure itself is known only to within 94.1–96.0 %. A separate calculation for the [quality review](11-scientific-quality-review.md) covers cases where the assumptions fail:

| Situation | Intervals containing the true value |
|---|---|
| Fixed number of bits, about 400 errors | 95.3 % |
| Fixed number of bits, about 10 errors | 97.6 % (the method is cautious for small counts) |
| Stop after 400 errors, as the laboratory does | 95.3 % |
| Errors always in pairs | **83 %** |
| Errors always in runs of four | **66 %** |

**Caveats.**

- Intervals assume independent errors. Sequence detectors and differential detection produce errors in pairs or bursts, so their intervals are too narrow. This concerns the MSK, GMSK, π/4-DQPSK, Doppler-floor and equaliser curves.
- Stopping at a fixed error count biases the estimate by about 1/errors, 0.25 % at 400. The interval is hardly affected.
- The equaliser curve has a point with zero errors. It is an upper limit, not a rate.

### What each label rests on

| Label | Applied to |
|---|---|
| `ANALYTICALLY_VERIFIED` | Modulation structure, exact spectra, two-ray, coherence time, noise relations, budget arithmetic |
| `SIMULATION_VERIFIED` | Error rates, fading statistics, diversity, estimation, offsets, gain control |
| `REFERENCE_VERIFIED` | P.525, P.526, P.530, P.2040, TR 38.901 formulas; Hata formula as printed in TR 43.030; GMSK bandwidth |
| `NOT_VALIDATED` | Tunnel break distance; cell-change model with shadowing; carriage scenarios; all invented profiles |
| `HARDWARE_NOT_TESTED` | Everything |

**A simulation that matches its theory proves consistent implementation of that theory. It does not establish the performance of any real radio, train or line.**

## 8.6 Defects the validation found

Kept because they show what the tests are worth.

1. A coherence-bandwidth search built a 9 GB matrix and was killed by the operating system. It now works in blocks.
2. An integer modulation index caused an overflow instead of a clear error.
3. Matplotlib derived some SVG identifiers from memory addresses, so four files differed between runs. They are now renumbered.
4. One printed value (channel correlation at 80 km/h) had been rounded twice.
5. The tunnel formula levels off 0.07 % away from the exact solution. The cause is the rounded constant 4.34 in P.2040-4, not the code.
