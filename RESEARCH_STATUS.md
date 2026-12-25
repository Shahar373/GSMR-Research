# Research status

As of 2026-12-25. Assessments: COMPLETE, PARTIAL, BLOCKED, NOT STARTED.

| Phase | Assessment | In one sentence |
|---|---|---|
| 0 Foundation | **PARTIAL**, improved | The largest gaps (SUBSET-093 v4.0.0, change requests for group calls) are closed; three UIC documents are missing |
| 1 Architecture | **PARTIAL**, improved | ETCS quality of service is now current; roaming detail and national practice are missing |
| 2 Radio and physical layer, theory | **COMPLETE** for the theory requested, with known gaps | One planning conclusion was corrected; performance above 250 km/h remains open |
| 3 Logical channels | **COMPLETE** for the theory in the roadmap, **awaiting review** | All six questions answered; three disagreements between baseline documents remain |
| Protocol decoder (S7) | **PARTIAL** | ETCS versions 1.0 to 3.0 decoded and checked against published sequences, unevenly by version; no published octets were found; call signalling and other codecs are missing ([report](docs/protocol-decoder/validation-report.md)) |
| 4 to 11 | **NOT STARTED** | Phase 4 needs approval |

"Complete" refers to the acceptance criteria below. It does not mean that every statement is free of errors: the [second review](docs/00-foundation/independent-review-2.md) still found about one wrong or misleading statement in fourteen.

## Acceptance criteria

### Phase 0

| Criterion | Result |
|---|---|
| Governing documents and versions identified | Met |
| Machine-readable catalogue with review level per document | Met: 222 entries (78 reviewed in part, 126 retrieved, 18 not obtained) |
| All applicable key documents obtained | **Not met**: UIC O-8350, O-8300, O-8664. SUBSET-093 v4.0.0, O-2475 v4.0.0 and O-2875 were obtained |
| Change requests applied to the baseline text | **Partly met**: classified for 03.68, 04.18 and the group receive part of 03.22 ([page](docs/00-foundation/change-request-applicability.md)); other documents open (RQ-F-07) |
| Source quality and disagreements recorded | Met |
| Findings of other sessions checked before use | Met for 26 statements; 276 are unchecked and not used ([report](docs/00-foundation/cross-session-reconciliation.md)) |

### Phase 1

| Criterion | Result |
|---|---|
| Role and origin of every requested element | Met |
| Voice, data, dispatching and addressing architecture | Met at concept level |
| Redundancy | Met for the core; radio redundancy is a national matter and only named |
| Interoperability and roaming | **Partly met**: requirements only, interface documents missing |
| ETCS quality of service in the current version | Met, from SUBSET-093 v4.0.0. The document is informative in law |
| Comparison of five systems | Met; entries marked † are general knowledge |
| Migration from analogue radio | **Partly met**: no source reviewed describes it |

### Phase 2

| Criterion | Result |
|---|---|
| All requested theory topics with equations, units and assumptions | Met |
| Derived values reproduced by tests | Met; the encoders and the Rice channel only since the second review |
| Inherited and railway-specific parts separated | Met |
| Railway environments | Met with a limit: no propagation model for tunnels was found (RQ-2-07) |
| Simulation proposals with fictional parameters | Met |

Remaining gaps, most important first:

1. **RQ-2-01:** no document specifies reception at 900 MHz between 250 and 500 km/h. The UIC network test specification leaves it to the mobile.
2. **RQ-2-09:** which shadow margin gives 95 % in *every* 100 m. The usual formula does not.
3. **RQ-2-03:** field data that relate handovers to late movement authorities.
4. **RQ-2-07:** a propagation model for tunnels.
5. **RQ-2-05, -06:** origin of the ETCS coverage increments; residual interference beside 5G.

### Phase 3

Criteria from the [roadmap](ROADMAP.md) and the question list.

| Criterion | Result |
|---|---|
| Table of channels with purpose, direction and mapping | Met, with clause per channel ([catalogue](docs/03-logical-channels/01-channel-catalogue.md)) |
| All permitted combinations | Met: 24, compared with counts made by hand |
| Every service step by step | Met for telephony, talker, listener, dispatcher, circuit data and packet data. Failure cases are left to Phase 5 |
| Railway-specific parts marked | Met: generic, railway, optional, release-dependent and disputed parts are separated ([classification](docs/03-logical-channels/06-classification.md)) |
| NCH statements compared with the change request list | Met for 03.68, 04.18, 03.22. Cover sheets were read for all changes, the full changed text only for some |
| Agreement between baseline documents | **Open**: DISC-24, DISC-29, DISC-30 |
| Practice in real networks | **Unknown**: no operator document available |

Not claimed in any phase: measurement, tests on equipment, or complete coverage of the standards.

## Evidence at a glance

106 requirements, 98 change request records, 48 recorded disagreements, 54 logged corrections, 69 questions. "Verified" means verified against the text of a document. See the [critical review](docs/00-foundation/critical-review.md) for the conclusions most likely to change.

## Next

Phase 4 starts only after this phase has been reviewed. Recommended steps are in the [roadmap](ROADMAP.md).
