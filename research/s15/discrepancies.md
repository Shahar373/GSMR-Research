# S15 discrepancy register

IDs are permanent. "Confirmed" means reproduced here by a test or tool; "open" means that evidence is missing. Every entry concerns the base commit named in the [README](README.md). No production file was changed. Findings S2-D-01 to S2-D-13 are in the [S2 register](../rf-dsp/discrepancies.md) and are not repeated.

| ID | Subject | Status | Effect | Owner |
|---|---|---|---|---|
| S15-D-01 | Equaliser delay decided by rounding | Confirmed | Regression test fails on other NumPy versions | Laboratory |
| S15-D-02 | Pinned versions do not pin the result | Confirmed | The same test fails on other processors | Laboratory |
| S15-D-03 | Absolute tolerances hide changes | Confirmed | Some saved values are hardly guarded | Laboratory, foundation |
| S15-D-04 | Crossings counted on samples | Confirmed | Count 4 % below theory at −25 dB, by design | Laboratory |
| S15-D-05 | Random labels can collide | Confirmed, latent | None today | Laboratory |
| S15-D-06 | Desktop noise floor too low | Confirmed, latent | Up to 5.4 dB; noise shown as signal | Desktop |
| S15-D-07 | Desktop peak offset | Confirmed, latent | Up to one bin | Desktop |
| S15-D-08 | Equaliser designed for twice the noise | Confirmed | About 0.65 dB at 5 % error rate | Laboratory |
| S15-D-09 | "No closed form" for equalisers | Confirmed | Documentation; 8 points lack a theory column | Laboratory |
| S15-D-10 | Factor 2 in tunnel roughness loss | **Open** | Unknown | Laboratory |
| S15-D-11 | Two definitions of EVM | Confirmed | 3 % at 0.3 rad | Laboratory |
| S15-D-12 | Finite number of waves in the foundation | Confirmed | 0.35 % on burst loss | Foundation |
| S15-D-13 | Desktop calculator display | Confirmed | Precision and missing angle | Desktop |
| S15-D-14 | GMSK union bound sampled coarsely | Confirmed | Up to 2.4 % (0.02 dB) | Laboratory |

## S15-D-01: equaliser delay decided by rounding

