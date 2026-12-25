# Verification log

Checks run on 2026-12-25. Each row states what ran and what came back.

The first part covers the integration branch. The [original run](#original-run-on-the-research-branch) is kept below it unchanged, with
one precision on `ruff`.

## Integration branch `integration/s3-protocol-data`

### Replay

The six commits of `research/protocol-data-architecture` (up to `8dd6a33`) were cherry-picked with `-x` onto
`research/phase-0-2-foundation` at `a29468d`. The original branch was not touched.

| Check after the replay, before any new change | Result |
|---|---|
| Conflicts | None |
| Files owned by S3, original and integrated | 44 and 44, all blobs identical |
| Patch, author name, author address and author date, commit by commit | 6 of 6 identical |
| Files outside the S3 directories that differ from the foundation | 0 |

| Original | Replayed |
|---|---|
| `7cac667` | `f0a17bc` |
| `24056a9` | `40e77d2` |
| `068cebd` | `c919476` |
| `5f72631` | `1b7d882` |
| `d7820a8` | `2dbe137` |
| `8dd6a33` | `cf24200` |

### Foundation baseline

| Foundation commit, on its own | Tests | Validator |
|---|---|---|
| `e7f3686` | 27 passed, 1 failed (missing link targets) | Not repeated |
| `a29468d` | 29 passed | No problems |

The failure seen in the earlier trial was fixed by that session itself. No test was changed, skipped or removed for the integration.

### Integrated branch after the source update

| Check | Result |
|---|---|
| All tests, Python 3.13.18 | 121 passed (29 foundation, 92 S3) |
| All tests, Python 3.11 and 3.12 | 120 passed, 1 skipped (`jsonschema` not installed) |
| `tools/validate_repo.py` | No problems |
| `simulations/run_all.py --check` | Results match |
| `pda_evidence.py validate` | 217 statements, 192 sources, 0 problems |
| `pda_evidence.py docs`, `render --check` | 0 problems |
| `pda_evidence.py citations` against local texts | 231 of 231 found in the stated clause |
| All 32 Mermaid diagrams of both sessions, Mermaid 11 | No errors |
| `mypy --strict` | No findings |
| `ruff check --line-length 125 --select E,F,I,UP,B,SIM` | No findings. With the default rules of ruff 0.16.9 there are 5 style findings, all older than this branch |

The tests ran in a fresh clone. The citation check needs local copies of the standards and cannot be repeated from the repository
alone.

# Reconciliation pass

Request: reconcile S3 with the foundation at `a29468d`. Result: [document 15](../../docs/protocols/15-foundation-reconciliation.md)
and the [identifier map](source-id-map.md). No foundation file was changed.

| Step | Result |
|---|---|
| SUBSET-093 v4.0.0 downloaded again from the two ERA addresses | Same SHA-256 as in the catalogue, text identical |
| SUBSET-093 v2.3.0 and O-2475 v3.0 downloaded | Same SHA-256 as in the foundation catalogue |
| O-2475 v4.0.0 obtained and read in part | Two ERA addresses, same SHA-256 |
| O-2875 v2.0.0 | Obtained, cover page only |
| Catalogue comparison | 88 pairs with the same hash; number and version agree in all of them |
| Second reading of the interference rule | The examples in annex 6.2 of O-2475 showed that one early repetition is not yet a violation. PDA-DAT-025 was made more precise |

| Check | Result |
|---|---|
| All tests, Python 3.13 | 140 passed (29 foundation, 111 S3) |
| All tests, Python 3.11 and 3.12 | 139 passed, 1 skipped (`jsonschema` not installed) |
| `tools/validate_repo.py`; `simulations/run_all.py --check` | No problems; results match |
| `pda_evidence.py validate` | 234 statements, 196 sources, 0 problems |
| `pda_evidence.py docs`, `render --check` | 0 problems |
| `pda_evidence.py citations` against local texts | 262 of 262 found in the stated clause |
| `source_id_map.py check` | Up to date |
| `mypy --strict`, `ruff` with the rule set named above | No findings in the new files |

This was checked by S3 only. The points for an independent reviewer are in section 7 of document 15.

# Original run on the research branch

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
| `mypy --strict`, `ruff` with the rule set named above | No findings |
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
| "A late message can be worse than a lost one" was given as the reason for the transparent bearer without a source | Review by the foundation session, then SUBSET-037-1 |
| "Only the associated subscription may deregister" left out forced deregistration | Reading E 12 T 6001 and SRS 11.3.9i |
| No procedure for FRMCS to GSM-R had been found; FRMCS SRS 2.1.0 has one | Reading the newer edition |
| E 12 T 6001 was catalogued as text held although no clause had been read | Preparing the holdings list |

Automatic checks found few of these. They confirm that a phrase stands in a clause, and cannot see a wrong conclusion.
