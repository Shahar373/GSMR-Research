# 9. Simulation proposals

All simulations use generated waveforms and fictional parameters. None accepts recorded or live input ([ADR-0002](../decisions/ADR-0002-synthetic-only.md)).

## Already implemented

`python3 simulations/run_all.py` recreates [results.json](../../simulations/results/results.json) in about 15 seconds; `--check` compares instead of writing.

| Model | Question | Checked against |
|---|---|---|
| Timing and numbering | Are the durations and channel numbers consistent? | Exact fractions, SRS formula |
| GMSK modulator | How wide is the signal? What does BT = 0.3 cost? | Transmit mask, MSK limit |
| Encoders and interleavers | Block sizes, burst distribution, free distance | A second implementation typed from the equations of 05.03 |
| Rayleigh and Rice channel | Fade rate and duration against speed; share and shift of a direct ray | Closed-form theory |
| Interleaver toy model | When does interleaving help? | Trend only; agrees in direction with 05.05, Table 2 |
| Coverage by 100 m interval | Does the usual shadow margin meet the EIRENE rule? | Limits of full and no correlation |
| Fictional link budget | Sensitivity of range to assumptions | Worked example in GSM 03.30 |

## Proposed for a later, separately approved step

| ID | Proposal | Expected insight | Acceptance check |
|---|---|---|---|
| SIM-01 | Doppler flip while passing a mast: frequency offset against time for different mast distances | Rate of change a tracker must follow | Analytic derivative |
| SIM-02 | Generic MLSE on random symbols over RA, TU and HT taps | How equaliser memory relates to delay spread | Matches the MSK bound in white noise |
| SIM-03 | Error floor when a channel estimate is held over a burst, 0 to 500 km/h | Tests HYP-01 | Agrees with the closed form in chapter 6 |
| SIM-04 | Cell chain along a fictional line: levels, overlap, handover timing with hysteresis | Trade-off between overlap, ping-pong and speed | Analytic crossing point without fading |
| SIM-05 | Linear reuse with shadowing: distribution of C/I | Reuse factor against outage | Closed form without shadowing |
| SIM-06 | Third-order intermodulation of two artificial wideband signals | Why an ideal transmitter can still disturb a receiver | Two-tone formula |
| SIM-07 | Statistical model of ETCS message delay with fictional interference periods | Which QoS parameter dominates | Exact result for simple distributions |
| SIM-08 | Waveguide attenuation in an idealised rectangular tunnel | Effect of frequency and cross-section | Published closed form |

SIM-02 and SIM-03 work on random symbols and never on GSM channel formats, so they do not amount to a GSM receiver.
