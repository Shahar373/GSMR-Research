# Integration proposal: pure functions for the desktop laboratory

**Status:** proposal with a working prototype, [`s15ref/interface.py`](s15ref/interface.py). Nothing uses it yet. S14 and the laboratory's owner decide.

## 1. Rules

1. Pure functions: same input, same output. No Qt, files, clock, network, random numbers or global state.
2. The name of an argument or field carries its unit: `speed_kmh`, `freq_hz`, `angle_deg`, `wavelength_m`.
3. Results are frozen dataclasses. They carry the model version and codes for the assumptions, so that a result can be shown, stored or compared without its context.
4. A wrong argument raises `InputError` with a code and a field name. The interface translates the code; the model holds no text for users.
5. Standard library only. The desktop package needs neither SciPy nor the laboratory, which [ADR-0005](../../docs/decisions/ADR-0005-optional-scientific-dependencies.md) requires.

## 2. Functions

| Function | Returns | Replaces |
|---|---|---|
| `mobility_estimate(speed_kmh, freq_hz, angle_deg=0)` | `Mobility`: wavelength, speed, maximum and actual shift, coherence time | The two lines in `ResultsLab.recalculate` |
| `bin_offset_hz(index, bins, span_hz)` | Hz from the centre | The offset in `quality` (S15-D-07) |
| `noise_floor_db(quantile_db, looks, probability=0.25)` | dB | The uncorrected percentile in `quality` (S15-D-06) |
| `choose_max(values, rel_tol=1e-12)` | Index | `np.argmax` in `linear_equalizer` (S15-D-01) |
| `counts_agree(errors_a, trials_a, errors_b, trials_b, limit=5, burst=1)` | True or false | The exact comparison of counted errors (S15-D-02) |

`noise_floor_db` needs the number of averaged periodograms, which the desktop's spectrum record does not hold. It would need a new field.

`choose_max` and `counts_agree` belong in the laboratory, not in the desktop. They are in one file only for the prototype.

## 3. Use in the desktop

```python
def recalculate(self):
    m = mobility_estimate(self.speed.value(), self.freq.value() * 1e6)
    self.estimate.setText(f"λ = {m.wavelength_m:.4g} m     |     max |Doppler| = {m.doppler_max_hz:.2f} Hz")
```

At standstill `coherence_time_s` is `None`: the channel does not change. Show a dash, not a number.

**Limits accepted:** 0 to 1000 km/h, above 0 to 300 GHz, −360 to 360°. The calculator's present ranges lie inside.

## 4. Reference vectors

[`reference/grid.json`](reference/grid.json) lists 294 calls with their expected values and tolerances: 8 speeds from 0 to 500 km/h, 5 carriers, 6 angles, path loss, error rates, fading, noise and coverage. The laboratory's owner can turn them into a test with this loop. It is shown here and not committed as code, because ADR-0005 forbids imports of the laboratory outside its own folders.

```python
import json, math
from importlib import import_module

for row in json.load(open("research/s15/reference/grid.json")):
    module, name = row["function"].split(".")
    got = float(getattr(import_module("rfdsplab." + module), name)(*row["args"], **row["named"]))
    assert math.isclose(got, float(row["expected"]), rel_tol=row["rel_tol"], abs_tol=1e-12), row
```

Run with `simulations/rf-dsp` on the path. On 26 December 2026 all 294 passed with NumPy 2.5.5 and with 2.3.5.

## 5. Order of work

| Step | Owner | Change | Acceptance |
|---|---|---|---|
| 1 | Laboratory | Tie rule in `linear_equalizer`; regenerate e08 | Counts 12907 and 9158 at 10 and 12 dB; test passes with NumPy 2.3.5 and with `OPENBLAS_CORETYPE=Sandybridge` |
| 2 | Laboratory | Statistical comparison for counts; scaled absolute tolerance | A 1 % change of any delay fails; six errors more do not |
| 3 | Desktop | Move `mobility_estimate` into the desktop's `core` package and use it | `test_s15_interface.py` passes against the moved module; display unchanged at 925 MHz |
| 4 | Desktop | Peak offset and noise floor in `quality`; number of averages in the record | The seven `xfail` tests pass; remove the marks |
| 5 | Laboratory | Theory columns for equalisers and sampled crossings; notes for S15-D-08, 11, 12 | Documentation test passes |

Step 4 should be finished before any device driver is considered. It does not itself open a hardware path, and [ADR-0002](../../docs/decisions/ADR-0002-synthetic-only.md) still applies.

## 6. Not proposed

- No replacement of the laboratory by `s15ref`. An independent reference is useful only while it stays independent.
- No change of `rng_for` (S15-D-05) before the results are regenerated for another reason.
- No change of the tunnel formula (S15-D-10) before the source has been read.
