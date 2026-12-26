# Reconciliation with the foundation

Compared with `research/phase-0-2-foundation` at commit `a29468d`. Nothing on that branch or in its files was changed. Everything
below is a proposal to its owner.

**Main result.** SUBSET-093 v4.0.0 is public. The foundation lists it as not obtained and uses v2.3.0. The newer edition confirms
some of the older figures, replaces others, and removes the one behind the conclusion about 2 km cells at 350 km/h.

## 1. Source reference: SUBSET-093 v4.0.0

| Field | Value |
|---|---|
| Publisher | UNISIG ("developed and released by UNISIG"); distributed by the European Union Agency for Railways (ERA) |
| Title | ERTMS/ETCS GSM-R Bearer Service Requirements |
| Edition | Issue 4.0.0 |
| Date | 4 March 2022 (cover page) |
| URL, copy used | <https://www.era.europa.eu/system/files/2022-11/index37_reserved_document_informative_specifications.pdf> |
| URL, current ERA list | <https://www.era.europa.eu/sites/default/files/2026-01/index37_subset-093_v400.pdf> |
| SHA-256, both copies | `42af978a30b9bfb50816d3e1d72a940e8143c43e425a03c738601ffebcc6b61b` |
| Size | 943,320 bytes, 49 pages; PDF page and printed page agree |
| Retrieved | 2026-12-25, both addresses, no login |
| Identifiers | Foundation `SUBSET-093-V4`; S3 `UNISIG-SUBSET-093-4.0.0` |

To repeat the check:

```bash
curl -L -o subset-093.pdf https://www.era.europa.eu/sites/default/files/2026-01/index37_subset-093_v400.pdf
```

```bash
sha256sum subset-093.pdf
```

### Status: two different questions

| Question | Answer | Evidence |
|---|---|---|
| Regulatory status | **Informative.** ERA lists it as index 37 of the application guide, not in the mandatory Appendix A. In Appendix A, 037 stands for other documents | PDA-REL-014 |
| Language of the document | Requirements with "shall" in chapters 5 to 7. Chapter 8 says that it defines no mandatory requirement for interoperability (8.1.1.1). Annexes A to E are headed informative | Pages 11 to 23 |
| Is it binding by reference? | **Open.** SUBSET-037-1 v4.0.0, a mandatory document, leaves the network requirements to it. EIRENE SRS 16.3.1 mentions it under category I | PDA-REL-015 |

### Clauses and pages

| Topic | Clause | Page | Content |
|---|---|---|---|
| Bearer, circuit mode | 6.2.1.1 | 13 | BS25 transparent "shall be used" (PDA-DAT-017) |
| Packet mode on the network side | 5.2.1.2 | 11 | Optional (PDA-DAT-013) |
| Establishment delay | 6.6.1.3 | 15 | ≤ 10 s, 99 % (PDA-DAT-010) |
| Establishment error ratio | 6.6.2 | 16 | "Intentionally deleted" (PDA-DAT-024) |
| Connection loss rate | 6.6.3.2 | 16 | ≤ 10⁻² per hour (PDA-DAT-011) |
| Transfer delay | 6.6.4.2 | 16 | **28 octets**, ≤ 0.5 s, 99 % (PDA-DAT-012) |
| Movement authority violation rate | 6.6.5.1 to 6.6.5.4 | 16, 17 | ≤ 10⁻² per hour; 250 octets every 20 s, late after 12 s (PDA-DAT-015) |
| Registration delay | 6.6.6.2 | 17 | ≤ 35 s, 99 % (PDA-DAT-016) |
| Summary, circuit mode | 6.6.7.1, Table 1 | 17 | **30 octets** (PDA-DAT-012) |
| Packet mode: setup, attach, context, name lookup | 6.7.2.3, 6.7.3.3, 6.7.4.3, 6.7.6.3 | 18 to 20 | ≤ 35, 5, 3 and 3 s, 99 % (PDA-DAT-030) |
| Packet mode: transaction delay | 6.7.5.2 to 6.7.5.4 | 19, 20 | ≤ 2.6, 3.0 and 3.5 s for 100, 320 and 560 octets, 99 % (PDA-DAT-031) |
| Justification, circuit mode | Annex B, 10.1 to 10.7 | 25 to 28 | Informative |

Its measurement companion is UIC O-2475 v4.0.0, March 2022, 55 pages, index 5 of the same list:
<https://www.era.europa.eu/sites/default/files/2026-01/index5_o_2475_v400.pdf>, SHA-256
`e382dbaad140d9d1e5a402c8771fe16873a9b55e45e1c6465ada332a10ec56df`.

## 2. Reconciliation table