- **Where:** `linear_equalizer` in `simulations/rf-dsp/rfdsplab/equalization.py`, the line with `np.argmax(proj)`.
- **Observed:** with NumPy 2.4.6 and older the point at 12 dB has 9158 errors instead of 9152 in 176 000 bits, a relative change of 6.6e-4 against a tolerance of 1e-6.
- **Cause:** delays 10 and 12 are exactly equal for this symmetric channel ([proof](derivations.md#5-multipath-and-equalisers)). The last bit of the matrix product decides.
- **Reproduce:** `python3 research/s15/tools/reproduce_tie.py`. *Tests:* `test_tie_is_exact`, `test_plain_argmax_is_right_only_up_to_the_tie`.
- **Proposal:** choose the first delay within 1e-12 of the maximum and regenerate `e08_multipath`. Expected counts: 12907 at 10 dB and 9158 at 12 dB, others unchanged.
- **Physical meaning:** none. Both delays have the exact error rate 0.0529331.

## S15-D-02: pinned versions do not pin the result

- **Observed:** with the pinned manifest, `OPENBLAS_CORETYPE=Nehalem` changes the point at 12 dB and `Sandybridge` those at 10 and 12 dB. The regression test would fail there.
- **Evidence:** [version-matrix.json](evidence/version-matrix.json).
- **Proposal:** S15-D-01 removes the known case. In addition, compare counted errors statistically (`counts_agree` in the [proposal](integration-proposal.md)), so that a change of six errors is not a failure while a real shift still is.

## S15-D-03: absolute tolerances hide changes

- **Where:** `close` in `tests/rf-dsp/test_rfdsp_laboratory.py` (absolute 1e-9) and in `simulations/run_all.py` (absolute 5e-3).
- **Observed:** delays are stored in seconds. The mean delay of the first profile, 12.1 ns, may change by 8.3 % and its rms delay, 48 ns, by 2.1 % without a failure. In the foundation the correlation at 350 km/h may move by 41 % and the fade durations at 500 km/h by 5 %.
- **Reproduce:** `python3 research/s15/tools/tolerance_audit.py`.
- **Note:** the saved values themselves are right; S15 compares them with 1e-9 relative. Some of the foundation's entries are random counts, for which a loose limit is intended.
- **Proposal:** scale the absolute part to the quantity, or store delays in microseconds.

## S15-D-04: crossings counted on samples

- **Where:** experiment e04, 10 kHz sampling at 100 Hz Doppler.
- **Observed at −25 dB:** counted 13.34/s, continuous theory 14.05/s, theory for a sampled envelope 13.46/s.
- **Position:** the simulation is right. The comparison column uses the wrong theory for deep levels.
- **Proposal:** add the sampled theory, or state the effect below the figure.

## S15-D-05: random labels can collide

- **Where:** `rng_for` in `rfdsplab/montecarlo.py`.
- **Observed:** `rng_for(1, "abcd", "e")` and `rng_for(1, "abcde")` give the same stream, because the words of the labels are joined without borders. `0` and `0.0` give different streams.
- **Effect:** none today. All 1877 streams of the ten experiments were recorded and are distinct.
- **Proposal:** put the length of each label before its word. This changes every random stream, so do it only when the results are regenerated anyway.

## S15-D-06: desktop noise floor too low

- **Where:** `quality` in `apps/desktop/gsmr_analyzer/sources/rf.py`.
- **Observed:** the 25th percentile is taken as the noise level. It is 5.41 dB too low for one periodogram, 1.98 dB for four, 0.39 dB for 64. For one or four periodograms, pure synthetic noise is reported as occupying about 98 % of the span.
- **Why it was missed:** the existing test uses 64 periodograms and allows 1 dB.
- **Effect today:** none for users, because no device driver is installed.
- **Proposal:** correct the quantile (`noise_floor_db`). This needs the number of averaged periodograms in the spectrum record. The package `apps/rf` already corrects it.
- *Tests:* two marked `xfail`.

## S15-D-07: desktop peak offset

- **Where:** the same function, `peak / (n - 1) - 0.5`.
- **Observed:** a centred FFT of n bins has bin k at (k − n/2)/n of the span. The formula is right at the lower edge, half a bin high in the centre and one bin high at the upper edge. A tone exactly at the centre frequency is reported beside it.
- **Proposal:** `bin_offset_hz`. *Test:* marked `xfail`.

## S15-D-08: equaliser designed for twice the noise

- **Where:** experiment e08 passes N₀ to `linear_equalizer`, and BPSK decides on the real part, which holds N₀/2.
- **Observed:** exact error rate at 12 dB: 0.05293 as built, 0.04709 if designed for N₀/2.
- **Position:** the function does what its documentation says, for complex signals. The figure therefore shows a valid equaliser, not the best linear one for BPSK. The comparison with the sequence detector is slightly unfair to it.
- **Proposal:** say so below the figure, or pass N₀/2 when the results are regenerated.

## S15-D-09: "no closed form" for equalisers

- **Where:** `docs/rf-dsp/08-laboratory-and-validation.md`, table of the error-rate points.
- **Position:** the linear and the unequalised curve have an exact one-dimensional integral. The sequence detector has bounds. All 24 saved points agree with them.
- **Proposal:** add the theory column from `equalised_error_rate`.

## S15-D-10: factor 2 in tunnel roughness loss (open)

- **Statement A:** the laboratory, quoting P.2040-4: Kπ²λh²(1/a⁴ + 1/b⁴).
- **Statement B:** a ray argument gives twice that ([derivation](derivations.md#2-path-loss)).
- **Position:** none. S15 did not open the Recommendation or the original paper; an attempt to download the paper failed. The ray argument assumes that all scattered power is lost. **The published term stays in use.**
- **To close it:** read the definition of h and the treatment of scattered power in the source.

## S15-D-11: two definitions of EVM

- **Where:** `evm_from_phase_noise` measures against the fixed reference, `evm` after the best scaling.
- **Observed:** the results differ by the factor 1 + 3s²/8: 3 % at 0.3 rad, 0.04 % at 0.03 rad.
- **Proposal:** name the definition in both functions.

## S15-D-12: finite number of waves in the foundation

- **Where:** `rayleigh` in `simulations/gsmr_lab/channel.py`; the burst-loss study uses 128 waves.
- **Observed:** deep fades are rarer than in the Rayleigh limit by about 1/2N. For the burst loss this is 0.0947 instead of 0.0950.
- **Effect:** below the spread of the saved runs. *Test:* eight waves, where the effect is large.
- **Proposal:** mention it where the model is described.

## S15-D-13: desktop calculator display

- **Position:** the formula is correct.
- **Observed:** the wavelength is shown with four decimals, which leaves three significant digits at 6 GHz (0.0500 m). The label does not say that the maximum applies to motion straight towards or away from the source, and no angle can be entered.
- **Proposal:** four significant digits, plus an optional angle through `mobility_estimate`.

## S15-D-14: GMSK union bound sampled coarsely

- **Where:** experiment e03 with four samples per symbol.
- **Observed:** the saved bound is up to 2.4 % below the converged value (BT 0.2, 9 dB). At 9 dB, calls of the laboratory's function with 8, 16 and 32 samples and longer pulses approach the S15 value: 2.466e-4, 2.475e-4, 2.478e-4 against 2.478e-4.
- **Effect:** less than 0.02 dB; invisible in the figure.
- **Proposal:** none needed.
