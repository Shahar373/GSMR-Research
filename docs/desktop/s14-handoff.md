# Independent Claude sessions for the 0.5 preview

Copy the common instructions and one assignment per session.

## Common instructions

Work in Shahar373/GSMR-Research. Start a new branch from feature/desktop-analyzer-s14-v0.5. Record the resolved base SHA. Keep work in the listed paths. Open a draft PR targeting that base. Do not merge or force push. Use local, synthetic or packaged test data only. No live traffic, network input, secrets, hardware access or changes to production code. Report commands, results, failures, assumptions and residual risks. Distinguish test evidence from estimates. Provide a short Hebrew handoff.

## S15 — RF model validation

Branch research/s15-model-validation. Own research/s15/ only. Review the S2 saved experiments and the desktop wavelength and maximum Doppler calculation. Independently derive expected values in SI units for stationary, low and high speed cases. Implement a deterministic offline reference calculator with angle and unit tests. Compare against saved data only where assumptions coincide. Report discrepancies with reproductions, tolerances and a proposed pure-function interface for S14. No Qt imports.

## S16 — ETCS conformance

Branch research/s16-conformance. Own research/s16/ only. Using packaged S7 fixtures, build an independent offline audit of fixture identity, duplicate names, container, version, expected verdict and bit offsets. Separate official cases from lab examples. Use published expectations where available and mark unknowns. Do not use decoder output to invent expected values. Deliver regression cases including same verdict with different fields, plus a versioned comparison report and stable fixture identity proposal. No radio transport.

## S17 — independent QA

Branch research/s17-replay-qa. Own research/s17/ only. Test the 0.5 schedule reader and GUI with temporary local CSV files. Cover delayed appends, malformed lines, EOF, truncation, restart, repeated fixture names, pause and reset, verdict changes, stale RF metadata and Hebrew layout. Measure 10000-row reader cost separately from actual GUI cadence. Report event counts, memory and p95 latency with units, environment and reproduction steps. Prioritize defects by user impact. Include failing regression tests separately from passing tests. Do not change S14.
