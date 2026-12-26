# S15 technical report: validation of the RF and signal models

## 1. Result

The laboratory's mathematics is sound. Of 513 comparisons between saved results and independently derived references, none fails. The desktop calculator's wavelength and maximum Doppler formula is correct.

The review found no wrong formula in the laboratory. It found:

1. **A result decided by rounding noise.** The known `e08_multipath` difference between NumPy 2.3.5 and 2.5.5 is an exact tie between two equaliser delays. It also appears with every version pinned, if the processor is different. Both answers are equally right (S15-D-01, S15-D-02).
2. **Two errors in the desktop's spectrum figures**, which no installed driver reaches today: a noise floor up to 5.4 dB too low and a peak position up to one bin off (S15-D-06, S15-D-07).
3. **Regression checks with blind spots.** Two delay values could change by 2 % and 8 % unnoticed (S15-D-03).
4. **Four places where a better or missing theory now exists**, among them exact error rates for the linear equaliser, for which the laboratory's documentation says "no closed form" (S15-D-04, 08, 09, 12).
5. **One open question** about a published tunnel formula (S15-D-10).

All 14 findings are in the [register](discrepancies.md).

## 2. Scope and method

Reviewed: `simulations/rf-dsp` (ten experiments), `simulations/gsmr_lab`, `apps/desktop/gsmr_analyzer/ui/results_lab.py`, `apps/desktop/gsmr_analyzer/sources/rf.py`, and documents 01 to 11 in `docs/rf-dsp`. Findings that S2 already registered as S2-D-01 to S2-D-13 are not repeated.

The references in `s15ref` were derived from first principles ([derivations](derivations.md)) and use only the Python standard library. They share no code, no random numbers and no numerical library with the laboratory. Where possible they also take a different mathematical route: a density integral instead of a closed form, or the reflection loss of rays instead of a waveguide equation.

Saved values were compared only where the assumptions coincide. Three kinds of comparison are kept apart:

| Kind | Meaning | Limit |
|---|---|---|
| Formula | Two computations of the same exact quantity | 1e-6 relative or tighter |
| Numeric | One side is sampled or truncated | The expected size of that error |
| Statistical | A counted or estimated value | 4 standard deviations |

<!-- summary -->
| Source | Formula | Numeric | Statistical | Largest distance (σ) | Failed |
|---|---|---|---|---|---|
| e01 | 1 | 0 | 0 | – | 0 |
| e02 | 0 | 32 | 0 | – | 0 |
| e03 | 36 | 29 | 31 | 2.52 | 0 |
| e04 | 14 | 3 | 7 | 1.33 | 0 |
| e05 | 47 | 0 | 47 | 2.05 | 0 |
| e06 | 117 | 0 | 0 | – | 0 |
| e07 | 12 | 4 | 2 | 1.19 | 0 |
| e08 | 18 | 0 | 26 | 1.75 | 0 |
| e09 | 0 | 18 | 0 | – | 0 |
| e10 | 24 | 0 | 4 | 1.64 | 0 |
| gsmr_lab | 34 | 4 | 3 | 0.97 | 0 |
<!-- end -->

The 112 counted values with a known deviation have a root mean square distance of 0.90 standard deviations, and two lie beyond 2. That is what correct simulations with honest error bars look like. The remaining 8 statistical rows check that the sequence detector lies between its bounds.

In addition, 294 reference vectors were run against the laboratory's own functions, with NumPy 2.5.5 and 2.3.5. None was outside its tolerance. The [integration proposal](integration-proposal.md#4-reference-vectors) shows how to repeat this.

## 3. Findings by subject

### 3.1 Doppler and the desktop calculator

λ = c/f and f_d = v/λ agree with the reference to 1e-14 at 0, 0.1, 30, 350 and 500 km/h and from 0.01 to 6000 MHz. The test evaluates the two expressions in the source file, without Qt.

