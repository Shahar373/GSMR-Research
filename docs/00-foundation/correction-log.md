# Correction log

Every substantive error found in published text of this repository, with the wrong statement kept visible. IDs are permanent. Spelling and layout are not listed.

A correct citation is not a correct statement. In most rows below the citation pointed to a real clause; the sentence built on it was wrong.

## First review (Phases 0 to 2)

Found by a separate AI reviewer in the first draft and corrected in commit `a29468d`.

| ID | Original statement | Corrected statement | Reason | Primary source and clause | Effect downstream |
|---|---|---|---|---|---|
| COR-01 | Shadowing in cuttings has a deviation of 4.67 dB | 4.67 dB is the spread of the Ricean K-factor | Two quantities of one paper were mixed up | [HE-2013-TAP], results for cuttings | The link budget no longer uses this value for shadowing |
| COR-02 | Propagation models err by 15 to 20 dB in cuttings | The remark concerns viaducts and is reported at second hand | Context lost | [HE-2013-TAP, I] | Fictional example relabelled |
| COR-03 | The anchor MSC holds the only conference bridge | A relay MSC needs a secondary bridge in a defined case | Exception overlooked | [TS-100933, 5.2, 7.1] | REQ-ARC-004 |
| COR-04 | The bearer is transparent because a late message is worthless | EuroRadio retransmits end to end; the transparent bearer gives constant delay | Plausible explanation without a source | [SUBSET-037-1, 6.3.2] | Data chapter. Session S3 has a similar sentence, CONF-04 |
| COR-05 | DISC-01 and DISC-11 are disagreements with Welte | They are not | The slides were read too strictly | [TR-145050, 10], [EIRENE-SRS, 2.9] | Both withdrawn |
| COR-06 | Welte's statement about the cells of a group call is right | Normally every cell of the area transmits | Checked against the wrong clause | [TS-100933, 4.2.1.1], [EIRENE-SRS, 2.7.3] | DISC-19 added |
| COR-07 | Doppler offset seen by the base station: 857 Hz | 815 Hz | Downlink frequency used for the uplink | [TS-100910, 2], band edges; derived | Synchronisation chapter |
| COR-08 | A data block spans 97 ms on air | 102 to 106 ms | SACCH and idle frames were ignored | [TS-100908, 7], [TS-100909, 3.3] | Yard argument unchanged in direction |
| COR-09 | At 500 km/h the coherence time proves an error floor | The error of an estimate held for one burst shows it, without a definition of coherence time | The conclusion hung on a convention | Derived, `held_estimate_error_db` | HYP-01 |
| COR-10 | Four requirements with an imprecise clause or class | Corrected or split | Clause next to the right one; two statements in one record | See REQ-SRV-001 and REQ-SRV-015 | Traceability |

## Second edition: SUBSET-093

| ID | Original statement | Corrected statement | Reason | Primary source and clause | Effect downstream |
|---|---|---|---|---|---|
| COR-11 | No working download of SUBSET-093 v4.0.0 was found | ERA publishes it | Insufficient search. Session S3 had found it | [SUBSET-093-V4], cover | COR-12 to COR-16 |
| COR-12 | Which circuit data rates are mandatory is unresolved | Only transparent 4.8 kbit/s (BS25) | Superseded edition | [SUBSET-093-V4, 6.2.1.1] | DISC-07 resolved, REQ-DAT-001, RQ-7-01, finding 5 |
| COR-13 | ETCS limits: transmission interference below 0.8 s (95 %), error-free period above 20 s (95 %) | Both parameters were removed. Late movement authorities at most 0.01 per hour | Superseded edition | [SUBSET-093-V4, 6.6.5.4] | REQ-DAT-003 and -004 marked superseded; REQ-DAT-016 added |
| COR-14 | Establishment below 8.5 s (95 %), and a separate limit for failed attempts | At most 10 s (99 %); late attempts count as failures and the separate limit was deleted | Superseded edition | [SUBSET-093-V4, 6.6.1.3, 6.6.2] | REQ-DAT-005 superseded; REQ-DAT-013 |
| COR-15 | 2 km cells at 350 km/h reach the ETCS limit through handover alone | They do not. The arithmetic reaches a limit only for cells shorter than about 830 m | The conclusion rested on COR-13 | [SUBSET-093-V4, 10.6.1.3 to 10.6.1.6]; derived, `shortest_cell_m` | Radio chapter 8, technical report, HYP-02 weakened, RQ-2-03 reworded |
| COR-16 | Service is required in tunnels, cuttings and on viaducts | True for v2.3.0 only. v4.0.0 speaks of operational conditions | Superseded edition | [SUBSET-093-V4, 6.5.1.7] | Radio chapter 6 |
| COR-17 | Shunting mode is MI | MI in the SRS, O in the FRS | Only one of two EIRENE documents was checked | [EIRENE-SRS, Table 2-4], [EIRENE-FRS, 2.5.2] | DISC-22, voice chapter |
