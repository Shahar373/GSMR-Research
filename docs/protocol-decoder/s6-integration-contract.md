# Integration contract for the desktop application (S6)

Checked against branch `feature/desktop-analyzer-v0.1`, commit `e952885` of 2026-12-25. No file of S6 was changed. The decoder needs nothing but the standard library and knows nothing about Qt.

**Version of this contract: 2.** `tests/decoder/test_desktop_contract.py` fails if it is broken.

## One object with everything

`railproto.inspector.document(fixture)` returns a JSON object with schema `railproto-inspection/1`. A user interface needs nothing else to show a message.

| Key | Content |
|---|---|
| `notice` | "Decoded from a fixture. Not received, not authenticated." Show it |
| `provenance` | `id`, `origin`, `authorisation`, `source` (document, edition, file, step), `adapted` (what was changed), `note`, `classification` (for messages of the difference register) |
| `protocol`, `container`, `title` | `ETCS`; `BALISE`, `LOOP` or `RADIO`; a title in English |
| `version` | `system`: version of the message, such as `2.1`. `specification`: catalogue ID of the text that was applied. `supported`: true or false |
| `verdict` | `ACCEPTED`, `REJECTED` or `UNSUPPORTED` |
| `severity` | `OK`, `WARNING` or `ERROR`, the words of the desktop application |
| `hex`, `bit_length` | The octets, and how many bits of them belong to the message |
| `nodes` | The protocol tree in depth-first order |
| `issues` | Findings: `code`, `severity`, `bit_offset`, `bit_length`, `detail`, `clause`, `node` |

Each entry of `nodes`:

| Key | Content |
|---|---|
| `id`, `parent`, `level` | Position in the tree; `parent` is null at the top |
| `name`, `kind` | Term of the specification; message, header, packet, iteration, variable, padding, filler, opaque or unparsed |
| `state` | `OK`, `INVALID`, `UNSUPPORTED` (no public definition), `NOT_EVALUATED` (not read) |
| `index` | Which repetition, outermost first: `[1, 2]` is the second entry in the first group |
| `bit_offset`, `bit_length` | Exact position. Bit 0 is the most significant bit of octet 0 |
| `en`, `he` | Description in English and in Hebrew |
| `clause` | Reference such as `SUBSET-026-V400, 7.5.1.158`; the ID stands in `standards/catalog.json` |
| `raw_bits` | Raw value as a string of 0 and 1. Leaves only. **Use it for large numbers**: some have 64 bits, more than JavaScript or a float can hold |
| `value`, `unit`, `meaning`, `display` | Interpreted value, its unit, the text of an enumeration, and a ready text. Leaves only |

Every bit of the message belongs to exactly one leaf. A name or key is not removed and does not change its meaning without a new schema name. New keys can appear.

## Selection in both directions

`Inspection(result)` offers the same nodes with these calls:

| Direction | Call |
|---|---|
| Field to bits | `bits_of(id)` |
| Field to octets | `octets_of(id)`, and `marks_of(id)` with a mask per octet for a binary view |
| Bits to field | `node_for_bits(start, end)`: the smallest node that contains all of them |
| Octets to fields | `nodes_in_octets(first, end)`: all leaves that touch them |
| Field to findings | `issues_of(id)` |

Octets alone are not enough. One octet often holds parts of several fields, so a click on an octet has no single answer. A click on a bit has one.

## Other interfaces

| Need | Interface |
|---|---|
| Decode octets | `railproto.etcs.decode(data, container, bit_length=…, system_version=…)`. Raises only for wrong use, never for bad content |
| Fixtures | `railproto.fixtures.load_file(path)` |
| Parser registry of S6 | `railproto.inspector.PARSERS` |
| Replay | `railproto.records.timeline`, `Record.to_json`, `Record.from_json`; schema `railproto-record/1` |
| Capabilities | `decoder/railproto/capabilities.json`, schema **`railproto-capabilities/2`**, new in this phase: one row per definition and system version, and separate statistics for official vectors and laboratory fixtures |
| Voice | `voice.numbering.parse`, `voice.uuie.decode`, `voice.calls.SCENARIOS`, `voice.audio`, `voice.report` |