<!-- mobility -->
| Speed (km/h) | Speed (m/s) | Carrier (MHz) | Wavelength (m) | Maximum Doppler (Hz) | Coherence time, 50 % (ms) |
|---|---|---|---|---|---|
| 0 | 0.0000 | 876 | 0.342229 | 0.0000 | ∞ |
| 0 | 0.0000 | 925 | 0.324100 | 0.0000 | ∞ |
| 0 | 0.0000 | 1000 | 0.299792 | 0.0000 | ∞ |
| 30 | 8.3333 | 876 | 0.342229 | 24.3502 | 9.9423 |
| 30 | 8.3333 | 925 | 0.324100 | 25.7122 | 9.4157 |
| 30 | 8.3333 | 1000 | 0.299792 | 27.7970 | 8.7095 |
| 120 | 33.3333 | 876 | 0.342229 | 97.4007 | 2.4856 |
| 120 | 33.3333 | 925 | 0.324100 | 102.8489 | 2.3539 |
| 120 | 33.3333 | 1000 | 0.299792 | 111.1880 | 2.1774 |
| 250 | 69.4444 | 876 | 0.342229 | 202.9182 | 1.1931 |
| 250 | 69.4444 | 925 | 0.324100 | 214.2686 | 1.1299 |
| 250 | 69.4444 | 1000 | 0.299792 | 231.6417 | 1.0451 |
| 350 | 97.2222 | 876 | 0.342229 | 284.0854 | 0.8522 |
| 350 | 97.2222 | 925 | 0.324100 | 299.9760 | 0.8071 |
| 350 | 97.2222 | 1000 | 0.299792 | 324.2984 | 0.7465 |
| 500 | 138.8889 | 876 | 0.342229 | 405.8363 | 0.5965 |
| 500 | 138.8889 | 925 | 0.324100 | 428.5372 | 0.5649 |
| 500 | 138.8889 | 1000 | 0.299792 | 463.2835 | 0.5226 |
<!-- end -->

876 and 925 MHz are the lowest and the highest frequency of the UIC band (876-880/921-925 MHz); 1 GHz is the laboratory's generic carrier. The shift at an angle α is the maximum times cos α. Special relativity adds less than 0.0001 Hz at 500 km/h and 925 MHz, so the first-order formula is enough.

### 3.2 Path loss

Free space, two-ray, knife edge, Fresnel zone, thin film and the smooth-wall tunnel were derived again and agree. The tunnel was obtained from ray reflections. It meets the laboratory's exact mode solution within 1 % at 1 GHz and above and within 5 % at 400 MHz.

Hata and the rural-macro model are fits to measurements. They were checked for correct transcription only; nobody can derive them. The roughness and tilt terms of the tunnel were transcribed as well. An attempt to derive the roughness term gave twice the published value (S15-D-10).

### 3.3 Fading and multipath

All fading error rates, crossing rates, fade durations, outages, delay moments and coherence bandwidths agree. One systematic effect became visible: crossings are counted on samples, so fades shorter than a sample are missed. At −25 dB the saved count is 5.1 % below the continuous theory. The theory for a sampled envelope predicts 4.2 % (S15-D-04).

The linear equaliser now has an exact error rate, and the sequence detector has bounds:

<!-- equaliser -->
| Eb/N0 (dB) | No equaliser | Linear, exact | Linear, saved count | Linear, designed for real noise | Sequence detector, lower bound | Upper bound |
|---|---|---|---|---|---|---|
| 0 | 0.21878 | 0.19189 | 0.19207 | 0.18646 | 6.8e-02 | – |
| 2 | 0.19576 | 0.16600 | 0.16634 | 0.15861 | 4.2e-02 | – |
| 4 | 0.18032 | 0.14188 | 0.14138 | 0.13263 | 2.0e-02 | 2.5e-01 |
| 6 | 0.17449 | 0.11849 | 0.11748 | 0.10836 | 7.1e-03 | 5.8e-02 |
| 8 | 0.17819 | 0.09536 | 0.09570 | 0.08584 | 1.4e-03 | 8.8e-03 |
| 10 | 0.18826 | 0.07315 | 0.07336 | 0.06530 | 1.3e-04 | 6.1e-04 |
| 12 | 0.20118 | 0.05293 | 0.05200 | 0.04709 | 3.0e-06 | 1.2e-05 |
| 14 | 0.21503 | 0.03557 | 0.03551 | 0.03174 | 8.9e-09 | 2.9e-08 |
<!-- end -->

The unequalised error rate rises above 6 dB. This is real: this channel closes the eye, and noise sometimes helps. The fifth column shows that the equaliser would make about 11 % fewer errors at 12 dB, or need about 0.65 dB less at an error rate of 5 %, if it were designed for the noise that BPSK really sees (S15-D-08).

### 3.4 Noise, uncertainty and the desktop's spectrum figures

Noise floor, link budgets, shadowing margins, coverage and confidence intervals agree. The confidence intervals are correctly computed for independent errors. Errors behind an equaliser come in groups, so those intervals are somewhat too narrow.

`quality()` in the desktop reads the noise floor as the 25th percentile of the bins. For averaged noise this quantile lies below the mean by an amount that follows from the gamma distribution:

