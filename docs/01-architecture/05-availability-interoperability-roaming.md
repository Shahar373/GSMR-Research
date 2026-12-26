# 5. Availability, interoperability and roaming

## Availability

GSM-R specifications say little about *how* a network reaches its availability; most of it is national design. What the documents give:

| Mechanism | What it does | Status |
|---|---|---|
| Overlapping or double radio coverage | A failed BTS is covered by its neighbours | National design choice; not found as an MI requirement `UNKNOWN` beyond that |
| RANflex | One BSC connects to several MSCs; load and failures are shared | *Can* be used; if it is, ETSI documents apply [EIRENE-SRS, 2.9] |
| Group call redundancy | A second MSC and GCR take over new group calls | [TS-103147, 5.3] |
| GGSN and DNS redundancy | Duplicate packet gateway and name server | Optional [EIRENE-SRS, 2.9.5, 2.9.6] |
| Two radios in the EDOR | A second connection for RBC change, and a spare | At least two simultaneous connections, MI [EIRENE-SRS, 16.3.3] |

**Limits of core redundancy.** The ETSI scheme switches over automatically but does not have to keep calls alive when an MSC fails [TS-103147, 4.2]. A failure still interrupts emergency calls and ETCS sessions in progress. What it shortens is the time until new ones are possible.

**Why redundancy was hard to add.** RANflex spreads mobiles in one cell over several MSCs. A group call needs all of them to follow one anchor MSC and one GCR. TS 103 147 combines the solutions that 3GPP had added in later releases, among them a designated group-call-serving MSC. This is an example of a railway feature (group calls) colliding with a generic GSM feature (pooling).

## Interoperability

Interoperability rests on four agreements:

1. **Common spectrum.** Every EIRENE mobile works in 876-880/921-925 MHz.
2. **Common options.** The MI class, and the ASCI option table [TS-103169].
3. **Common numbering and addressing.** So that a foreign driver's functional number can be registered and called.
4. **Common train control layers.** EuroRadio and the ETCS bearer.

Within the EU only the MI requirements are mandated by the interoperability rules [ERA-CCS-APPENDIX-A]. An "M" requirement is mandatory for an EIRENE system without having that legal force.

## Roaming and border crossing

| Case | Description |
|---|---|
| Interconnection | GSM-R networks are linked, so that calls and addressing work between them, MI [EIRENE-SRS, 17.1.1] |
| Roaming between GSM-R networks | A foreign train registers in the visited network, MI [EIRENE-SRS, 17.2.1] |
| Border crossing | Networks can be configured to support it, MI [EIRENE-SRS, 17.3.1]. The functions themselves are only M [EIRENE-SRS, 17.3.2] |
| Fallback to public networks | Used by some railways where coverage is missing. No clause that regulates it was found; railway functions cannot be assumed there. `HYPOTHESIS` |

Network selection order in the SIM: home EIRENE network, then foreign EIRENE networks, then others [EIRENE-SRS, 10.5.1].

Each railway may choose its own authentication algorithm without harming roaming [EIRENE-SRS, 10.7.4]. The reason is ordinary GSM design: the visited network receives ready-made challenge and response values and never runs the home algorithm.

The interface-level rules are in UIC O-8350 and O-8300. Neither could be read, so this chapter stops at requirement level.

## Railway-specific versus inherited: summary

| Topic | Inherited from GSM | Added for railways |
|---|---|---|
| Radio | Everything in the physical layer | Band, coverage levels, improved receivers |
| Mobility | Handover, reselection | Time limits, group receive mode reselection |
| Voice | Telephony, conference, supplementary services | Group and broadcast calls, uplink control, emergency call, confirmation |
| Addressing | MSISDN, USSD, Follow Me | Functional and location dependent addressing, numbering plan |
| Priority | None in basic GSM beyond emergency calls | eMLPP with fixed railway levels |
| Data | Transparent bearer, GPRS | EDOR, EuroRadio, QoS limits |
| Security | Authentication, ciphering, SIM | End-to-end protection above the network |
| Operation | O&M concepts | Dispatcher systems, voice recording |
