# Roadmap

Questions and acceptance criteria for each phase are in [Phases 3 to 11](research/questions/phases-3-to-11.md). A phase starts only after the owner approves it. **Phases 0 to 3 are documented; Phase 4 waits for approval.** The assessment of each is on the [status page](RESEARCH_STATUS.md).

| Phase | Subject | Depends on | Main obstacle |
|---|---|---|---|
| 0 | Foundation | none | Missing documents |
| 1 | Architecture | 0 | Roaming documents |
| 2 | Radio and physical layer | 0 | No specified performance above 250 km/h at 900 MHz |
| 3 | Logical channels | 2 | None left for the theory; three disagreements between baseline documents |
| 4 | Data link (LAPDm) | 3 | None known; documents retrieved |
| 5 | Layer 3 | 3, 4 | Size; change requests to 04.68, 04.69 and 08.08 not yet compared (RQ-F-07) |
| 6 | Railway services | 1, 5 | MORANE documents need full review |
| 7 | Railway data, ETCS, FRMCS | 1, 2 | The FRMCS edition planned for 2027 |
| 8 | Defensive security architecture | 6, 7 | EN 50159 must be bought |
| 9 | Synthetic protocol laboratory | 4, 5, 6 | Separate approval of executable scope |
| 10 | Validation | 9 | Mobile conformance document not retrieved |
| 11 | Educational application | 9, 10 | Separate approval |

<!-- diagram: roadmap.mmd -->
```mermaid
flowchart LR
    P0["0 Foundation"] --> P1["1 Architecture"]
    P0 --> P2["2 Radio"]
    P2 --> P3["3 Logical channels"] --> P4["4 Data link"] --> P5["5 Layer 3"]
    P1 --> P6["6 Railway services"]
    P5 --> P6
    P1 --> P7["7 Data and ETCS"]
    P2 --> P7
    P6 --> P8["8 Security architecture"]
    P7 --> P8
    P5 --> P9["9 Synthetic laboratory"]
    P6 --> P9
    P9 --> P10["10 Validation"] --> P11["11 Application"]
```

## Recommended next steps

Done since the first edition: SUBSET-093 v4.0.0 and O-2475 v4.0.0 obtained; change request table for 03.68, 04.18 and the group receive part of 03.22; Phase 3.

1. **Review Phase 3**, best by somebody who has worked with GSM-R base stations. Four questions fit into one e-mail to ETSI TC RT: RQ-3-07, RQ-3-08, RQ-3-11 and RQ-3-12.
2. **Extend the change request table** to 04.68, 04.69 and 08.08 (RQ-F-07) before Phase 5. The method and tools exist.
3. **Start Phase 4** (LAPDm) after approval. Its documents are retrieved and it does not depend on step 2.
4. **Ask UIC** for O-8350, O-8300, O-8664 and O-2875. Roaming in Phases 1 and 6 depends on them.

The FRMCS part of Phase 7 should wait for the first FRMCS edition planned for 2027.