| Topic | Foundation | S3 | Exact sources | Result |
|---|---|---|---|---|
| **28 or 30 octets** | 30 bytes, from v2.3.0 (REQ-DAT-002) | Conflict inside v4.0.0 | SUBSET-093 v4.0.0, 6.6.4.2: 28; Table 1: 30. O-2475 v4.0.0, 3.4 and 3.5: test frame of 28; 1.3: data frame of 30. v2.3.0, 6.3.4.3 and O-2475 v3.0, 3.4.2: 30 | **Unresolved.** 28 is better supported for v4.0.0; see below |
| **Shunting mode** | MI, from SRS Table 2-4 | Conflict between two EIRENE documents | SRS 16.1.0, 2.5.1 and Table 2-4: MI. FRS 8.1.0, 2.5.2: "should", O. Cab radio, FRS 4.2.4 and SRS 4.3.4: MI in both | **Unresolved for the network** (PDA-RWY-004). **Agreed for the cab radio** (PDA-RWY-030) |
| **Transition between FRMCS and GSM-R** | Not specified in the architecture; RQ-7-06 open | Described in other documents | TS 103 764, 6.4.2: no procedure. TS 103 765-3, 7.1.4.1: GSM-R to FRMCS. FRMCS SRS 2.1.0: 10.1.4.2 (M), 10.1.5.1 (I) for train protection, 24.2.6.3 for voice | **Partly answered.** Whether voice and train protection move together stays open |
| **Release 99 or newer** | R99 is the baseline ([ADR-0003](../decisions/ADR-0003-release-baseline.md)); no requirement rests on a newer 3GPP text | R99 is the baseline too, but many citations point to Rel-4 or Rel-19 | 91 citations: 81 with the same wording in R98 or R99, 6 different, 4 without an older copy ([list](../../research/protocols/release-applicability.md)) | **Same principle, different practice.** For GSM-R claims, the foundation rule should win |
| **Two catalogues** | 192 entries | 196 entries | [Identifier map](../../research/protocols/source-id-map.md) | **Mapped.** 88 pairs are the same file. No label conflict was found among them |

### 28 or 30 octets

What the texts show:

1. The previous pair of documents used 30 throughout (PDA-DAT-019).
2. In the current pair, the clause and the test frame say 28 (PDA-DAT-012, PDA-DAT-020).
3. In the current pair, the summary table and the general definition of a frame still say 30.

Two explanations fit. The 30 may be a remainder of the older edition (PDA-DAT-021, hypothesis). Or it may mean another object: the
informative annex, 10.6.1.2, calculates with HDLC frames of 30 octets. Neither document gives an order of precedence or an erratum.

The practical difference is about 4.2 ms at 4.8 kbit/s, less than 1 % of the limit (PDA-DAT-022). **Suggested wording:** "a block of
28 octets (6.6.4.2; Table 1 says 30)".

### Shunting mode

The difference also exists in the previous editions, SRS 16.0.0 and FRS 8.0.0. The UIC cross reference table O-3001-5 repeats the
category of the SRS, so it is not a third opinion. ERA mandates only the MI requirements of both documents (PDA-REL-005), which makes
the category matter. No text that was read says which document prevails.

### Transition between FRMCS and GSM-R

| | GSM-R to FRMCS | FRMCS to GSM-R |
|---|---|---|
| Train protection | FRMCS SRS 2.1.0, 10.1.4.2 (M); steps in TS 103 765-3 (PDA-FRM-018, PDA-FRM-012) | An EDOR registers in GSM-R; the trigger is in SUBSET-026 (PDA-FRM-014) |
| Voice | Manual mode switch (PDA-FRM-016) | Manual mode switch; the call ends and functional numbers are registered again (PDA-FRM-015) |

TS 103 765-3 assumes that all applications of a train use one system at a time (PDA-FRM-013). FRMCS SRS 2.1.0 says that the voice
switch is not synchronised with train protection (PDA-FRM-016). SRS 2.1.0 is not the edition in the ERA list, and it calls itself the
minimum set for validation (PDA-FRM-017). The foundation sentence about TS 103 764 is correct as written.

## 3. Interference, error-free periods and the 2 km cell

This is the change with the greatest effect on the foundation.

| | v2.3.0 | v4.0.0 |
|---|---|---|
| Interference period | < 0.8 s (95 %), < 1 s (99 %) | Not a requirement |
| Error-free period | > 20 s (95 %), > 7 s (99 %) | Not a requirement |
| Replaced by | | Movement authority violation rate ≤ 10⁻² per hour |
| Evidence | PDA-DAT-023 | PDA-DAT-024, PDA-DAT-015 |

