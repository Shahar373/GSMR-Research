# Research status

As of 2026-12-25. Assessments: COMPLETE, PARTIAL, BLOCKED, NOT STARTED.

| Phase | Assessment | In one sentence |
|---|---|---|
| 0 Foundation | **PARTIAL** | The document structure is clear, but key documents are missing |
| 1 Architecture | **PARTIAL** | All topics are covered at requirement level; roaming detail and current ETCS QoS are missing |
| 2 Radio and physical layer, theory | **COMPLETE** for the theory requested, with open questions | Physical layer verified against the baseline; high-speed performance remains open |
| Protocol decoder (S7) | **PARTIAL** | ETCS versions 1.0 to 3.0 decoded and checked against published sequences, unevenly by version; no published octets were found; call signalling and other codecs are missing ([report](docs/protocol-decoder/validation-report.md)) |
| 3 to 11 | **NOT STARTED** | Questions and acceptance criteria are ready |

## Acceptance criteria

### Phase 0

| Criterion | Result |
|---|---|
| Governing documents and versions identified | Met |
| Machine-readable catalogue with review level per document | Met: 192 entries at the end of Phase 0 (54 reviewed in part, 117 retrieved, 21 not obtained); 207 with those of session S7 |
| All applicable key documents obtained | **Not met**: SUBSET-093 v4.0.0, UIC O-8350, O-8300, O-8664, O-2875 |
| Change requests applied to the baseline text | **Not met**: listed, not applied (RQ-F-02) |
| Source quality and disagreements recorded | Met |

### Phase 1

| Criterion | Result |
|---|---|
| Role and origin of every requested element | Met |
| Voice, data, dispatching and addressing architecture | Met at concept level |
| Redundancy | Met for the core; radio redundancy is a national matter and only named |
| Interoperability and roaming | **Partly met**: requirements only, interface documents missing |
| ETCS quality of service in the current version | **Not met** |
| Comparison of five systems | Met; entries marked † are general knowledge |
| Migration from analogue radio | **Partly met**: no source reviewed describes it |

### Phase 2

| Criterion | Result |
|---|---|
| All requested theory topics with equations, units and assumptions | Met |
| Derived values reproduced by tests | Met for the models; short examples inside the text were recalculated in the review |
| Inherited and railway-specific parts separated | Met |
| Railway environments | Met with a limit: no propagation model for tunnels was found (RQ-2-07) |
| Simulation proposals with fictional parameters | Met |

Not claimed in any phase: measurement, tests on equipment, or complete coverage of the standards.

## Evidence at a glance

81 requirements, of which three are marked as conflicting. "Verified" means verified against the text of a document. See the [critical review](docs/00-foundation/critical-review.md) for the conclusions most likely to change.

## Next

The [roadmap](ROADMAP.md) recommends obtaining the missing documents and building the change request table before Phase 3.
