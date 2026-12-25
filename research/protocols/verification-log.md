# Verification log

Checks run on 2026-12-25. Each row states what ran and what came back.

## Register and sources

| Check | Result |
|---|---|
| `pda_evidence.py validate` | 202 statements, 187 sources, 0 problems |
| `pda_evidence.py citations` against local texts | 206 citations, all found in the stated clause |
| Independent check with the `jsonschema` library | Register accepted |
| `pda_evidence.py render --check` | Generated views are current |
| `pda_evidence.py docs` | Every cited ID exists, every link resolves, every entry is cited |
| Anchor phrases from Rel-4 or Rel-19 texts searched in R98 or R99 editions | 81 same wording, 6 different, 4 without an older edition ([details](release-applicability.md)) |

The citation check needs local copies of the standards. They are copyrighted and not in the repository, so it cannot run from a fresh
clone. The comparison with older editions was made with a one-off script that is not in the repository.

## Laboratory and tools

| Check | Result |
|---|---|
| `python3 -m pytest tests/protocols`, Python 3.13.18 | 91 passed |
| Same, Python 3.11.18 and 3.12.3 without `jsonschema` | 90 passed, 1 skipped |
| `mypy --strict`, `ruff` | No findings |
| All 22 Mermaid diagrams rendered with Mermaid 11 | No errors |

These results concern the software and the method. They are not evidence about any real network or protocol.

## Integration trial

Merged in a scratch clone with `research/phase-0-2-foundation` at commit `e7f3686`, using `--allow-unrelated-histories`. Nothing was
changed on that branch.

| Check | Result |
|---|---|
| Merge | No conflicts; no path exists in both branches |
| All tests of both sessions together | 118 passed, 1 failed |
| The failing test, on their branch alone | Fails there too: it reports links to `RESEARCH_STATUS.md` and `critical-review.md`, which that session had not added yet |
| Their link checker on the S3 documents | No findings |

A third branch, `research/israel-railways-funkwerk`, also has no path in common with S3 and no common history. It was not read.

At this point the remote had no `main` branch, and no other branch shares history with this one. GitHub needs a base branch with common
history, so a pull request was not possible from this branch as it stands.

## Corrections made during verification

Listed because they show which kinds of mistake the checks can and cannot find.

| Mistake | Found by |
|---|---|
| Several catalogue titles did not match the cover pages | Reading the cover pages |
| TS 100 936 was listed as GSM 04.03; it is GSM 04.04 | Comparison with older editions |
| Some statements said more than their clause, for example about the MSC Release bit | Second reading |
| The emergency call diagram let late entrants skip the warning | Reading FRS 13.2.2.7 |
| TS 103 765 and TS 103 792 were recorded as not obtainable | Work of another session, then a new search |
| "No transition procedure from GSM-R to FRMCS" was wrong: TS 103 765-3 has one | Reading the document before publishing the claim |
| TLS was drawn as a general part of the ETCS chain; it belongs to the FRMCS branch | Reading Annex A of SUBSET-146 |

Automatic checks found few of these. They confirm that a phrase stands in a clause, and cannot see a wrong conclusion.
