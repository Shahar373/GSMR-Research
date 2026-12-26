# 9. Handoff to the integration session

## 9.1 State

| Item | Value |
|---|---|
| Integration branch | `integration/s2-rf-dsp-laboratory`, based on `research/phase-0-2-foundation` (`a29468d`) |
| Original branch | `research/rf-dsp-laboratory` (`20ba19e`), unchanged |
| Owned directories | `docs/rf-dsp/`, `research/rf-dsp/`, `simulations/rf-dsp/`, `tests/rf-dsp/`, `tools/rf-dsp/`, `requirements/rf-dsp/` |
| Added outside them | `docs/decisions/ADR-0005-…md`, `requirements/README.md`, `requirements/foundation.txt`, `requirements/dev.txt`, `requirements/full.txt` |
| Existing foundation files changed | None |
| Tests | 341 passing, about 50 s |
| Experiments | 10, about 20 s, 40 figures |

## 9.2 Integration

The original branch began with its own root commit because the remote was empty, so GitHub could not open a pull request from it. Its seven commits were replayed onto the foundation with `git cherry-pick -x`. Authors, author dates, messages, order and patches are the same, and all 163 files were byte-identical after the replay. Each replayed commit names its original.

Later commits on the integration branch add ADR-0005 and the [scientific quality review](11-scientific-quality-review.md). They change documents and tests. Library, experiments, configurations, results and figures are still those of `20ba19e`.

**Combined validation, 2026-12-25, in a disposable clone that was not pushed.** Foundation `a29468d`, this branch, `integration/s3-protocol-data` (`1c3cf45`) and `integration/s4-israel-railways` (`ae72b6e`), Python 3.13, environment `requirements/full.txt`:

| Check | Result |
|---|---|
| Merge | No conflicts; no path belongs to two sessions; no foundation file changed |
| Tests | 500 pass, none skipped, none failed |
| `tools/validate_repo.py`, `tools/build_traceability.py --check` | No problems |
| S3 `pda_evidence.py validate`, `docs`, `render`; S4 `validate.py` | No problems; rendering changes nothing |
| `simulations/run_all.py --check` | Results match |
| S2 experiments run again | 10 result files, 40 PNG and 40 SVG byte-identical |
| Mermaid diagrams | 57 of 57 render |
| Source catalogues | 87 documents catalogued by both S1 and S3 with equal hashes; one version difference (9.5) |

`pda_evidence.py citations` was not run. It needs local copies of the standards, which are not in the repository.

## 9.3 Interfaces for other sessions

Import path: add `simulations/rf-dsp` to `sys.path`, then `import rfdsplab`. Functions take SI units; names carry `_db`, `_dbm`, `_kmh`, `_hz`. Bad input raises `ValueError`.

| Need | Call |
|---|---|
| Doppler, coherence time | `mobility.max_doppler_hz`, `mobility.coherence_time_s(…, rule=…)` |
| Fades per second and duration | `fading.level_crossing_rate`, `fading.average_fade_duration` |
| Error rate in noise or fading | `ber_theory.*` (linear Eb/N0) |
| Cell-change distance | `mobility.required_overlap_m` |
| Budget and coverage | `linkbudget.LinkBudget`, `linkbudget.track_coverage` |
| Repeatable randomness | `montecarlo.rng_for(seed, *labels)` |

For the protocol session: a block-error or outage process can be generated from `fading.rician_process` with a threshold. This is an abstract on/off channel; it carries no protocol content.

## 9.4 Cross-check with `research/phase-0-2-foundation`

The other session worked independently, so agreement is meaningful. Its documents were read at commit `a29468d`; nothing was changed.

| Quantity | There | Here | Verdict |
|---|---|---|---|
| GMSK BT 0.3, 99 % bandwidth | 245 kHz | 0.909 × 270.833 = 246 kHz | Agree |
| GMSK BT 0.3, 90 % bandwidth | 163 kHz | 0.600 × 270.833 = 163 kHz | Agree |
| Distance loss, BT 0.3 | 0.49 dB | 0.49 dB | Agree |
| 95 % margin, σ = 6 dB | 9.9 dB | 9.87 dB | Agree |
| Shadowing beside and beyond the mast, 930 MHz | 6.3 / 3.5 dB | 6.28 / 3.48 dB | Agree |
| Cutting, 930 MHz | K-factor mean 1.52 dB, standard deviation 4.67 dB | Same | Agree. An earlier commit there read 4.67 dB as shadowing; it has been corrected |
| Coherence time | 9/(16πf_d) | 50 % correlation, 0.242/f_d | Different definitions, ratio 1.35. State the definition or unify |
| Hata, Doppler, margin, fade statistics | `gsmr_lab` | `rfdsplab` | Equal to rounding when run side by side |
| Errors of common models on a high-speed line | 15 dB Hata, 20 dB Winner, second hand | Was given as a result for a cutting | S1 right, corrected here |
| Tunnel model at 900 MHz | Open question RQ-2-07 | P.2040-4 §2.2.3 gives a waveguide model, checked by its source only in an empty pedestrian corridor | Hint, not an answer |
| Speed-related proposals SIM-01, SIM-04, SIM-08 | Proposed | E06 (mast passage, two-cell change) and E07 (tunnel) cover SIM-01 and SIM-08 and part of SIM-04 | Avoid duplicating |

## 9.5 Decisions needed

1. **ADR-0005** takes effect when the pull request is merged. A pointer from ADR-0004 to it was left to the owner of the foundation, so that the older record stays untouched.
2. **3GPP release.** ADR-0003 makes Release 1999 the baseline. This work cites Release 17 for modulation constants (TS 45.004, TS 45.005) and channel models. It uses them for general radio facts and claims nothing about GSM-R requirements. The foundation has read the Release 1999 texts (`TS-100959`, `TS-100910`), so re-anchoring is possible.
3. **Source catalogues.** There are four formats: `standards/catalog.json` (S1), Markdown (S2), JSON (S3) and CSV (S4). Merging them is a task of its own. TS 129 002 appears as V19.1.0 in S1 and V4.18.0 in S3; which one a statement needs depends on its release.
4. **Coherence time** has two definitions, see 9.4. Choose one, or always name it.
5. **RQ-2-07** (tunnel) can cite the waveguide formula as a hint but should stay open.

## 9.6 Statements safe to reuse

- Anything marked **[source, clause]** or labelled `REFERENCE_VERIFIED`, with its citation.
- Derived formulas in [06](06-derivations.md).
- Laboratory numbers, if the words "synthetic" and "fictional parameters" travel with them.

## 9.7 Statements to avoid

- Any coverage distance, cell size or margin for a real line.
- "The GMSK error rate is Q(√(1.36 Eb/N0))" as a theoretical result.
- "Coherence time is x" without the definition.
- COST 231-Hata at 900 MHz.
- Railway path-loss exponents without their reference distance (see [3.2](03-propagation-comparison.md#railway-fits-at-930-mhz)).
- P.372 man-made noise at 900 MHz.