<!-- floor -->
| Periodograms averaged | Error of the noise floor (dB) | Pure-noise bins that pass as signal |
|---|---|---|
| 1 | −5.41 | 31.8 % |
| 4 | −1.98 | 0.97 % |
| 16 | −0.85 | 0.00 % |
| 64 | −0.39 | 0.00 % |
| 256 | −0.19 | 0.00 % |
<!-- end -->

With one or four periodograms, pure noise is reported as a signal that fills almost the whole span. The receiver package `apps/rf` already corrects this effect; the desktop does not. The desktop has no device driver, so users cannot meet the error today.

### 3.5 Modulation

Error rates of QPSK, π/4-DQPSK, 16-QAM and FSK agree with integrals over the decision regions. Occupied bandwidths of MSK and GMSK agree to 7e-4 or better, minimum distances to 2.3e-4. The saved union bound of GMSK is up to 2.4 % below the converged value because it uses four samples per symbol. This is less than 0.02 dB (S15-D-14).

### 3.6 Numerical reproducibility

All ten experiments were run in eight environments (NumPy 2.0.2 to 2.5.5, SciPy 1.14.1 to 1.18.1, Python 3.12 and 3.13) and with two other processor types.

- The random streams are identical in all of them.
- SciPy versions change only digits below 1e-6.
- One curve differs: the linear equaliser in e08, at 12 dB, and on one processor type also at 10 dB.

**Cause.** The channel 0.6, 1, 0.6 is symmetric, so decision delays 10 and 12 have exactly the same mean square error. At 0, 10 and 12 dB they are the best ones. This was proved with rational arithmetic. `argmax` then picks the one that the last bit of the linear algebra library favours, and the simulation continues with other noise samples.

| NumPy 2.5.5, SciPy 1.18.1, all pinned | Errors at 10 dB | Errors at 12 dB |
|---|---|---|
| AVX-512 processor (committed values) | 12911 | 9152 |
| The same, `OPENBLAS_CORETYPE=Nehalem` | 12911 | 9158 |
| The same, `OPENBLAS_CORETYPE=Sandybridge` | 12907 | 9158 |

**Consequence.** The exact error rate is 0.0529331 for both delays, so no conclusion of S2 changes. But pinned versions alone do not make the regression test pass everywhere.

**Remedy.** A tie rule that takes the first delay within 1e-12 of the maximum. Applied in memory, it gave identical counts in all four environments tried, including Sandybridge: 12907 at 10 dB and 9158 at 12 dB. Both committed points would have to be regenerated.

## 4. Checks run

Environment: Linux x86-64, 26 December 2026. "Pinned" is Python 3.13.18, NumPy 2.5.5, SciPy 1.18.1, Matplotlib 3.11.2.

| Command | Environment | Result |
|---|---|---|
| `pytest tests simulations`, before any change | Pinned | 3434 passed, 3 skipped |
| The same | NumPy 2.3.5 | 1 failed (`e08_multipath`), 3433 passed, 3 skipped |
| `pytest`, whole repository, with S15 | Foundation (NumPy 2.5.3, no SciPy) | 3469 passed, 13 skipped, 7 expected failures |
| `pytest tests/rf-dsp research/s15` | Pinned | 516 passed, 7 expected failures |
| `pytest research/s15` | NumPy 2.5.5, 2.3.5, 2.0.2 | 112 passed, 7 expected failures in each |
| `tools/validate_repo.py` | Foundation | No problems found |
| `simulations/run_all.py --check` | Foundation | Results match |

The last three `pytest` rows and `run_all.py` were run in parts at the same time; the counts are sums. Nine of the skips are the RF/DSP tests, which need SciPy and Matplotlib and ran in the pinned environment. **The desktop tests that need PySide6 were not run**; S15 changes no file that they use.

## 5. Assumptions and residual risks

- **Agreement is not validity.** Both sides solve the same idealised models: isotropic scattering, known timing, thermal noise, empty straight tunnels. No measurement was used, so nothing here says how well they describe a railway.
- **One author.** The references and the comparison were written in one session. They found one error of their own: the first MSK bandwidth was 1.5 % off because an integration interval was cut in the wrong place. A second method exposed it. An error shared by reference and laboratory would stay hidden.
- **Not covered:** the cell-change model, amplifier and AGC models, clock drift, combining with correlated branches, and the desktop's animated radio scene.
- **Speed range.** The laboratory's speed table ends at 400 km/h; the desktop calculator allows 500. The formulas hold there, but no saved result covers it.
- **Processor types were emulated** through OpenBLAS on one machine. ARM, macOS and Windows were not tested.
