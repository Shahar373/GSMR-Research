# Changelog

## 2026-12-25, session S7, phase 2

On branch `research/s7-standards-protocol-decoder`.

- ADR-0006 accepted by the owner.
- System versions 1.0, 1.1, 2.2, 2.3 and 3.0 added. Decoding of 2.0 and 2.1 is unchanged. Versions 2.4 to 2.15 are now refused, because SUBSET-026 v4.0.0 calls them not valid.
- Test sequences of editions 2.3.3 and 4.0.0 converted and compared; every difference classified; discrepancies DISC-47 to DISC-58.
- Statistics of official vectors and laboratory fixtures kept apart, by edition and system version.
- Element for functional numbers rewritten after ETSI TS 102 610.
- Contract 2 for the desktop application with automated tests; benchmark; codec checked with the A-law, µ-law and synchronisation sequences.

## 2026-12-25, session S7

On branch `research/s7-standards-protocol-decoder`.

- Offline decoder for ETCS application data, system versions 2.0 and 2.1, checked against the published test sequences.
- Voice laboratory: EIRENE numbers, priorities, synthetic calls, generated audio, full rate codec checked against the ETSI sequences.
- Inspector interface, replay records and integration contract for the desktop application.
- Capability matrix generated from the fixtures; discrepancies DISC-40 to DISC-46.
- Proposed ADR-0006, which amends ADR-0002 and needs the owner's decision.

## Phase 3, 2026-12-25

On branch `research/phase-3-logical-channels`.

- Comparison with the two other research sessions: report, source map, conflict list.
- ETCS quality of service rewritten from SUBSET-093 v4.0.0; the first edition used the superseded v2.3.0.
- Register of change requests to 03.68, 04.18 and 03.22, with a generated table and an index by clause.
- Phase 3: six chapters on logical channels, technical report, Hebrew summary, offline mapping model with tests.
- Second independent review and a [correction log](docs/00-foundation/correction-log.md).
- Validator and tests cover the new registers.

## Phases 0 to 2, 2026-12-25

First version, on branch `research/phase-0-2-foundation`.

- Standards catalogue, requirements and traceability matrix.
- Phase 0: landscape, source quality, discrepancies, inaccessible documents, research plan.
- Phase 1: seven architecture chapters with diagrams, comparison matrix.
- Phase 2: nine chapters on radio theory; synthetic models and tests.
- Questions and acceptance criteria for Phases 3 to 11; proposed software architecture.
- Hebrew README and a Hebrew executive summary for each phase.
- Validation tools.
- Corrections after an independent review; see the [critical review](docs/00-foundation/critical-review.md).
