# Open technical questions

| # | Question | Why it is open | What would settle it |
|---|---|---|---|
| 1 | Is shunting mode mandatory for interoperability? | SRS 16.1.0 and FRS 8.1.0 disagree about support by the network (PDA-RWY-004). For the cab radio they agree on MI (PDA-RWY-030) | A UIC errata record or change request |
| 2 | Is the transfer delay defined for 28 or 30 octets? | SUBSET-093 contradicts itself, and so does its test specification (PDA-DAT-012). The clause and the test frame favour 28 (PDA-DAT-020) | Clarification by UNISIG or UIC |
| 3 | Does any system information field declare a railway network? | None found, review incomplete (PDA-SI-010) | A full review of all types and rest octets, both releases |
| 4 | How often do public networks indicate ASCI? | Not tested, no observation planned (PDA-SI-013) | Published operator information |
| 5 | Do operational networks meet the SUBSET-093 values? | Not examined (PDA-DAT-014) | Published measurement campaigns |
| 6 | Do voice and train protection move between FRMCS and GSM-R together or separately? | TS 103 765-3 assumes one system at a time (PDA-FRM-013); SRS 2.1.0 lets them change separately (PDA-FRM-016). It also names other parts of TS 103 765 for the procedure than the one where it was found (PDA-FRM-018) | UIC and ETSI TC RT clarification, or the V3 documents |
| 7 | What changed in later FRMCS specifications? | SRS 2.1.0 was read in part (PDA-FRM-017). The newer functional and interface specifications were not opened | A full comparison of the v1 and v2 sets |
| 8 | How does EuroRadio map to each EN 50159 threat? | The standard was not consulted (PDA-SEC-009) | A licensed copy |
| 9 | What does the CCS TSI itself require? | Only the ERA index page was read (PDA-REL-005) | The legal text |
| 10 | Why are *Uplink Reply* and *Notification Response* excluded for interoperability functions? | The rule is verified (PDA-ASC-008), and the UIC test specification treats the feature as optional and checks that emergency calls are unaffected (PDA-ASC-011). The reason is not stated in what we read | ETSI TC RT meeting documents |
| 11 | Which releases introduced each group identity length? | Only R99, Rel-4 and Rel-19 texts were compared (PDA-ASC-007). TS 102 281 points to a Rel-7 change (PDA-REL-011) | The change request itself |
| 12 | Is ETCS over GSM-R packet mode ever required to use TLS? | SUBSET-146 has no such entry (PDA-SEC-024); other sources were not searched exhaustively | National rules, later baselines |
| 13 | Is SUBSET-093 binding, although it is on an informative list? | A mandatory document refers to it (PDA-REL-015) | The legal text and the application guide |
| 14 | Which establishment delay belongs in the timer calculation of SUBSET-037-1? | It uses 8.5 s and names SUBSET-093, which now says 10 s (PDA-DAT-029) | UNISIG |

Questions 1, 2 and 9 have the greatest effect on requirements work.

## Answered since the first version

| Question | Answer |
|---|---|
| How does a train move from FRMCS back to GSM-R? (first form of question 6) | FRMCS SRS 2.1.0 describes it: by EDOR registration for train protection (PDA-FRM-014) and by a mode switch for voice (PDA-FRM-015). The trigger for train protection is in SUBSET-026, which was not studied |
