# Roadmap

Questions and acceptance criteria for each phase are in [Phases 3 to 11](research/questions/phases-3-to-11.md). A phase starts only after the owner approves it.

| Phase | Subject | Depends on | Main obstacle |
|---|---|---|---|
| 0 | Foundation | none | Missing documents |
| 1 | Architecture | 0 | Roaming documents |
| 2 | Radio and physical layer | 0 | No specified performance above 250 km/h at 900 MHz |
| 3 | Logical channels | 2 | Later change requests to group call channels |
| 4 | Data link (LAPDm) | 3 | None known; documents retrieved |
| 5 | Layer 3 | 3, 4 | Size; scope must be cut early |
| 6 | Railway services | 1, 5 | MORANE documents need full review |
| 7 | Railway data, ETCS, FRMCS | 1, 2 | SUBSET-093 v4.0.0 not obtained |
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

1. **Obtain SUBSET-093 v4.0.0, O-2475 v4.0.0 and the UIC O-documents.** This costs an e-mail and removes the largest uncertainty.
2. **Build the change request table** (RQ-F-02) for GSM 03.68 and 04.18. Phases 3 and 5 would otherwise describe a text that GSM-R has modified.
3. **Start Phase 3.** Its documents are already retrieved.

Phase 7 should wait for step 1, and its FRMCS part for the first FRMCS edition planned for 2027.