## Versions

A radio message does not contain its system version. The application has to take it from the fixture and pass it on. A missing version must not be replaced by a guess: the same octets can mean something else in another version (DISC-49, DISC-50).

| Version | Result |
|---|---|
| 1.0, 1.1, 2.0 to 2.3, 3.0 | Decoded |
| 3.1 to 3.15 | Decoded as 3.0, with the warning `VERSION_NEWER` |
| All others | `UNSUPPORTED`; only the version field is shown |

## Automated tests

| Case | Example in the test |
|---|---|
| Fields that share one octet | Q_MEDIA, N_PIG, N_TOTAL and one bit of M_DUP |
| Fields that cross octets | NID_C, 10 bits from bit 25 |
| Messages and packets that are not aligned to octets | A packet that starts at bit 50 |
| Nested structures | A speed category inside a section inside a packet |
| Conditional fields | NC_CDDIFF or NC_DIFF, depending on Q_DIFF |
| Repeated fields | Two entries with the same names and different positions |
| Selection both ways | Every node of a sample of all fixtures, and every single bit in the examples |
| Keys, texts, clauses, provenance, states, large numbers | Every node of the same sample |

The positions in the first six were counted by hand from the published lengths.

## Trial with the present application

`tools/decoder/s6_trial.py` uses the unmodified `FieldTree`, `ByteView` and `ByteSelection`, and adds `PARSERS` to the registry of the application in memory.

| Measured | Result |
|---|---|
| Fixtures shown | 1,077 of 1,077 |
| The same through `Event.decoded()` and the registry | 1,077 of 1,077 |
| Selecting a field highlights its octets | 29,490 of 29,490 |
| Selecting these octets leads back to the same field | 25,546 of 29,490 |
| Selecting the exact bits leads back | 29,490 of 29,490 |
| Time to show one message | median 3.8 to 4.3 ms, P99 9.9 to 10.7 ms in two runs, without a screen |

![A published movement authority in the widgets of the desktop application](s6-trial.png)

The picture shows an official vector. It is a trial of the interface, not a feature of the desktop application.

## Ready in S6, and still to do

The branch has a registry for parsers (`core/parsers.py`) and a column `container` in the database. That covers part of the first contract. ADR-0006, which S6 was waiting for, is accepted.

1. **Register the parsers:** `PARSERS.update(railproto.inspector.PARSERS)`. The names are `ETCS-BALISE`, `ETCS-LOOP` and `ETCS-RADIO-2.1` and so on. A parser gets octets only, so the name carries the version. **Limit:** the registry has no bit length. Unused bits at the end of a telegram are then shown as data after its end. An additional argument would solve it.
2. **Own message catalogue:** `Event.check()` accepts only messages of the DEMO catalogue. ETCS events need another rule.
3. **Origin:** `EVENT_ORIGINS` knows `SIMULATED` and `LAB_GENERATED`. Published vectors are `OFFICIAL_VECTOR` or `PUBLISHED_EXAMPLE` and must not be stored as either. The two new values also have to be allowed by the CHECK rules of the tables, through a new migration.
4. **Bit positions:** `ByteSelection` works with octets. `WireField.source` holds the original field with bit offset and length; `marks_of` gives the masks for the binary view.
5. **Texts:** `FieldTree` looks up `field.<key>` in the language tables. Use `source.name`, `source.label` and `source.label_he`.
6. **Store octets, not results,** together with container, version and bit length. Then an old database cannot disagree with a corrected decoder.

## What S6 must show

- The origin of each message, and DEMO events clearly apart from decoded ETCS data.
- `UNSUPPORTED` as its own state, neither accepted nor rejected.
- The notice. No wording that suggests reception.
