# Research plan

Session S3, protocol and data architecture. Branch `research/protocol-data-architecture`.

## Question

How do the GSM and GSM-R protocol layers, the railway voice services and the railway data chain fit together, and what can and
cannot be concluded about a system from standards text alone?

## Starting state

The remote repository was empty when the work began: no commits and no `main` branch. This branch therefore starts from its own
root commit. The consequences for integration are in the [handoff](14-integration-handoff.md).

## Boundaries

| In scope | Out of scope, by instruction |
|---|---|
| Public standards, architecture, comparison, evidence rules | Finding, receiving, following or decoding railway communications |
| A fictional protocol and artificial messages | Live radio, GSMTAP, operational captures, network data |
| Defensive architecture at the level of responsibilities | Cryptanalysis, key recovery, bypass or vulnerability work |
| Theoretical limits of inference | Any tool that identifies or fingerprints a network |

Two editorial decisions follow. Published group identities, short codes, functional-number management strings and access point
names are left out even though they appear in public documents, because the architecture can be explained without them. The
evidence rules are written as a method for people and are not implemented as a classifier.

## Method

1. Collect primary texts from the publishers and record version, date, URL and hash in the
   [source catalogue](../../research/protocols/source-catalog.md).
2. Write each technical claim as one entry in the [evidence register](../../requirements/protocols/evidence-register.md), with a
   clause and a short anchor phrase from that clause.
3. Check every anchor by program against the local text. Entries that fail are corrected or downgraded.
4. Write the documents on top of the register. A claim that matters carries its ID, for example `PDA-LCH-007`.
5. Build a fictional protocol to demonstrate validation practice, and test it.
6. Record what was not read, not found or not settled.

## Work packages

| # | Package | Output |
|---|---|---|
| 1 | Sources and evidence model | catalogue, schema, register, validator |
| 2 | Protocol architecture, channels, layers 2 and 3 | documents 01 to 04 |
| 3 | System information and inference limits | documents 05 and 06 |
| 4 | Railway services and data | documents 07 and 08 |
| 5 | Defensive security | document 09 |
| 6 | Fictional laboratory and tests | `simulations/protocols`, `tests/protocols`, document 10 |
| 7 | Synthesis | Hebrew summary, open questions, limitations, handoff |
