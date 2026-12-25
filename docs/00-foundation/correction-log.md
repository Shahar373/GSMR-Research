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

## Second review (Phases 0 to 3)

Found by three separate AI reviewers in text that had not been sampled before, checked against the sources and corrected on 2026-12-25. See the [report](independent-review-2.md).

| ID | Original statement | Corrected statement | Reason | Primary source and clause | Effect downstream |
|---|---|---|---|---|---|
| COR-18 | The EuroRadio safety layer detects lost, late or corrupted data | It detects corruption and forgery. Delay, wrong order, deletion and replay are a duty of the ETCS application | A layer was credited with the work of its neighbour | [SUBSET-037-2, 6.2.3.2.1.1, Annex A] | **Safety-relevant.** Data chapter, REQ-DAT-012, finding 4, README_HE, summaries; input for Phase 8 |
| COR-19 | Quality of GSM-R is a matter of punctuality and capacity rather than safety | Holds mainly for the ETCS bearer. The emergency call has no protecting layer above it | Statement about one service applied to all | [TS-103147, 4.1] | **Safety-relevant.** Technical report |
| COR-20 | The shadow margin of 9.9 dB gives the 95 % that EIRENE requires | It gives 95 % on average. In our model 16 to 28 % of the 100 m intervals then miss 95 % | Requirement and formula use different meanings of 95 % | [EIRENE-SRS, 3.2.5]; derived, `interval_shortfall` | **Availability.** Link budget: ranges are upper limits; RQ-2-09 |
| COR-21 | DTMF control of a group call was added after Release 1999 | It is in the Release 1999 text; later changes only refine it | Later corrections were taken for the origin | [TS-100933, 4.2.2.1, 4.2.4] | Standards landscape |
| COR-22 | SUBSET-093 is reached from the mandatory ERA list (diagram) | Only 037 and 146 are; 093 is in the Application Guide | Diagram not updated with the text below it | [ERA-CCS-APPENDIX-A] | Diagram |
| COR-23 | All Release 1999 documents have version 8.x.y; the series are 02 to 12 | The 22 to 29 series have version 3.x.y | Rule of the GSM series generalised | [EN-301515, Tables 1, 2] | Anyone searching for the baseline edition of 24.008 or 23.067 |
| COR-24 | The FRMCS v1 set is not complete for tendering | Said of FRS, SRS and on-board FRS, for on-board equipment. FFFIS and FIS must be implemented in full by ETCS and ATO on-board units | Two notes merged into one | [ERA-CCS-APPENDIX-A, notes 8 and 9] | FRMCS chapter, Phase 7 |
| COR-25 | `###` and `#**` mute the dispatcher; a call is ended by `***` | They switch the downlink of the talking mobile. Ending is also possible by SIP message, except with any Release 99 core | Direction of the mute misread; alternative omitted | [EIRENE-SRS, 3.7, 3.8] | Network chapter |
| COR-26 | The HLR stores Follow Me data | The standard allows several nodes | Common implementation taken for a rule | [TS-123094, 3] | Network chapter; V19 text read |
| COR-27 | The radio part is Release 99, without exception | GPRS for ETCS needs at least Release 4 GERAN | Exception overlooked | [TS-103328, 4.3], [EIRENE-SRS, 2.11.3] | REQ-ARC-003; baseline of Phase 7 |
| COR-28 | EDGE coding schemes are optional for the network | The document also requires EGPRS from the network | Contradiction inside the source not recorded | [TS-103328, 5.1.1, 5.1.10] | DISC-31 |
| COR-29 | A constant-rate data channel and network-controlled handover distinguish GSM-R from TETRA | TETRA has constant-rate channels and announced cell changes | Comparison made from general knowledge | [EN-30039202, 8.3.1.3] | Matrix, two summaries |
| COR-30 | In DMR Tier III the controller grants every press of the button | Only in transmission trunking | One of three methods described | [TS-10236104, 4.11] | Matrix |
| COR-31 | The improved receiver is mandatory (README_HE) | For cab radio and EDOR only | Condition lost in translation | [EIRENE-SRS, 4.2.2.ii to iv] | README_HE |
| COR-32 | An older document also demands 9.6 kbit/s (README_HE) | Both current documents require 4.8 kbit/s only | Hebrew text not updated after COR-12 | [SUBSET-093-V4, 6.2.1.1] | README_HE |
| COR-33 | The interworking function connects GSM-R and FRMCS | GSM-R with a Release 4 core | Scope not read | [TS-103792, 1] | REQ-FRM-004; migration of networks with a Release 99 core is open |
| COR-34 | Four ETCS limits without their conditions | 560 octets only if needed; 99.9 % is a *recommended* value; conditions for late authorities and for registration added; 40 s (100 %) added to the old edition | Table notes and assumptions omitted | [SUBSET-093-V4, 6.6.5.4, 6.6.6.2, Table 2], [UIC-O-2475-V4, 4.3] | REQ-DAT-016, -017, -019, -020 |
| COR-35 | Border crossing: continuity while moving, MI | Networks must be *configurable* to support it, MI; the functions are M | Requirement strengthened | [EIRENE-SRS, 17.3.1, 17.3.2] | REQ-INT-001 |
| COR-36 | Priority 2: high-priority group calls | Only group calls between drivers that a driver started; from a controller: level 3 | Condition omitted | [EIRENE-SRS, Table 10-1] | Voice chapter, README_HE |
| COR-37 | TETRA uses π/4-DQPSK; GSM spends 25 kHz per call | TETRA has further modulations; GSM half rate needs 12.5 kHz | Common case taken for the only one | [EN-30039202, 4.5.1, 5.3], [TS-100933, 7.2] | Matrix |
| COR-38 | Trial countries of MORANE; diagnostics over the data bearer; FRMCS roaming "by design"; national fallback as an option | Reworded, marked or removed | No source supports them as written | [EIRENE-SRS, 16.3.3] | Four chapters |
| COR-39 | Mexico uses GSM-R at 876-880/921-925 MHz | The listed system is a locomotive data system; GSM-R was only proposed there | Column read without its name row | [ITU-R-M2442, Table 6.1.4, Annex 7] | Spectrum chapter |
| COR-40 | Range of 23.8 km from the Hata model; 8 W is much less than a base station | The model is stated up to 20 km; GSM 03.30 balances 8 W with 16 W | Validity range not checked; assertion without source | [TR-101362, Annex B.1, A.2] | Link budget |
| COR-41 | A speech block spans 32 ms on air | 32 or 37 ms | SACCH and idle frames ignored, as in COR-08 | [TS-100908, 7]; derived | Coding chapter, results.json, test |
| COR-42 | At walking pace the fade outlasts the block; data channel modelled with 19 bursts | A mean fade is 52 ms: longer than speech and control blocks, half a data block. The data channel has 22 bursts. The standard itself allows far more errors at 3 km/h | Reason not calculated; strongest evidence missed | [TS-100910, Table 2], [TS-100909, 3.3.4] | Coding chapter, HYP-04 |
| COR-43 | A dominant direct ray is the normal railway case; values for viaducts | Not established. The measurements were made in suburban surroundings and in a cutting | Engineering belief presented as fact | [HE-2013-TAP], [HE-2013-WCNC, II] | Mobility chapter; weakens the reassurance about 500 km/h |
| COR-44 | GSM has no limits for the handover gap | It limits the mobile's part to 20 or 120 ms | Baseline clause overlooked | [TS-100912, 6.8] | Handover chapter |
| COR-45 | A listener loses at most 8 s (95 %) at a cell change | Only in call areas of adjacent cells | Condition omitted | [EIRENE-SRS, 3.3.7] | REQ-MOB-003, Phase 3 |
| COR-46 | Clause for the band class; alternative bands; dummy burst; T3 on the SCH; −49 dB as a tested limit | Table 3-A and 4-1; 1.4.3.2i and 3.5.4; 142 mixed bits; T3'; informative | Neighbouring clause cited or detail simplified | [EIRENE-SRS, 3.5.1], [TS-100908, 5.2.6], [TS-100912, 4], [TS-100910, 6.3] | REQ-SPE-001, REQ-RFP-002 |
| COR-47 | Encoders and the Rice channel are checked by tests | The tests checked lengths only; wrong polynomials passed. The code was right | Test evidence overstated | Deliberate errors in a copy | New tests; eight deliberate errors are now all detected |
| COR-48 | Combination xxi has no uplink use | It includes E-IACCH/F, which is mapped in both directions | Channel missing in model and test alike | [TS-100908, 6.4.1, Table 1] | Phase 3 model; not a railway channel |
| COR-49 | No unlisted change stands behind the listed changes to 04.18; five in all for 03.68 | Five listed changes to 04.18 edit clauses that the baseline lacks; later releases of 43.068 have more cases | The page contradicted itself | [TS-143068], change history; cover sheets | RQ-3-07 |
| COR-50 | An NCH costs one paging block in nine | Only in a cell that reserved no block before; NCH and access grants can share blocks | Unstated assumption | [TS-100908, 6.5.1 v, vii, Table 5] | REQ-LCH-005, Phase 3 summaries |
| COR-51 | Listeners lose seconds because they must read SYSTEM INFORMATION 1 in the new cell | They must have read it *before* the change | Obligation of the baseline overlooked | [TS-100930, 5.2.2] | Phase 3, chapter 5 |
| COR-52 | 44.018-0409 makes notification on the paging channel possible; 44.018-0032 is a rule for mobiles; 43.022-0024 introduces SYSTEM INFORMATION 10bis | Possible before; makes support mandatory for the network; assumes messages that an unlisted change created | Titles read without the cover sheets | [TS-101503, 3.3.3.1]; cover sheets | Phase 3; DISC-21 has a new open point |
| COR-53 | Counts of unchecked statements; the class of STD-E008 | 184 statements of S3; one of its two functions is MI | Counting error; partial check | Evidence register of S3; [EIRENE-FRS, 5.2.2.26] | Reconciliation report |
| COR-54 | UIC O-2875 is not available to the public | It is, on the ERA site. Found by S3, downloaded again and compared by hash | Second insufficient search of this kind (see the entry on SUBSET-093) | [UIC-O-2875, cover, 3.1] | RQ-1-05 answered; notification chapter |
