# S2 research status

As of 2026-12-25. Original branch `research/rf-dsp-laboratory` (`20ba19e`, unchanged); integration branch `integration/s2-rf-dsp-laboratory`.

| Deliverable | State | Where |
|---|---|---|
| Research documents | Done | [docs/rf-dsp](../../docs/rf-dsp/README.md) 01–05 |
| Derivations | Done | [06](../../docs/rf-dsp/06-derivations.md) |
| Propagation comparison matrix | Done | [03](../../docs/rf-dsp/03-propagation-comparison.md) |
| High-mobility analysis | Done | [04](../../docs/rf-dsp/04-high-speed-mobility.md) |
| Simulation laboratory | Done, 10 experiments | [simulations/rf-dsp](../../simulations/rf-dsp/README.md) |
| Automated tests | 320 pass | [tests/rf-dsp](../../tests/rf-dsp/README.md) |
| Experiment configurations | Done | `simulations/rf-dsp/configs/` |
| Figures | 40, PNG and SVG | [07](../../docs/rf-dsp/07-visual-catalog.md) |
| Source catalog | Done; some sources not opened | [source-catalog.md](source-catalog.md) |
| Hebrew executive summary | Done | [executive-summary-he.md](../../docs/rf-dsp/executive-summary-he.md) |
| Limitations, future experiments | Done | [10](../../docs/rf-dsp/10-limitations-and-future-work.md) |
| Scientific quality review | Done | [11](../../docs/rf-dsp/11-scientific-quality-review.md) |
| Handoff | Done | [09](../../docs/rf-dsp/09-handoff.md) |

## Open questions

| ID | Question | Why it is open |
|---|---|---|
| S2-Q-01 | What frequency range did Hata state? | Coefficients are settled through TR 43.030 and P.1546-6. The upper limit is 1000, 1500 or 2000 MHz depending on the document |
| S2-Q-02 | Which break distance suits railway tunnels at 900 MHz? | Published formulas differ; no measurement opened |
| S2-Q-03 | How much loss does a train in the bore add at 900 MHz? | Only abstracts seen |
| S2-Q-04 | What is the noise at a roof antenna under electric traction at 900 MHz? | P.372 stops at 250 MHz |
| S2-Q-05 | Does the MSK row in SM.328-12, Table 10 come from undersampling? | Reproduced here with 4 samples per symbol; only ITU-R could confirm |
| S2-Q-06 | What angular spread does a train roof antenna see? | Needed to replace the Clarke assumption |
| S2-Q-07 | What are the ranges and reference distances of the published 930 MHz railway fits? | Known only through a survey table; 100 m is inferred for two rows |
| S2-Q-08 | Does the P.2040-4 waveguide formula hold in a real railway tunnel, empty and occupied? | Its only published check is a pedestrian corridor |
