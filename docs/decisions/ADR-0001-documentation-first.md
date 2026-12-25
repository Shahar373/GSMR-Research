# ADR-0001: Documentation and traceability before software

**Status:** accepted, 2026-12-25

**Context.** Earlier work in another project mixed protocol assumptions with code. Its conclusions could not be checked afterwards.

**Decision.** Statements are recorded with source, clause and evidence class before software depends on them. Requirements live in `standards/requirements.json`; the CSV is generated from it.

**Consequences.** Progress looks slower. Each number in a chapter can be traced to a clause or to a test.