Interference and recovery did not disappear completely. O-2475 v4.0.0 uses them as auxiliary parameters: a violation is assumed if a
second interference falls into a window of about 11 s and no recovery of about 7 s is found in it (PDA-DAT-025). The informative
annex of SUBSET-093 v4.0.0 has a matching calculation (PDA-DAT-026).

**Requirement and acceptance differ.** The requirement is derived from 99.995 % of movement authorities in time. For acceptance,
O-2475 recommends 99.9 %, set by ERA because field evidence was missing (PDA-DAT-033). A recalculation must say which one it uses.

The foundation concludes that 2 km cells at 350 km/h reach the limit, because handovers follow every 20.6 s and the error-free period
must exceed 20 s. With v4.0.0:

- the 20 s limit no longer exists;
- at that spacing, handovers alone do not cause a violation under the test method, if each interrupts for less than 1 s
  (PDA-DAT-027);
- the older annex itself works with 360 km/h, 2 km cells and a handover every 20 s (PDA-DAT-032), so the match with 20 s was not an
  independent finding.

This does **not** show that 2 km cells are good at 350 km/h. Ping-pong handovers, fades and interference between handovers are not in
the calculation. It shows that the old argument no longer supports the conclusion.

## 4. Foundation conclusions that may need revision

Order: greatest effect first. "Revise" means that a newer primary text differs. "Extend" means that the statement is right but
incomplete.

| # | Where | Now | Proposal | Reference |
|---|---|---|---|---|
| 1 | [Radio chapter 8](../02-rf-physical-layer/08-handover-and-mobility-performance.md), "Handover and the ETCS budget"; [technical report](../00-foundation/technical-report.md), "Cell size is a compromise"; [critical review](../00-foundation/critical-review.md), conclusion 5 | 2 km cells at 350 km/h sit at the edge of the requirement | **Revise.** Mark as valid for v2.3.0 only, or recalculate against the violation rate | SUBSET-093 v4.0.0, 6.6.5, 10.6; O-2475 v4.0.0, 3.5, 6.2; section 3 above |
| 2 | REQ-DAT-003, REQ-DAT-004 | Interference and error-free periods, `NORMATIVE` | **Revise.** Mark as withdrawn in v4.0.0, keep the IDs, add a new requirement for the violation rate | 6.6.5.4; Table 1 |
| 3 | [HYP-02](../../research/hypotheses/hypotheses.md) | Handovers determine the error-free period | **Revise the test quantity**: violation rate instead of error-free period | Same |
| 4 | REQ-DAT-005 | < 8.5 s (95 %), ≤ 10 s; failures below 1 % | **Revise.** Now ≤ 10 s (99 %). The error ratio is deleted, but a delay above 10 s counts as unsuccessful, so the 1 % survives in substance | 6.6.1.3, 6.6.2, 10.2.1.4 |
| 5 | REQ-DAT-002 | 30 bytes | **Revise**, and record the conflict | 6.6.4.2 and Table 1 |
| 6 | REQ-DAT-006 | Loss rate conditional on the error ratio | **Extend.** Same value; the condition is gone | 6.6.3.2 |
| 7 | [Architecture chapter 4](../01-architecture/04-data-and-etcs-architecture.md), quality table | Registration ≤ 30 s (95 %), ≤ 35 s (99 %). No packet-mode figures | **Revise and extend.** Only ≤ 35 s (99 %) remains; packet-mode figures exist | 6.6.6.2; 6.7 |
| 8 | DISC-07, RQ-7-01, REQ-DAT-001, finding 5 | 4.8 kbit/s against 4.8 and 9.6 | **Can be settled for the current editions.** v4.0.0 requires BS25 only, as SRS Table 2-2 does. The conflict remains true for v2.3.0 | 6.2.1.1; SRS 16.1.0, Table 2-2 |
| 9 | RQ-7-02, RQ-F-01, critical review conclusions 1 and 2, [inaccessible documents](../00-foundation/inaccessible-specs.md), [status](../../RESEARCH_STATUS.md), [roadmap](../../ROADMAP.md), both Hebrew summaries | v4.0.0 not obtained | **Revise.** Public; hash in section 1 | Section 1 |
| 10 | [Architecture chapter 3](../01-architecture/03-voice-services.md), table row on shunting mode | MI | **Extend.** Add the FRS category and a register entry | FRS 8.1.0, 2.5.2 |
| 11 | RQ-7-06, [migration chapter](../01-architecture/06-migration-and-frmcs.md), "On-board transition" | A real gap | **Extend.** A gap in TS 103 764, filled in part elsewhere | TS 103 765-3; FRMCS SRS 2.1.0 |
| 12 | Class `NORMATIVE` of REQ-DAT-002 to 006 | One label | **Extend.** Separate "shall" in the document from its informative regulatory status | PDA-REL-014, PDA-REL-015 |
| 13 | Radio chapters [6](../02-rf-physical-layer/06-channel-and-mobility.md) and [7](../02-rf-physical-layer/07-link-budget-and-interference.md) | Tunnels and gradients (6.3.1.4), 2 km example (Annex B) | **Keep, name the edition.** A word search did not find either in v4.0.0, which refers to EIRENE FRS for 500 km/h | v4.0.0, 6.5.1.5 |

