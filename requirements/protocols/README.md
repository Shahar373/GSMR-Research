# Evidence model

| File | Purpose |
|---|---|
| [evidence.schema.json](evidence.schema.json) | Structure of an entry |
| [evidence.json](evidence.json) | The register itself (source of truth) |
| [evidence-register.md](evidence-register.md) | Generated table view |

## Fields

| Requested field | Key |
|---|---|
| Unique identifier | `id` (`PDA-<topic>-<number>`) |
| Description | `description` |
| Protocol family | `protocol_family` |
| Source, specification version, verified section | `sources[]`: `source_id`, `specification_version`, `section`, `section_verified`, `anchor`, `stance` |
| Confidence | `confidence` |
| Evidence classification | `classification` |
| Applicable release | `applicable_release` |
| Assumptions | `assumptions` |
| Validation status | `validation.status`, with `method` and an optional `note` |
| Remaining questions | `remaining_questions` |

Three fields were added: `statement_type` (requirement, fact, explanation, inference or rule), `subject_level` (what kind of claim
it is, see the [evidence framework](../../docs/protocols/06-evidence-framework.md)) and `derived_from`.

`applicable_release` names the releases in which the text **was checked**. It does not say the statement is false elsewhere.
`railway profile` means the GSM-R documents (EN 301 515, EIRENE, UNISIG), which do not map to one 3GPP release.

## Rules the validator enforces

- `VERIFIED_PRIMARY` needs a primary source whose text was held, a clause number and an anchor phrase of at least 20 characters.
- `DERIVED` names its premises, cannot be circular and cannot be more confident than its weakest premise.
- `CONFLICTING_SOURCES` cites both sides and is never `SUPPORTED`.
- `UNKNOWN` and `HYPOTHESIS` state what is open and never carry a settled verdict.
- `NOT_SUPPORTED` needs contrary evidence. Missing evidence is `NOT_ESTABLISHED`.
- Statements about operational behaviour are `NOT_TESTED` or `NOT_ESTABLISHED`, because nothing operational was observed.
- Synthetic tests can support only statements about method.

## Commands

```bash
python3 tools/protocols/pda_evidence.py validate
```

```bash
python3 tools/protocols/pda_evidence.py render
```

The citation check needs local copies of the standards, which are copyrighted and not stored here. Download the PDFs from the URLs
in the catalogue, compare the hashes, and convert each with `pdftotext -layout` to `<corpus_key>.txt`:

```bash
python3 tools/protocols/pda_evidence.py citations --corpus /path/to/texts
```
