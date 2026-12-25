# Research questions and acceptance criteria, Phases 3 to 11

Phase 3 is documented and awaits review. Phases 4 to 11 are planned, **not started**. The limits of [CLAUDE.md](../../CLAUDE.md) apply to all of them.

## Phase 3: Logical channel architecture

| ID | Question |
|---|---|
| RQ-3-01 | Which control channel combinations allow an NCH, and how does it share blocks with paging and access grant? **Answered:** iv and v, on slot 0 only; it takes blocks reserved for access grants ([chapter 2](../../docs/03-logical-channels/02-channel-combinations.md)) |
| RQ-3-02 | Which channels does each service use, step by step: telephony, group call talker, group call listener, data, packet? **Answered:** [chapter 3](../../docs/03-logical-channels/03-services-step-by-step.md) |
| RQ-3-03 | What does a mobile lose when notifications lack a channel description? **Answered:** time, and silence on the uplink; excluded for interoperable calls ([chapter 4](../../docs/03-logical-channels/04-notification.md)) |
| RQ-3-04 | How are uplink access, uplink busy and uplink free signalled on a group channel? **Answered:** [chapter 5](../../docs/03-logical-channels/05-group-channel.md); one point is disputed, DISC-24 |
| RQ-3-05 | How does a listener follow paging and notifications while receiving a group call? **Answered:** over FACCH and SACCH of the group channel ([chapter 4](../../docs/03-logical-channels/04-notification.md)) |
| RQ-3-06 | Which information must a GCR hold for each group and area, and which part of it reaches the radio side? **Answered:** [chapter 5](../../docs/03-logical-channels/05-group-channel.md) |

**Accepted when** every logical channel has purpose, direction, mapping and clause; the mapping is reproduced by a test for each permitted combination; group channel behaviour is described for talker, listener and dispatcher; and NCH statements are checked against the change request list. Follow-up questions RQ-3-07 to RQ-3-11 are in the [open questions](open-questions.md); the assessment is on the [status page](../../RESEARCH_STATUS.md).

## Phase 4: Data link, LAPDm

| ID | Question |
|---|---|
| RQ-4-01 | How does LAPDm differ from ISDN LAPD, and why? |
| RQ-4-02 | Which frame formats belong to which channel, and where is there no acknowledged mode? |
| RQ-4-03 | How does contention resolution work, also for group call uplink access? |
| RQ-4-04 | Which timers and counters matter for the 4 s call set-up limit? |

**Accepted when** frame formats and state machine are documented with clauses; encoder and decoder for *synthetic* frames pass published examples or property tests; and each timer has a value and a source.

## Phase 5: Layer 3

| ID | Question |
|---|---|
| RQ-5-01 | How do radio resource, mobility and connection management divide the work? |
| RQ-5-02 | Which messages and information elements did ASCI add? |
| RQ-5-03 | What are the state machines of group call control and broadcast call control? |
| RQ-5-04 | Which later change requests alter message coding against Release 1999? |

**Accepted when** each message in scope has a table with clause and release; state machines exist as diagrams and data and agree; and unknown elements are listed.

## Phase 6: Railway services

| ID | Question |
|---|---|
| RQ-6-01 | What is the exact sequence of a railway emergency call, from button to confirmation? |
| RQ-6-02 | How does pre-emption work at cell and network level, and what happens to an ETCS call? |
| RQ-6-03 | How are functional numbers registered, taken over and released, including errors? |
| RQ-6-04 | How accurate is cell-based location addressing, and what do the enhanced methods add? |
| RQ-6-05 | What happens when confirmations are lost? |
| RQ-6-06 | How does shunting mode work, with its link assurance signal? |

**Accepted when** each service has actors, normal sequence, failure cases, timing budget and requirement IDs; and conflicts between services are described.

## Phase 7: Railway data and train control

| ID | Question |
|---|---|
| RQ-7-01 | Which data rates are mandatory in SUBSET-093 v4.0.0? **Answered:** only BS25, transparent 4.8 kbit/s [SUBSET-093-V4, 6.2.1.1] |
| RQ-7-02 | What are the current QoS limits for circuit and packet mode? **Answered** in the [data chapter](../../docs/01-architecture/04-data-and-etcs-architecture.md). Remaining: how strict must acceptance be ([DISC-28](../../docs/00-foundation/discrepancies.md))? |
| RQ-7-03 | How large are cell-change gaps in packet mode with and without NACC, by the standard's timers? |
| RQ-7-04 | How does an RBC handover use two connections? |
| RQ-7-05 | How do the EuroRadio layers divide connection supervision, and which timer reacts first? |
| RQ-7-06 | How can a train move between GSM-R and FRMCS areas, and which document will define it? *Partly answered:* on-board procedure in TS 103 765-3, 7.1.4.1; network side open |
| RQ-7-07 | Will the acceptance limit for late movement authorities be raised from 99.9 % towards the required 99.995 %, and what measurement time would that need? |

**Accepted when** the ETCS session is described at service level for both modes; every QoS figure comes from the current version or is marked; and the FRMCS chapter is re-checked against the first edition.

## Phase 8: Defensive security architecture

Conceptual only. Cryptanalysis, key recovery, circumvention and attack procedures are excluded.

| ID | Question |
|---|---|
| RQ-8-01 | Where are the trust boundaries, and what does each layer guarantee and not guarantee? |
| RQ-8-02 | Who is responsible for keys and identities: railway, operator, supplier? |
| RQ-8-03 | What does the absence of listener authentication and of mandatory group ciphering mean for how operators should treat voice content? |
| RQ-8-04 | How do EuroRadio, TLS and radio-layer protection complement each other? |
| RQ-8-05 | How do availability threats differ from integrity threats in a fail-safe system? |

**Accepted when** a trust boundary diagram and responsibility table exist; each protection is tied to a clause; conclusions are phrased as defensive recommendations; and a review confirms that nothing operationally harmful is included.

## Phase 9: Synthetic protocol laboratory

| ID | Question |
|---|---|
| RQ-9-01 | Which message subset teaches most with least complexity? |
| RQ-9-02 | Which declarative format suits GSM Layer 3 definitions? |
| RQ-9-03 | How can the software guarantee that only synthetic input is accepted? |
| RQ-9-04 | Which published examples can serve as test vectors? |

**Accepted when** serialise and parse are inverse for all supported messages; malformed input never crashes the parser; only fictional identifiers pass; and published examples are reproduced.

## Phase 10: Validation

| ID | Question |
|---|---|
| RQ-10-01 | Which requirements can be tested by software, and which only by inspection? |
| RQ-10-02 | How are changes in standards detected and their effect traced? |
| RQ-10-03 | Which conformance test descriptions of TS 151 010 can be used conceptually? |

**Accepted when** every requirement has a validation method and result; coverage is reported honestly including untested items; and regression runs automatically.

## Phase 11: Educational application

| ID | Question |
|---|---|
| RQ-11-01 | Which views help a learner most? |
| RQ-11-02 | How should evidence class and uncertainty be displayed? |
| RQ-11-03 | How are Hebrew and English presented together with left-to-right protocol data? |

**Accepted when** it runs offline on Windows, Linux and Raspberry Pi 5; every displayed rule links to its source; the [proposed architecture](../../docs/11-application/proposed-software-architecture.md) was reviewed first; and a first-time user can follow a group call without other material.
