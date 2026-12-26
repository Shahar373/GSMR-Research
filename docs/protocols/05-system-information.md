# System Information: what it says and what it cannot say

This is an architecture study made from published standards. It contains no observations and no procedure for examining a network.

## Purpose

System information tells mobiles **how to use this cell**. It answers questions such as: which network and location area is this,
which neighbours should be measured, how is the control channel organised, how may I request access, what options does the cell
support (PDA-SI-002)?

It does not say who operates the network, for what purpose, or which railway rules apply.

## Information categories

| Category | Why a mobile needs it |
|---|---|
| Identity of cell, location area and network | Choose a network, detect a change of area |
| Neighbour cell descriptions | Measure alternatives |
| Control channel structure | Know when to listen |
| Random access control | Know whether and how to request access |
| Options supported in the cell | Use optional features |
| Length of the original part of the message | Separate the oldest content from later extensions |

## Versioning and extension

System information has been extended for decades without breaking old mobiles. Several mechanisms work together:

| Mechanism | How it works | Consequence for interpretation |
|---|---|---|
| New message types | Old mobiles ignore types they do not know | A tool from an earlier release may not show them |
| Conditional messages | Some types are sent if and only if another message says so (PDA-SI-001) | Read the indicating message first |
| Rest octets | Unused bits at the end of a message were later given meaning | Old descriptions call them padding |
| Optional fields | One bit says whether a field follows | "Not present" is a legitimate value |
| Release bit | The Control Channel Description carries an MSC Release bit (PDA-SI-006) | See below |

```mermaid
flowchart LR
    SI1["SI 1<br/>optional NCH position"] -.-> N["NCH in this cell"]
    SI3["SI 3 and others<br/>indicators"] -.-> S13["SI 13: packet parameters"]
    SI3 -.-> S2["SI 2 variants"]
    N -.-> G["Group call"]
    G -.-> S10["SI 10 on the group channel"]
```

SI 13 shows the clean case: it is broadcast if GPRS is supported in the cell and not otherwise (PDA-SI-003).

## Generic or railway-specific?

| Element | Defined in | Generic GSM? | Railway profile |
|---|---|---|---|
| Network and area identity | TS 44.018 | Yes | Values assigned like any other |
| NCH position in SI 1 | TS 44.018 (PDA-SI-004) | Yes, optional | Used for VGCS |
| SI 10 | TS 44.018, only for VGCS/VBS listeners (PDA-SI-005) | Yes, optional | Required by TS 103 169 for interoperability |
| SI 10bis | TS 44.018 Rel-19 (PDA-SI-008) | Yes, optional | Not in the Rel-4 text checked |
| MSC Release bit | TS 44.018 | Yes | Setting rule in EIRENE (PDA-SI-007) |
| GPRS indicators, SI 13 | TS 44.018 | Yes | Used for ETCS packet mode |
| A field that says "railway network" | None found | – | None found (PDA-SI-010, not a complete review) |

## Ambiguities worth knowing

1. **The MSC Release bit is not simply the MSC release.** EIRENE ties it to a combination: Release 99 capability *and* the Immediate
   Setup 2 feature (PDA-SI-007). A modern core without that feature shows 0.
2. **"UIC" in TS 44.018 means uplink identity code** (PDA-SI-009). It has nothing to do with the International Union of Railways.
3. **Frequency band.** Outside European interoperability, EIRENE lets railways use other GSM bands (PDA-SI-014). The band is part of
   the European profile, not of the definition of the system.
4. **The classmark value 0** covers both "not capable" and "not wanted" (PDA-L3-015).

## The central question

> *Support for ASCI-compatible services was not sufficient to establish that a system was definitively GSM-R.*

This study reached the same conclusion independently, from standards text only: **SUPPORTED as a statement about inference**
(PDA-SI-011). The argument has four steps.

1. The notification channel, its position field, group and broadcast call control, and eMLPP are all defined in generic 3GPP
   specifications (PDA-LCH-007, PDA-SI-004, PDA-L3-003, PDA-ASC-003).
2. Their support is optional for any network and any mobile (PDA-L3-001, PDA-L3-002). A public, military, industrial or test
   network may implement them and conform fully to the standard.
3. The generic service descriptions name railways only as an example (PDA-ASC-001, PDA-ASC-002).
4. What makes a system GSM-R is conformance to the railway profile (PDA-ARC-006). Its most railway-specific parts, such as
   functional addressing, sit in network nodes and subscriber data, not in broadcast information (PDA-NUM-009).

So ASCI support is **compatible with** GSM-R, but does not **discriminate** between GSM-R and an ASCI-capable GSM network.

### The converse also fails

Absence of an ASCI indication does not rule out GSM-R (PDA-SI-012). The standards themselves supply a counter-example: ETCS data
radios are prohibited from having VGCS/VBS capability (PDA-ETC-005) and must say so in their classmark (PDA-ETC-011). A device that
is as railway-specific as possible looks, on this point, like an ordinary phone.

### Theoretical examples

All systems are invented.

| System | ASCI indicated? | GSM-R by definition? | Lesson |
|---|---|---|---|
| *Lakeside Harbour*: private GSM network with group calls for cranes | Yes | No | False positive if ASCI is treated as proof |
| *Northern Line*: railway network, group calls switched off in one cell during works | No | Yes | False negative if absence is treated as proof |
| *Test Bench 7*: laboratory network with a railway configuration copied into it | Yes | Undetermined | Configuration resembles the profile; conformance is unknown |
| *Data Radio 12*: ETCS data radio | No | Is railway equipment | Capability deliberately absent |

### False-positive risks

| Risk | Example |
|---|---|
| Generic feature read as railway feature | NCH, eMLPP, group call protocol |
| Shared vocabulary | "UIC", "emergency call", "priority call" |
| Shared spectrum | A band allocated to railways in one region only |
| Copying | A test system configured from a railway template |
| Tool interpretation | A decoder that labels a field "GSM-R" because its author met it there |

What remains unknown is recorded as unknown: whether public networks indicate ASCI in practice was not tested (PDA-SI-013).

The [evidence framework](06-evidence-framework.md) turns this argument into general rules.
