# Proposed architecture of the future offline research application

**Status: proposal.** Nothing here is implemented, and implementation needs separate approval (Phase 9 and later).

## Purpose

An offline teaching tool that shows how GSM-R works, with synthetic data: frame structure, coding, group call state machines, addressing and an ETCS session at service level.

## Constraints

- No radio input or output, no import of sample files or captures ([ADR-0002](../decisions/ADR-0002-synthetic-only.md)). The restriction is built into the design: there is no module whose interface accepts such data.
- Fictional identifiers only, from a fixed fictional range that validators enforce.
- Every rule in the code names a requirement ID.
- Runs on Windows, Linux and Raspberry Pi 5.

## Components

<!-- diagram: software-architecture.mmd -->
```mermaid
flowchart TB
    STD["Standards data<br/>catalog, requirements"] --> CORE
    subgraph LIB["Library, no user interface"]
        GEN["Scenario generator<br/>fictional trains, cells, groups"]
        CORE["Protocol model<br/>message definitions, state machines"]
        PHY["Radio theory models<br/>timing, GMSK, coding, fading"]
        NET["Synthetic network<br/>discrete-event simulation"]
        TRACE["Event trace<br/>documented JSON format"]
        GEN --> NET
        CORE --> NET
        PHY --> NET
        NET --> TRACE
    end
    TRACE --> CHECK["Conformance checks<br/>by requirement ID"]
    TRACE --> VIEW["Viewer<br/>timelines, sequence charts, layers"]
    CHECK --> REPORT["Validation report"]
```

| Component | Responsibility | Phase that supplies its content |
|---|---|---|
| Standards data | Single source of requirement IDs | 0 |
| Radio theory models | The present `simulations/` package | 2 |
| Protocol model | Declarative message tables and state machines | 3 to 7 |
| Scenario generator | Reproducible fictional scenarios from a seed | 9 |
| Synthetic network | Discrete-event simulation at message level | 9 |
| Event trace | The only interface between model and viewer | 9 |
| Conformance checks | Assertions linked to requirements | 10 |
| Viewer | Read-only presentation, English and Hebrew | 11 |

## Main design choices

1. **Message level, not waveform level.** Teaching the protocol needs messages. The waveform models stay separate and only illustrate the physical layer.
2. **Declarative definitions.** Message formats are data with clause references, from which serialiser, parser and documentation derive. One error then exists in one place.
3. **A trace file as the boundary.** The viewer can be replaced, and tests need no user interface. A trace carries a mandatory marker that it is synthetic, and the viewer refuses files without it. The marker prevents accidents, not deliberate misuse.
4. **Determinism.** The same seed gives the same trace, which allows regression tests.

## Technology

Python with NumPy for the library. The viewer could be a static web page that reads a trace file, which works offline on all three platforms. The decision is left for Phase 11, after the trace format has proven itself.

## Risks

| Risk | Countermeasure |
|---|---|
| The model looks authoritative while a rule is wrong | Show the evidence class of each rule in the viewer |
| Drift towards a real decoder | ADR-0002; review of each new input path |
| Release confusion | Every message definition states release and change request |
| Too large a scope | Start with one scenario: a group call in three fictional cells |
