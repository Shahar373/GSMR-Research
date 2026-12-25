# Handoff from Session S4

Branch: `research/israel-railways-funkwerk`

## What the next session can rely on

- Nokia and Motorola Solutions supplied ISR's GSM-R network (ISR-E016) (ISR-E037).
- GSM-R carries ETCS data in Israel (ISR-E042), and ETCS Level 2 is in use on the Jerusalem line (ISR-E047).
- MMIC is a driver panel. It is documented for MESA 26 and earlier for MESA 23 (FW-E004) (FW-E005).
- An ETCS data radio has no panel (STD-E003).

## What must not be stated as fact

- "ISR uses MESA 26" or "ISR uses the MMIC".
- "Funkwerk is a contractor of ISR". Only a country listing exists (FW-E001).
- "ISR drivers talk over GSM-R today". Planned (ISR-E017), not confirmed.
- "ISR will move to FRMCS" or "to LTE-R".

## For the other sessions

| Session | Useful input | Please check |
|---|---|---|
| S1, standards | EIRENE clause references in evidence.json (STD-*) | Clause numbers and wording |
| S2, RF | Module classes and receiver standard, from public data sheets | Nothing here describes the Israeli radio environment |
| S3, protocols | Voice versus data split | Addressing descriptions |

## Integration notes

- Only the five owned directories were changed. The root README is untouched, because the repository was empty.
- **No pull request was opened.** The repository had no branch when this work started, and `main` still did not exist on 25 December 2026. By then another session had pushed `research/phase-0-2-foundation`, which became the default branch. GitHub reports no common ancestor between the two branches, so it cannot compare them or open a pull request.
- No file path exists in both branches, so a merge should not conflict. It needs `git merge --allow-unrelated-histories`, or these commits replayed on top of the chosen base. That is the owner's decision.
- Evidence prefixes `ISR-`, `FW-`, `STD-` and source prefix `S-` should stay unique across sessions.
- Do not add the owner's video or frames to this public repository.

## Recommended next steps

1. Get a cropped still image of the panel and run the decision steps in [06-visual-identification.md](../../docs/funkwerk/06-visual-identification.md).
2. Ask ISR for the public documents of tender 11605.
3. Ask Funkwerk what its Israel listing refers to.
4. Find the ISR annual reports for 2020 and 2022.
5. Recheck ISR reports and tenders in the first half of 2027.
