# 11. Scientific quality review

Seven points were checked again before integration, on 2026-12-25; an eighth was found by comparing this work with the foundation documents. Method: sources were reopened, numbers were recomputed without the laboratory library, and a second reviewer (an AI agent, not a person) answered the source questions without seeing the conclusions. No human expert has reviewed this work.

| # | Point | Result | Open |
|---|---|---|---|
| 1 | MSK 99 % bandwidth | 1.18 confirmed; likely cause of 1.28 found | Cause not confirmed by ITU-R |
| 2 | GMSK factor 0.68 | Fit to measured hardware, confirmed | No measured value for BT = 0.3 |
| 3 | 930 MHz railway fits | 100 m reference holds for two rows only | Original papers not opened |
| 4 | Hata limits | Formula confirmed in two official texts | Upper frequency limit differs between texts |
| 5 | Tunnel formula | Implementation confirmed; evidence weaker than stated before | Validity in a railway tunnel |
| 6 | Confidence intervals | Method sound; reading rules added | Correlated errors make some intervals too narrow |
| 7 | Simulation and measurement | Two wordings corrected | Nothing here is measured |
| 8 | Model errors of 15 and 20 dB | **Misattributed here, corrected** | The earlier papers were not opened |

## 1. MSK occupied bandwidth

| Share of power | 90 % | 95 % | 99 % | 99.8 % |
|---|---|---|---|---|
| Closed-form spectrum, integrated again | 0.777 | 0.911 | **1.182** | 2.067 |
| Murota & Hirade 1981, Table I | 0.78 | – | 1.20 | – |
| SM.328-12, Table 10 | 0.80 | 0.94 | **1.28** | 2.81 |
| Simulated MSK, 4 samples per symbol | 0.80 | 0.94 | 1.27 | 2.82 |
| Simulated MSK, 64 samples per symbol | 0.78 | 0.91 | 1.18 | 2.07 |

SM.328-12 says its values come from a spectrum "calculated … using 10 000 random modulating data values". An earlier version of this work said that the Recommendation gives no derivation; that was wrong.

With only 4 samples per symbol the slowly falling MSK spectrum folds back into the band. This reproduces all four entries to about 0.01. The same sampling leaves the GMSK rows correct, because the Gaussian filter has already removed what would fold. Other explanations were tried and fit worse: one-sided bandwidth, truncated integration, coarse frequency bins, a wrong modulation index.

**Unresolved:** the Recommendation does not state its sampling rate. Undersampling is an inference. *Test:* `test_sm328_msk_row_is_reproduced_by_undersampling`.

## 2. The factor 0.68 for GMSK

Murota & Hirade, p. 1049, eqs. (5) and (6): the "measured static BER performance" can be approximated by ½ erfc √(α·Eb/N0), with α = 0.68 for BT = 0.25 and 0.85 for simple MSK. The hardware used orthogonal coherent detection at 16 kbit/s and a Gaussian filter of B_iT ≈ 0.63.

| | α | Loss against antipodal signalling |
|---|---|---|
| Measured, BT = 0.25 | 0.68 | 1.68 dB |
| Ideal sequence detection, BT = 0.25 | 0.844 | 0.74 dB |
| Ideal sequence detection, BT = 0.3 | 0.893 | 0.49 dB |

So 0.68 is neither a bound nor a property of GMSK, and it does not apply to BT = 0.3. **Unresolved:** the paper gives no measured factor for BT = 0.3.

## 3. Railway fits at 930 MHz

The earlier text said that "A belongs to a 100 m reference distance" for the table as a whole. That was too broad. It is well supported for the two rows with 71.83 dB, weak for the three with 85.5 dB, and not needed for row [69]. Details are in [3.2](03-propagation-comparison.md#railway-fits-at-930-mhz). **Unresolved:** no original paper stating the reference distance could be opened. The rows are quoted and are not used in any calculation.

## 4. Limits of the Hata model

The formula and coefficients are no longer second-hand: TR 43.030, Annex B.1 and P.1546-6, Annex 8 print them, and the code reproduces the results that TR 43.030 tabulates for 900 MHz (90.7 + 31.8 log d for open land, 123.3 + 33.7 log d for cities). *Test:* `test_hata_matches_results_printed_by_3gpp`.

**Unresolved:** the upper frequency limit is 1000, 1500 or 2000 MHz depending on the document ([2.5](02-propagation-models.md#25-okumura-hata)). 900 MHz is inside all of them. What excludes the railway is not frequency but environment, antennas along the track and distances below 1 km.

## 5. Assumptions of the tunnel formula

For a 5 × 6 m concrete section at 1 GHz with smooth walls, the reviewer's separate calculation and the laboratory both give 8.78 dB/km (horizontal) and 6.08 dB/km (vertical).

The evidence behind the formula is thinner than the earlier text suggested. P.2040-4 compares it with one empty pedestrian corridor of 6.4 × 3.0 m, and calls it not applicable when people walk there. The concrete constants start at 1 GHz, so results at 400 and 900 MHz extrapolate them. **Unresolved:** validity in a railway tunnel, above all with a train inside.

`REFERENCE_VERIFIED` on this model means that the formula is implemented as published. It does not mean that a railway tunnel behaves like it.

## 6. Reading the confidence intervals

The intervals describe the uncertainty of the simulation for a given model. They are not a probability statement about one result, and they do not cover errors of the model. Coverage was recomputed: 95.3 % for the stopping rule used here, but 83 % if errors always came in pairs. The table and the list of affected curves are in [8.5](08-laboratory-and-validation.md#85-validation-results).

## 7. Simulation is not measurement

Three kinds of numbers appear in this work:

| Kind | Example | What it supports |
|---|---|---|
| Computed or simulated here | Error rate of GMSK, error floor at 400 km/h | Behaviour of an idealised model with fictional parameters |
| Measured by others, quoted | K-factor in a cutting, shadowing, carriage loss | The lines and vehicles that were measured |
| Measured here | None | – |

Two passages said "measured" for simulated envelope ratios and now say "simulated". In the results file of E04, `lcr_measured` and `afd_measured` are values counted in simulated fading. The names were kept so that the committed results stay unchanged.

No result establishes the performance of a real radio, train or line.

## 8. An error found by comparing sessions

Four passages said that measurements in a 930 MHz cutting differed from common models by 15 to 20 dB. That was wrong. He et al., TAP 2013, clause I, says that "the Hata and Winner models may result in 15 and 20 dB errors" on the Zhengzhou-Xi'an line. It is a statement in the introduction, taken from earlier papers: 15 dB belongs to Hata, 20 dB to Winner, and neither is a result for the cutting. The foundation document `docs/02-rf-physical-layer/06-channel-and-mobility.md` had read it correctly. **Unresolved:** the earlier papers were not opened, and the sign of the error is unknown.

The rest of the comparison agreed. Two independently written libraries give the same values for Doppler shift, shadowing margin, fade rate and duration, the Bessel function and the Hata formula, to rounding. They differ by 0.02 dB in thermal noise (−174 dBm/Hz against 290 K) and by design in the definition of coherence time.
