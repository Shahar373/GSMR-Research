# Evidence framework

A set of rules for deciding what a piece of evidence allows one to say. It is a reasoning aid for people. It is deliberately **not
implemented as software that classifies networks**, because such a tool is outside the scope of this work.

## Six evidence categories

| Category | It shows | It does not show | Fictional example |
|---|---|---|---|
| **Standards capability** | A specification defines the feature | That anyone built it | A specification describes a "moon gate" |
| **Feature compatibility** | Something is consistent with the feature | That it is the only explanation | A field is set as the moon gate would set it; other features set it too |
| **Service support** | Both sides offer the service here and now | Purpose or operator | The moon gate opens on request |
| **Railway-specific requirement** | A railway document requires it | That a given system conforms | The *Garden Railway Rulebook* requires moon gates |
| **Insufficient evidence** | A question remains open | Anything about the answer | One field, no context |
| **Conflicting evidence** | Two credible sources disagree | Which one is right | Rulebook and annex give different numbers |

The first four correspond to `subject_level` in the register. The last two are expressed by classification and verdict.

## Classification: how well do we know the statement?

| Class | Rule |
|---|---|
| `VERIFIED_PRIMARY` | Found in the issuing body's own text: clause recorded, anchor phrase checked |
| `VERIFIED_SECONDARY` | Supported by a page, summary or index, not checked in the primary text |
| `DERIVED` | Follows from other entries, which are named |
| `HYPOTHESIS` | Plausible, with stated open points |
| `CONFLICTING_SOURCES` | At least one source on each side |
| `UNKNOWN` | A question we recorded and cannot answer |

## Verdict: is the statement supported?

| Verdict | Use when | Never use when |
|---|---|---|
| `SUPPORTED` | Evidence at the right level supports it | Evidence is one level lower |
| `PARTIALLY_SUPPORTED` | Part of it is supported, and the part is named | The rest is simply unknown and unnamed |
| `NOT_SUPPORTED` | There is **contrary** evidence | Nothing was found |
| `NOT_ESTABLISHED` | Evidence is missing or too weak | Contrary evidence exists |
| `INCONCLUSIVE` | Evidence exists and points both ways | No evidence exists |
| `NOT_TESTED` | A test would settle it and was not done | A test was done |

## Rules

1. **Missing information is never evidence of absence** (PDA-MET-001).
2. **Synthetic tests are never evidence about operational networks** (PDA-MET-003).
3. Evidence stays at its own level (PDA-MET-002). Moving up a level needs a written argument with its assumptions.
4. Compatibility is not discrimination. Evidence favours one explanation only if the alternatives would make it less likely.
5. A derived statement is at most as certain as its weakest premise.
6. Every negative statement says what was searched, and how completely.
7. Conflicts are recorded, not averaged. A preferred reading is labelled as a preference.
8. Definitions come first. "GSM-R" here means conformance to the EIRENE and EN 301 515 requirements.

The validator enforces rules 1, 2, 5 and parts of 3 and 7 by program. The others depend on review.

## Decision path

```mermaid
flowchart TB
    Q["Claim"] --> D{"Are the terms defined?"}
    D -->|no| X1["Define first"]
    D -->|yes| E{"Is there any evidence?"}
    E -->|no| T{"Could a test settle it?"}
    T -->|"yes, not done"| V1["NOT_TESTED"]
    T -->|no| V2["NOT_ESTABLISHED"]
    E -->|yes| C{"Do credible sources disagree?"}
    C -->|yes| V3["INCONCLUSIVE, record both"]
    C -->|no| L{"Is the evidence at the level of the claim?"}
    L -->|"lower level"| V4["NOT_ESTABLISHED, or PARTIALLY_SUPPORTED if a part is covered"]
    L -->|yes| A{"Does it exclude the alternatives the claim excludes?"}
    A -->|no| V4
    A -->|"yes, in favour"| V5["SUPPORTED"]
    A -->|"yes, against"| V6["NOT_SUPPORTED"]
```

## Worked theoretical examples

| Claim about an invented system | Available information | Category | Verdict |
|---|---|---|---|
| "The standard allows group calls" | Generic specification, clause checked | Standards capability | SUPPORTED |
| "*Lakeside Harbour* supports group calls in cell 3" | Its operator's configuration sheet says so | Service support | SUPPORTED, for that cell and date |
| "*Lakeside Harbour* is GSM-R" | Group calls are supported | Feature compatibility | NOT_ESTABLISHED |
| "*Lakeside Harbour* is not GSM-R" | Nobody mentioned EIRENE | Insufficient evidence | NOT_ESTABLISHED |
| "*Lakeside Harbour* is not GSM-R" | The operator states that no EIRENE function is implemented | Contrary evidence at the right level | NOT_SUPPORTED for "is GSM-R" |
| "*Northern Line* is GSM-R" | A conformity assessment against the profile | Railway-specific requirement, met | SUPPORTED |
| "Shunting mode is MI" | Two EIRENE documents disagree | Conflicting evidence | INCONCLUSIVE (PDA-RWY-004) |

A real determination of this kind rests on conformity documents and the operator's own statements. It does not rest on radio
observations.
