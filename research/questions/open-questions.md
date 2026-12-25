# Open questions, Phases 0 to 3

Priority: **H** blocks or could reverse a conclusion, **M** improves it, **L** background.

## Foundation

| ID | Question | Priority | How to answer |
|---|---|---|---|
| RQ-F-01 | What do the documents listed as [inaccessible](../../docs/00-foundation/inaccessible-specs.md) say? SUBSET-093 v4.0.0 and O-2475 v4.0.0 were obtained in the second edition | H | Obtain through ERA or UNISIG contacts |
| RQ-F-02 | Which clauses of the Release 1999 text change once every CR of TS 102 281 is applied? **Answered for 03.68, 04.18 and the group receive part of 03.22** in [change request applicability](../../docs/00-foundation/change-request-applicability.md); the rest is RQ-F-07 | H | Done for these documents |
| RQ-F-03 | Do national rules in the owner's country follow EIRENE, and in which version? | M | National regulator and railway publications |
| RQ-F-04 | Are UIC documents O-8350, O-8300 and O-8664 available to researchers on request? | H | Ask UIC |
| RQ-F-05 | Which statements of the recorded Welte talk differ from the slides? | L | Review the recording |
| RQ-F-06 | Will the ETSI FRMCS radio profile adopt the 3 MHz option for n100? | M | Watch new versions of TS 103 793 |
| RQ-F-07 | Which changes apply to the other group call documents: 03.69, 04.68, 04.69, 08.08, the MAP documents and 24.008? | H | Same method; needed before Phase 5 |

## Architecture

| ID | Question | Priority | How to answer |
|---|---|---|---|
| RQ-1-01 | How many railways signed the MoU and the Agreement on Implementation? | L | Original UIC documents |
| RQ-1-02 | How are functional numbers of a roaming train translated between networks? | M | O-8350, MORANE E10T6001 and E12T6001 |
| RQ-1-03 | How long does service take to recover after an MSC failure with TS 103 147? | M | No figure found; perhaps supplier or operator papers |
| RQ-1-04 | Which mandatory controller functions differ between ISDN and SIP dispatcher interfaces? | M | EIRENE SRS chapter 8 against TS 103 389 |
| RQ-1-05 | How is the emergency call set-up time measured in the field? **Answered:** from pressing the button on one mobile to the first audible warning on the other, with both in idle mode [UIC-O-2875, 3.1.2, 3.1.3.1]. Only calls that were set up count, and an intended delay in the radio is subtracted. Listeners that join late or already have another call are therefore not covered | – | Done |

## Radio and physical layer

| ID | Question | Priority | How to answer |
|---|---|---|---|
| RQ-2-01 | On what basis is reception at 900 MHz between 250 and 500 km/h verified? *Partly answered:* the UIC network test specification does not cover it; it lists FRS 4.1.4 as a mobile requirement without network coverage [UIC-O-3001-4, table of requirements] | H | Mobile test specifications, TR 45.050 annexes |
| RQ-2-02 | How large is the frequency step at handover near a mast, and how do receivers follow it? | M | SIM-01, literature |
| RQ-2-03 | Do field data relate the number of handovers to late movement authorities? The arithmetic no longer predicts a limit | H | Published QoS campaigns |
| RQ-2-04 | How often is SI 10bis/ter really deployed for listeners? | L | Operator publications |
| RQ-2-05 | Where do the 3 and 6 dB ETCS coverage increments come from? | M | EIRENE change history, MORANE reports |
| RQ-2-06 | What residual interference remains with improved receivers beside 5G carriers? | M | ECC Report 318, ERA material |
| RQ-2-07 | Is there an official or accepted propagation model for railway tunnels at 900 MHz? | M | ITU-R recommendations, literature |
| RQ-2-08 | Which national lines use frequency hopping, given so few carriers? | L | Operator publications |
| RQ-2-09 | Which shadow margin do railways plan with, so that 95 % holds in *every* 100 m and not only on average? | H | Planning guidelines of UIC and operators; O-8350 if it becomes available |

## Logical channels

| ID | Question | Priority | How to answer |
|---|---|---|---|
| RQ-3-07 | Do approved changes that TS 102 281 does not list apply when listed changes build on them (03.68-A027 to -A030, 43.068-0002, and those that created clauses such as 11.3.7.2)? | M | Ask ETSI TC RT |
| RQ-3-08 | Must a mobile that loses an uplink request wait 1 s or report the rejection at once (DISC-24)? | M | ETSI TC RT, conformance tests for ASCI mobiles |
| RQ-3-09 | How much speech does a listener lose when the new cell belongs to another location area? No separate limit was found | M | Published measurements; UIC test specifications |
| RQ-3-10 | How do networks verify that the NCH is present and correct in every cell of an emergency area? | L | Operator and supplier documents |
| RQ-3-11 | In which order does a listener that lost the radio link search known channels, reselect a cell and return to idle mode (DISC-30)? | M | ETSI TC RT, conformance tests |
| RQ-3-12 | Does "DRX mode" in TS 103 169, Table 1, include reduced NCH monitoring, which EIRENE advises against (DISC-21)? | M | ETSI TC RT |
