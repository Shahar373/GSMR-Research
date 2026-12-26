# Critical review

This page keeps the first review and the current list of weak points. The later review of 2026-12-25 has [its own report](independent-review-2.md); every correction is in the [correction log](correction-log.md).

## How the first review was done

A separate reviewer, an AI agent that had not written the documents, received them together with the source texts and the task of finding errors. It compared about 80 cited clauses with the originals and recalculated the derived values. Its findings were then checked against the sources before anything was changed. No human expert has reviewed this work yet.

## What was wrong and has been corrected

| Finding | Correction |
|---|---|
| A paper's *spread of the K-factor* had been reported as shadowing in cuttings | Value relabelled; shadowing claim removed |
| "15 to 20 dB model error in cuttings" | It was a remark about viaducts, about two models, at second hand |
| The anchor MSC was said to hold the *only* bridge | A relay MSC needs a secondary one in a defined case |
| The transparent bearer was explained by "a late message is worthless" | EuroRadio does retransmit, end to end |
| Two disagreements with Welte were not disagreements | Withdrawn: DISC-01, DISC-11 |
| One disagreement with Welte had been missed and listed as confirmed | Added: DISC-19 |
| Uplink Doppler offset calculated with the downlink frequency | 815 Hz instead of 857 Hz |
| Interleaving span ignored SACCH and idle frames | 102 to 106 ms instead of 97 ms |
| The 500 km/h conclusion rested on one definition of coherence time | It now rests on the estimation error, which needs no such definition |
| Four requirements had an imprecise clause or class | Corrected or split |

That ten substantive errors were found in a first draft with clause citations is itself a result: **a citation shows where to look, not that the statement is right.** More errors must be expected in parts that were not sampled.

## Conclusions most likely to be wrong or incomplete

| # | Conclusion | Why it may fail | What would settle it |
|---|---|---|---|
| 1 | Acceptance tests for ETCS are 20 times less strict than the requirement | Rests on our conversion between two documents that count differently | UIC or ERA; RQ-7-07 |
| 2 | A network fault costs ETCS availability and not safety | Rests on duties that EuroRadio passes to the ETCS application. SUBSET-026 was not available | SUBSET-026, Phase 8 |
| 3 | No document closes the gap between 250 and 500 km/h | Absence of evidence in the clauses that were read | Mobile test specifications, TR 45.050 annexes |
| 4 | An error floor at 500 km/h without line of sight | Assumes a receiver that holds one estimate per burst. Real receivers may track | Receiver measurements, SIM-03 |
| 5 | Handover alone does not reach the ETCS limit | Assumes the time budget of SUBSET-093, chapter 10, and one disturbance per handover | Published QoS campaigns |
| 6 | 16 to 28 % of the 100 m intervals miss the coverage target with the usual margin | One value for the deviation, an exponential correlation, median level at the edge of the cell | Coverage measurements |
| 7 | Yards are a hard case for interleaving | Supported by 05.05, Table 2, for interference; the railway channel may differ | A link simulation, measurements |
| 8 | Which change requests apply to group calls | Complete for listed changes; the status of unlisted ones is unknown | ETSI TC RT; RQ-3-07 |
| 9 | A wrong NCH is not noticed | True for the procedures read. Operators may have other checks | RQ-3-10 |
| 10 | Statements about national practice, and those marked † in the comparison | General knowledge | Operator and supplier documents |
| 11 | FRMCS chapter | The specifications are changing | Re-check against the first edition |

## Areas without independent checking

- Requirements and catalogue entries that neither review sampled. Titles and versions in the catalogue were extracted from cover pages by a script and spot-checked.
- Entries marked † in the comparison matrix.
- Deployment figures of UIC: taken from its page, read twice on 2026-12-25, without a second source.
- The text written while correcting the second review's findings. It was checked by the author only.

## Terminology check

"UIC band" is used for 876-880/921-925 MHz and "R-GSM" only in the 3GPP sense. Bearer service and teleservice are kept apart. "Controller" is a person and RBC a computer.

## Safety limits

The reviewer found nothing in conflict with [CLAUDE.md](../../CLAUDE.md): no interception, attack or receiver content.
