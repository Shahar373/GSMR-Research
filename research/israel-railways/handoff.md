# Handoff from Session S4

Branch: `integration/s4-israel-railways`, [draft pull request 1](https://github.com/Shahar373/GSMR-Research/pull/1) into `research/phase-0-2-foundation`. The original branch `research/israel-railways-funkwerk` is kept unchanged as a record of the first pass.

**The first-pass branch contains an error:** it says that tender 42246 does not mention Funkwerk. Use this branch instead.

## What the next session can rely on

- Nokia and Motorola Solutions supplied ISR's GSM-R network (ISR-E016) (ISR-E037).
- GSM-R carries ETCS data in Israel (ISR-E042), and ETCS Level 2 is in use on the Jerusalem line (ISR-E047).
- MMIC is a driver panel. It is documented for MESA 26 and earlier for MESA 23 (FW-E004) (FW-E005).
- ISR's public list of TRAXX spare parts contains a Funkwerk MMIC-1, a CR26 and a handset (ISR-E065) (ISR-E066) (ISR-E067) (FW-E023).
- An ETCS data radio has no panel (STD-E003).

## What must not be stated as fact

- "All ISR trains use MESA 26". It is `PROBABLE` for the TRAXX fleet only.
- "The panel in the owner's photograph is an MMIC". The image was not examined (FW-V007).
- "Funkwerk is a contractor of ISR". Its products are listed as spare parts; the seller and contract are unknown (ISR-E054).
- "ISR drivers talk over GSM-R today". Planned (ISR-E017), not confirmed.
- "ISR will move to FRMCS" or "to LTE-R".

## For the other sessions

| Session | Useful input | Please check |
|---|---|---|
| S1, standards | EIRENE clause references in evidence.json (STD-*) | Clause numbers and wording |
| S2, RF | Module classes and receiver standard, from public data sheets | Nothing here describes the Israeli radio environment |
| S3, protocols | Voice versus data split | Addressing descriptions |

## Integration notes

- Only the five owned directories were changed. The root documentation is untouched.
- The commits were replayed on top of `research/phase-0-2-foundation`, because the original branch has no common ancestor with it.
- Evidence prefixes `ISR-`, `FW-`, `OT-`, `STD-` and source prefix `S-` should stay unique across sessions.
- Do not add the owner's photograph, video or frames to this public repository.

## Recommended next steps

1. Receive the owner's photograph and apply the [visual identification guide](../../docs/israel-railways/visual-identification-guide.md) to both devices. Record text only.
2. With the owner's authorization, ask Funkwerk about the Israeli customer and about MMIC-1 against MMIC-3, and ask ISR for the documents of tender 11605.
3. Watch tender 42246 for amendments and an award.
4. Find the ISR annual report for 2020.
5. Recheck ISR reports and tenders in the first half of 2027.
