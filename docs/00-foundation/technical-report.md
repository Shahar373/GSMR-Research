# Technical report: Phases 0 to 2

Phase 3 has [its own report](../03-logical-channels/technical-report.md).

A summary of the results. Details, clauses and evidence are in the linked chapters.

## 1. What GSM-R is

GSM-R is a GSM network of Release 1999, selected by [EN-301515], corrected by the change requests in [TS-102281], and used as [EIRENE-SRS] prescribes. Railways obtained three things from it that public GSM does not give:

1. **Group communication with priority.** One call reaches all trains in an area, on one shared channel per cell, and pushes aside less important traffic.
2. **Calls to roles and places.** "Driver of train 1234" and "the controller responsible here".
3. **A bearer for train control** with specified quality.

The radio itself is plain GSM: same modulation, frame, coding. The railway part of the radio lies in *requirements*: band, field strength, probability, speed, receiver robustness.

## 2. Architecture

Standard GSM elements (BTS, BSC, MSC, HLR, VLR, AuC, EIR, SGSN, GGSN) keep their roles. The added elements are the group call register, addressing functions, dispatcher systems and, attached from outside, the RBC. [Chapter 2](../01-architecture/02-network-architecture.md) has a table with the origin of each element.

A group call has a single owner, the anchor MSC. That makes the call simple and creates a central point of failure. The ETSI redundancy scheme provides a replacement for new calls and accepts that current ones drop [TS-103147].

For ETCS the network is a **channel that is not trusted**. Above it, EuroRadio detects corrupted or forged messages, and the ETCS application has to detect delay, loss, reordering and replay [SUBSET-037-2, Annex A]. For the ETCS bearer, quality of GSM-R is thus mainly a matter of punctuality and capacity. **This does not hold for voice:** the railway emergency call has no such layer above it.

## 3. Radio

| Question | Answer |
|---|---|
| How much spectrum? | 19 carriers in the UIC band |
| How wide is a GSM signal? | 99 % of the power in 245 kHz, more than the 200 kHz spacing |
| What does the Gaussian filter cost? | 0.49 dB against MSK |
| How strong must the signal be? | −98 dBm for voice; −95 to −92 dBm for ETCS, with 95 % probability in every 100 m |
| What does 500 km/h do? | 428 Hz Doppler; without line of sight the channel changes within one time slot |
| Is timing advance a limit? | No: one step in 4 s at 500 km/h, 34.9 km maximum range |
| Where does interleaving fail? | At walking speed, as in yards |
| Why do public networks disturb? | Neighbouring band without a gap: intermodulation, blocking, wideband emissions |

Three results deserve special attention.

**The specified test range ends at 250 km/h, the requirement at 500 km/h.** No document reviewed closes this gap at 900 MHz. With a strong direct ray the effect is mainly a frequency offset, which a receiver can follow. Without one, a simple receiver runs into an error floor that no transmit power removes.

**Cell size is a compromise with three sides.** Long cells mean few handovers. Short cells mean field strength and capacity. Under SUBSET-093 v4.0.0 the handover rate alone is not the limit: 2 km cells at 350 km/h leave about 19 clean seconds between handovers, and 7 are enough. The first edition said the opposite, from superseded figures.

**A propagation model can be off by more than any margin.** For viaducts on one Chinese line, errors of 15 dB (Hata) and 20 dB (Winner) are reported at second hand [HE-2013-TAP, I]. In our fictional example, a 15 dB error in the unfavourable direction reduces a 23.8 km range to 8.9 km.

## 4. Comparison

GSM-R is spectrally less efficient than TETRA or DMR for speech (25 kHz instead of 6.25 kHz per channel). In return it has short symbols and an equaliser. FRMCS separates services from the radio, which removes the main weakness of GSM-R: that a railway function cannot outlive its radio technology. [Matrix](../01-architecture/07-comparison-matrix.md).

## 5. Reliability of these results

- The catalogue lists 207 documents. Of these, 65 were reviewed in selected clauses, 123 only retrieved, 19 not obtained.
- 106 requirements are recorded (17 of them from Phase 3), all but one with a checked clause; mathematical ones are recalculated by tests.
- The ETCS quality figures now come from SUBSET-093 v4.0.0. That document is informative in law, and its acceptance test is less strict than its requirement.
- Nothing was measured, on equipment or in a network.
- 29 disagreements or gaps between sources are recorded in the [register](discrepancies.md); two more were withdrawn after review.

- A [second review](independent-review-2.md) checked about 460 further statements: 12 were wrong and 21 misleading. All are [corrected](correction-log.md).

The [critical review](critical-review.md) lists the conclusions most likely to be wrong.

## 6. Next

The QoS documents, the change request table and Phase 3 are done. Open points and next steps are in the [roadmap](../../ROADMAP.md).
