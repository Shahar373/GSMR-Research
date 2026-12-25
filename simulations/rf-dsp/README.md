# Synthetic RF and DSP laboratory

Offline models with random payloads and fictional parameters. No hardware, no network, no recorded signals, no standard synchronisation sequences.

```
rfdsplab/      models and closed forms
experiments/   ten experiments, e01 to e10
configs/       one JSON file per experiment, including the seed
results/       numbers written by each experiment
figures/       png/ and svg/, 40 figures
```

```bash
python tools/rf-dsp/run_experiments.py
```

```python
import sys; sys.path.insert(0, "simulations/rf-dsp")
from rfdsplab import mobility, pathloss
mobility.max_doppler_hz(300, 1e9)          # 277.97 Hz
pathloss.fspl_db(5000, 1e9)                # 106.43 dB
```

Units are SI unless the name says otherwise (`_db`, `_dbm`, `_kmh`, `_km`, `_mhz`). Invalid input raises `ValueError`. Models with a published range refuse extrapolation unless `enforce_range=False`.

To change an experiment, edit its configuration and run it; results, figures and the [catalog](../../docs/rf-dsp/07-visual-catalog.md) are rewritten. The regression test then fails until the new results are committed.

Validation and limits: [laboratory and validation](../../docs/rf-dsp/08-laboratory-and-validation.md).
