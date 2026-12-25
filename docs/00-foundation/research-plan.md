# Research plan

## Objective

Build a reference from which an engineer who knows digital radio, but not GSM-R, can learn the system, and from which later phases can develop offline, synthetic educational software. Every technical statement must be traceable to a document or marked as derived, assumed or unknown.

## Scope limits

The project works with public standards, theory and synthetic data only. It does not intercept or record railway communications, does not analyse security for the purpose of defeating it, does not transmit, and connects to no radio hardware in this phase. The binding text is in [CLAUDE.md](../../CLAUDE.md) and [ADR-0002](../decisions/ADR-0002-synthetic-only.md).

## Method

1. **Find the governing document.** Start from the legal and contractual chain (EU regulation, then the ERA list, EIRENE, ETSI and 3GPP), not from articles or implementations.
2. **Read the clause** in the version that applies to GSM-R, which is often not the newest one ([ADR-0003](../decisions/ADR-0003-release-baseline.md)).
3. **Classify the statement** by evidence class and by normative force ([field definitions](../../standards/README.md)).
4. **Cross-check** against at least one independent source where one exists. Where sources disagree, record both in the [discrepancy register](discrepancies.md).
5. **Recalculate.** Any number that is derived here is reproduced by a script and guarded by a test.
6. **Review critically**, and state what might be wrong ([critical review](critical-review.md)).

The earlier OnAir project was treated as non-existent: no result, number or design from it was used.

## Citation style

`[EIRENE-SRS, 3.2.2]` means catalogue entry `EIRENE-SRS`, clause 3.2.2. The class letters of EIRENE are kept: **MI** mandatory for interoperability, **M** mandatory for the system, **O** optional, **I** information [EIRENE-SRS, 1.3.4].

## Phases in this session

| Phase | Question it answers | Output |
|---|---|---|
| 0 Foundation | Which documents define GSM-R, which version applies, and which can be read? | Catalogue, landscape, source quality, discrepancies |
| 1 Architecture | What is the system, who does what, and what did railways add to GSM? | [Architecture chapters](../01-architecture/01-history-and-motivation.md) |
| 2 Radio and physical layer (theory) | How does the air interface work and what do speed and the railway environment do to it? | [Radio chapters](../02-rf-physical-layer/01-spectrum.md), synthetic models |

Later phases are planned but not executed; see the [roadmap](../../ROADMAP.md).

## Definition of done

A phase is not complete because its documents exist. It is complete when its acceptance criteria are met, and those criteria are listed with their current result in [RESEARCH_STATUS.md](../../RESEARCH_STATUS.md).
