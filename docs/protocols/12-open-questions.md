# Open technical questions

| # | Question | Why it is open | What would settle it |
|---|---|---|---|
| 1 | Is shunting mode mandatory for interoperability? | SRS 16.1.0 and FRS 8.1.0 disagree (PDA-RWY-004) | A UIC errata record or change request |
| 2 | Is the transfer delay defined for 28 or 30 octets? | SUBSET-093 contradicts itself (PDA-DAT-012) | Clarification by UNISIG |
| 3 | Does any system information field declare a railway network? | None found, review incomplete (PDA-SI-010) | A full review of all types and rest octets, both releases |
| 4 | How often do public networks indicate ASCI? | Not tested, no observation planned (PDA-SI-013) | Published operator information |
| 5 | Do operational networks meet the SUBSET-093 values? | Not examined (PDA-DAT-014) | Published measurement campaigns |
| 6 | How does a train move from FRMCS back to GSM-R during a journey? | The direction from GSM-R to FRMCS has an on-board procedure (PDA-FRM-012). For the way back none was found, and the system architecture specifies neither (PDA-FRM-009). TS 103 792 covers calls and text between the systems (PDA-FRM-010) | A full reading of TS 103 765 and the newer UIC specifications |
| 7 | What changed in later FRMCS specifications? | Only v1.0.0 of the UIC set was read; parts are incomplete (PDA-FRM-004) | The v2 documents |
| 8 | How does EuroRadio map to each EN 50159 threat? | The standard was not consulted (PDA-SEC-009) | A licensed copy |
| 9 | What does the CCS TSI itself require? | Only the ERA index page was read (PDA-REL-005) | The legal text |
| 10 | Why are *Uplink Reply* and *Notification Response* excluded? | The rule is verified (PDA-ASC-008), the reason is not stated in what we read | ETSI TC RT meeting documents |
| 11 | Which releases introduced each group identity length? | Only R99, Rel-4 and Rel-19 texts were compared (PDA-ASC-007). TS 102 281 points to a Rel-7 change (PDA-REL-011) | The change request itself |
| 12 | Is ETCS over GSM-R packet mode ever required to use TLS? | SUBSET-146 has no such entry (PDA-SEC-024); other sources were not searched exhaustively | National rules, later baselines |

Questions 1, 2 and 9 have the greatest effect on requirements work.
