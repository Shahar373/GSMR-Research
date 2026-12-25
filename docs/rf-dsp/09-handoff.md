# 9. Handoff to the integration session

## 9.1 State

| Item | Value |
|---|---|
| Branch | `research/rf-dsp-laboratory` |
| Owned directories | `docs/rf-dsp/`, `research/rf-dsp/`, `simulations/rf-dsp/`, `tests/rf-dsp/`, `tools/rf-dsp/`, `requirements/rf-dsp/` |
| Shared or foreign files changed | None |
| Tests | 320 passing, about 30 s |
| Experiments | 10, about 20 s, 40 figures |

## 9.2 Merging

**There is no common history.** The remote repository was empty when this session started, so `main` did not exist and the branch begins with its own root commit. The first branch pushed by another session (`research/phase-0-2-foundation`) became the default branch and has a separate root. GitHub does not open pull requests between unrelated histories.

The integration session can combine them once a base has been chosen:

```bash
git merge --allow-unrelated-histories origin/research/rf-dsp-laboratory
```

**Tried on 2026-12-25 in a disposable copy, not pushed.**

| Merged onto | Conflicts | Tests | `tools/validate_repo.py` |
|---|---|---|---|
| `research/phase-0-2-foundation` (`a29468d`) | None | 29 there and 320 here pass | No problems |
| `integration/s4-israel-railways` (`1b3e8de`) plus `research/protocol-data-architecture` (`8dd6a33`) | None | 439 pass, 1 skipped (not from this branch) | No problems |

The second row means that all four sessions can live in one tree. The merged environment needs SciPy and Matplotlib in addition to NumPy and Pytest.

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
| Tunnel model at 900 MHz | Open question RQ-2-07 | P.2040-4 §2.2.3 gives a waveguide model checked from 200 MHz to 12 GHz in an *empty* corridor | Partial answer |
| Speed-related proposals SIM-01, SIM-04, SIM-08 | Proposed | E06 (mast passage, two-cell change) and E07 (tunnel) cover SIM-01 and SIM-08 and part of SIM-04 | Avoid duplicating |

## 9.5 Decisions needed

1. **Dependencies.** ADR-0004 on the other branch allows NumPy only and says there are no plots. This laboratory was commissioned with SciPy and Matplotlib. Suggested: scope ADR-0004 to `simulations/gsmr_lab` and the root tools, and permit the pinned list in `requirements/rf-dsp/requirements.txt` for this laboratory.
2. **Source catalog.** That branch keeps `standards/catalog.json`. The entries in [source-catalog.md](../../research/rf-dsp/source-catalog.md) could be imported; ITU, 3GPP and academic items overlap only in part.
3. **Default branch.** The first branch pushed became the default. Someone has to create `main`.
4. **Requirement IDs** here use the prefix `S2-` and collide with nothing seen on the other branch.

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
