# 1. History, motivation and operational needs

## Why railways wanted a common digital radio

European railways ran incompatible national analogue systems for train radio, shunting and maintenance. A locomotive that crossed a border needed several radios. Two needs pushed towards one system:

- **Voice interoperability.** A driver must be able to reach the responsible controller, and receive an emergency call, on every network.
- **Train control by radio.** ETCS level 2 sends movement authorities over the air, so the radio becomes part of the signalling system.

Mandating one radio bearer is what makes GSM-R part of ERTMS, together with ETCS.

## Timeline

| Year | Event | Evidence |
|---|---|---|
| 1991-1993 | GSM selected as the basis. Welte gives 1991/92 as the time when GSM "wins" over TETRA because it was already deployed. 3GPP TR 45.050 states that UIC decided in 1993 | `CONFLICTING_SOURCES`, [DISC-01](../00-foundation/discrepancies.md); [TR-145050, 10], [WELTE-EP11-SLIDES] |
| 1992 | EIRENE project starts, to write the railway requirements | `VERIFIED_SECONDARY` [WELTE-EP11-SLIDES] |
| 1995 | CEPT recommends the 900 MHz railway frequencies in T/R 25-09 | `VERIFIED_PRIMARY` for the statement [TR-145050, 10]; the recommendation itself was not read |
| 1995-2000 | MORANE validates the concept with trial networks in France, Germany and Italy | `VERIFIED_SECONDARY` [WELTE-EP11-SLIDES], [ITU-R-M2418] |
| 1997 | Railways sign a memorandum of understanding to stop investing in analogue systems; an Agreement on Implementation follows | `VERIFIED_SECONDARY`; numbers of signatories conflict, [DISC-02](../00-foundation/discrepancies.md) |
| 2000 | EIRENE and MORANE specifications finalised | `VERIFIED_SECONDARY` [ITU-R-M2418], [WELTE-EP11-SLIDES] |
| 2011-2015 | Interference from public networks at 900 MHz leads to improved receiver specifications | `VERIFIED_PRIMARY` [TS-10293301]; background [ECC-REP-162], [ERA-INTERF] |
| 2020 | CEPT designates harmonised railway spectrum for GSM-R and its successor | `VERIFIED_PRIMARY` [ECC-DEC-20-02] |
| 2023 | EIRENE 8.1.0/16.1.0 and the first FRMCS specifications | `VERIFIED_PRIMARY` [EIRENE-SRS], [FRMCS-SRS-7800] |
| 2027 (plan) | FRMCS first edition for a new CCS TSI | Plan stated by UIC [UIC-FRMCS-PAGE] |
| about 2035 (expected) | End of supplier support for GSM-R | Expectation stated by UIC [UIC-FRMCS-PAGE]; ITU-R gives "at least until 2025-2030" [ITU-R-M2442] |

Size today: UIC states more than 130 000 km of line in Europe with about 90 000 cab radios, and about 210 000 km worldwide [UIC-FRMCS-PAGE]. These are UIC's own figures, without a published method.

## Why GSM?

The arguments below are the usual ones. The first is documented; the others are this project's reasoning.

1. GSM was a deployed standard with several suppliers, unlike the alternatives of the time [WELTE-EP11-SLIDES].
2. It has cells and handover, which a train at line speed needs. `DERIVED`
3. It has a circuit-switched data service with a constant bit rate, which suits a control link. `DERIVED`
4. What it lacked was group communication, priority with pre-emption and addressing by function. These were added to the GSM standard itself as **Advanced Speech Call Items** (ASCI), so that railways would not depend on a proprietary branch. `DERIVED` from the ASCI documents being 3GPP documents [TS-100933]

## Operational requirements that shape the system

| Need | Requirement | Consequence in the design |
|---|---|---|
| Warn every train in an area at once | Railway emergency call set up in under 4 s in 95 % of cases, 99 % within 1.5 times that [EIRENE-FRS, 3.4] | Group call on a shared channel, highest priority, pre-emption, fast call set-up |
| Reach "the driver of train X", not a phone number | Functional addressing [EIRENE-SRS, 11.3] | Registration of functional numbers, translation in the network |
| Reach "the controller for this place" | Location dependent addressing [EIRENE-SRS, 11.7] | Short codes routed by the cell of the caller |
| Work at speed | Mobiles work from 0 to 500 km/h [EIRENE-FRS, 4.1.4] | Fast handover, overlapping cells, equaliser margin |
| Never lose train control silently | QoS limits for the ETCS bearer [SUBSET-093-V2, 6.3] | Higher field strength, redundancy, supervision in the ETCS application |
| Work abroad | Interconnection, roaming and border crossing [EIRENE-SRS, 17] | Common numbering plan, common band, mandatory options |

Continue with the [network architecture](02-network-architecture.md).