Not affected: the statement that safety is end to end, the structure of EuroRadio, the reasoning about the transparent bearer, and
all radio conclusions that do not use a quality limit.

### Documents listed as missing that are public

| Foundation ID | Address | SHA-256 | Read by S3 |
|---|---|---|---|
| `SUBSET-093-V4` | Section 1 | Section 1 | Chapters 3, 5 to 11; annexes D and E in part |
| `UIC-O-2475-V4` | Section 1 | Section 1 | 1.3, 3.4, 3.5, 4.3, 6.2, 6.4.2 |
| `UIC-O-2875`, v2.0.0 | <https://www.era.europa.eu/system/files/2022-11/index058_-_o-2875_v200.pdf> | `21ef456cf21669683c23d4d74768acf10298b0f31ff37ac0881ff235a78f62e9` | **Cover page only.** May answer RQ-1-05 |
| `EEIG-04E117` | Not searched for. Extracts are in annex D of SUBSET-093 v4.0.0 | – | Extracts in part |

## 5. Identifier map

[source-id-map.md](../../research/protocols/source-id-map.md) is generated from both catalogues, which are only read. No identifier
was renumbered.

| Relation | May a citation move from one ID to the other? |
|---|---|
| `SAME_FILE` | Yes, the hash is identical |
| `SAME_EDITION` | Yes, after the missing hash is recorded |
| `SAME_DOCUMENT` | Only after the edition is settled |
| `OTHER_EDITION`, `RENUMBERED` | No. Read the clause in the target edition first |

Main differences between the catalogues: the foundation covers spectrum, radio performance, comparison systems and literature. S3
covers ITU-T signalling, UIC test specifications, more ETCS subsets, and several releases of each 3GPP text. The foundation has one ID
per document in most cases; S3 puts the edition into the ID.

## 6. Uncertainty that remains

| Question | Why it is not decided here | What would settle it |
|---|---|---|
| 28 or 30 octets | Both current documents contain both numbers | UNISIG or UIC clarification |
| Shunting mode in the network | Two EIRENE documents, no rule of precedence found | UIC erratum |
| Is SUBSET-093 binding? | Informative list, but referenced from a mandatory document | The legal text and the application guide; only ERA web pages were read |
| 8.5 s in SUBSET-037-1 | Its annex E takes 8.5 s for call establishment "from Subset-093", which now says 10 s (PDA-DAT-029). The recommended T_NVCONTACT of 38.5 s (PDA-DAT-028) equals the sum in that annex. Whether it was derived there is not stated | UNISIG |
| Do voice and train protection move together? | TS 103 765-3 and FRMCS SRS 2.1.0 differ | The V3 documents |
| Which violation rate disturbs operation? | O-2475 v4.0.0 says that the evidence is missing (PDA-DAT-033) | Measurements by operators |
| Do real networks meet the limits? | Not examined, and outside this project | Published campaigns |

## 7. For an independent reviewer

**What to review.** This document, the 17 new entries (PDA-DAT-019 to 033, PDA-REL-014 and 015), the changed entry PDA-DAT-012, and
the identifier map. S3 wrote and checked them itself; nobody else has.

**Where an error would matter most, in this order:**

1. Section 3. Is the reading of O-2475 v4.0.0, 3.5 correct, above all "more than one interference" and "recovery not respected"? Is
   it fair to assume one interruption below 1 s for each handover?
2. The claim that clause 6.6 of v4.0.0 has no other interference limit. Read pages 14 to 17 and 24 to 28.
3. Row 4 of section 4: does the 1 % survive in substance?
4. Section 1: is "informative" the right regulatory status? Compare the ERA list, SUBSET-037-1, 5.1.1.1, and the legal text.
5. Shunting mode: read FRS 2.5.2 and SRS Table 2-4 side by side.

**How to repeat the checks.** The addresses and hashes are in the [source catalogue](../../research/protocols/source-catalog.md). The
citation check needs the texts, see the [evidence model](../../requirements/protocols/README.md).

```bash
python3 tools/protocols/pda_evidence.py validate
```

```bash
python3 tools/protocols/source_id_map.py check
```

```bash
python3 -m pytest -q
```

**What the checks do not show.** They confirm that a phrase stands in a clause. They cannot confirm that the conclusion is right.
