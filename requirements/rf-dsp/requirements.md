# S2 requirements and traceability

Requirements for the research and the laboratory, taken from the assignment. IDs are permanent. "Check" names a test in `tests/rf-dsp/` or, where a test cannot decide, a document to review.

## Scope and safety

| ID | Requirement | Check |
|---|---|---|
| S2-SAF-01 | The laboratory runs without SDR hardware, RF input, network or proprietary tools | `test_offline_and_hardware_free` |
| S2-SAF-02 | Payloads are random, parameters fictional | [03](../../docs/rf-dsp/03-propagation-comparison.md), `configs/` |
| S2-SAF-03 | No GSM-R synchronisation sequences, channel acquisition, railway message extraction or live processing | Review of `rfdsplab`; module docstrings |
| S2-SAF-04 | No real infrastructure, coverage or transmitter positions | Review of `configs/` |
| S2-SAF-05 | Only owned directories change | `git diff --stat` against the base |

## Laboratory functions

| ID | Requirement | Check |
|---|---|---|
| S2-LAB-01 | White noise | `test_awgn_variance_and_symmetry` |
| S2-LAB-02 | Free-space loss | `test_fspl_matches_p525_rounded_form` |
| S2-LAB-03 | Log-distance loss | `test_log_distance_reduces_to_free_space` |
| S2-LAB-04 | Rayleigh fading | `test_sampled_envelopes_follow_their_distributions` |
| S2-LAB-05 | Rician fading | `test_rician_process_specular_fraction` |
| S2-LAB-06 | Doppler shift | `test_max_doppler` |
| S2-LAB-07 | Frequency offset | `test_frequency_offset_is_exact_and_reversible` |
| S2-LAB-08 | Sample clock offset | `test_sample_clock_offset_shifts_a_tone` |
| S2-LAB-09 | Multipath delay | `test_tapped_delay_line` |
| S2-LAB-10 | Generic modulation comparison | `test_spectral_order_of_schemes` |
| S2-LAB-11 | Generic error-rate evaluation | `test_linear_modulation_in_awgn` |
| S2-LAB-12 | Link budget | `test_budget_hand_calculation_and_item_sum` |
| S2-LAB-13 | Monte Carlo with sample counts and intervals | `test_run_error_count_stops_on_errors_or_trials` |
| S2-LAB-14 | Deterministic seeds everywhere | `test_no_unseeded_randomness` |
| S2-LAB-15 | Speeds 0, 30, 80, 120, 160, 200, 250, 300, 350, 400 km/h | `test_speed_table_matches_results` |

## Dependencies

| ID | Requirement | Check |
|---|---|---|
| S2-DEP-01 | No code outside the laboratory imports it, SciPy or Matplotlib | `test_code_outside_the_laboratory_does_not_import_it_or_its_packages` |
| S2-DEP-02 | The foundation runtime needs NumPy only | `test_foundation_runtime_needs_numpy_only` |
| S2-DEP-03 | The laboratory needs only its pinned manifest | `test_laboratory_needs_only_its_manifest` |
| S2-DEP-04 | The three environments pin the same versions | `test_manifests_agree` |

## Validation

| ID | Requirement | Check |
|---|---|---|
| S2-VAL-01 | Dimensional consistency | `test_lossless_models_depend_only_on_lengths_in_wavelengths` |
| S2-VAL-02 | Deterministic regression | `test_results_reproduce_the_committed_values` |
| S2-VAL-03 | Statistical distribution checks | `test_ks_test_has_power_to_reject` |
| S2-VAL-04 | Analytical against simulated | `test_bpsk_in_flat_fading` |
| S2-VAL-05 | Edge cases and invalid input | `test_invalid_inputs` |
| S2-VAL-06 | Every figure in SVG and PNG with title, assumptions, caption and status | `test_every_figure_is_complete` |
| S2-VAL-07 | Printed numbers are reproducible | `test_number` |
| S2-VAL-08 | Correct interval coverage | `test_exact_coverage_of_intervals` |
| S2-VAL-09 | Hata formula agrees with values printed by 3GPP | `test_hata_matches_results_printed_by_3gpp` |
| S2-VAL-10 | Disputed MSK bandwidth is explained by a reproducible calculation | `test_sm328_msk_row_is_reproduced_by_undersampling` |

## Research content

| ID | Requirement | Check |
|---|---|---|
| S2-RES-01 | Modulation theory and comparison | [01](../../docs/rf-dsp/01-modulation-and-signal-theory.md) |
| S2-RES-02 | Each propagation model with formulation, variables, range, measurements, assumptions, limits, railway use | [02](../../docs/rf-dsp/02-propagation-models.md) |
| S2-RES-03 | Comparison matrix | [03](../../docs/rf-dsp/03-propagation-comparison.md) |
| S2-RES-04 | High-speed analysis | [04](../../docs/rf-dsp/04-high-speed-mobility.md) |
| S2-RES-05 | Receiver performance | [05](../../docs/rf-dsp/05-receiver-performance.md) |
| S2-RES-06 | Verified and derived statements are told apart | [Marks](../../docs/rf-dsp/README.md#how-statements-are-marked) |
| S2-RES-07 | Sources with access status | [Catalog](../../research/rf-dsp/source-catalog.md) |
