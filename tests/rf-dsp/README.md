# Tests

```bash
python -m pytest tests/rf-dsp
```

| File | Covers |
|---|---|
| `test_rfdsp_units_montecarlo.py` | Conversions, input checks, seeding, confidence intervals |
| `test_rfdsp_pathloss.py` | Propagation, dimensional consistency |
| `test_rfdsp_fading.py` | Distributions, Doppler processes, diversity |
| `test_rfdsp_modulation.py` | Constellations, CPM, spectra, distance |
| `test_rfdsp_error_rates.py` | Closed forms and Monte Carlo |
| `test_rfdsp_channel_receiver.py` | Impairments, noise, estimation, equalisation |
| `test_rfdsp_mobility_budget.py` | Doppler, cell change, link budget, coverage |
| `test_rfdsp_worked_examples.py` | Numbers printed in the documents |
| `test_rfdsp_dependencies.py` | Isolation of the optional packages (ADR-0005); also runs without them |
| `test_rfdsp_laboratory.py` | Reproducibility, regression, figures, isolation, documentation links |

The last file reruns all experiments (about 45 s); the others need about 6 s. Without SciPy or Matplotlib all files except the dependency test are reported as skipped; see the [environments](../../requirements/README.md). Statistical tests use fixed seeds, so they pass or fail deterministically.
