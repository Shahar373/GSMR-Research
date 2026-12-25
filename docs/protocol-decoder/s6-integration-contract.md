# Integration contract for the desktop application (S6)

Checked against branch `feature/desktop-analyzer-v0.1`, commit `93c111e`. The core has no dependency on Qt or on any package outside the standard library.

## What S6 receives

| Need | Interface |
|---|---|
| Decode octets | `railproto.etcs.decode(data, container, bit_length=…, system_version=…)` returns a `DecodeResult`. It raises only for wrong use, never for bad content |
| Load fixtures | `railproto.fixtures.load_file(path)`; metadata are in `Fixture.source`, `origin`, `authorisation`, `adapted` |
| Protocol tree | `railproto.inspector.Inspection(result)`: numbered nodes with parent and level |
| Field to bytes | `octets_of(node)`, `bits_of(node)` |
| Bytes to field | `node_for_bits(start, end)`, `nodes_in_octets(first, end)` |
| Validation | `result.verdict`, `result.issues`, `issues_of(node)`. Each issue has a code, severity, position, detail and clause |
| Texts | `Field.name` is the English term of the specification, `label` and `label_he` the explanations |
| Clause | `Field.clause`, with an identifier of `standards/catalog.json` |
| Replay | `railproto.records.timeline(fixtures, step_ms)`, `Record.to_json`, `Record.from_json` |
| JSON | `result.to_dict()` with `schema: railproto-result/1`. Read integers from `raw_bits`, since some have more than 53 bits |
| Capabilities | `decoder/railproto/capabilities.json` |
| Voice | `voice.numbering.parse`, `voice.calls.SCENARIOS` with `segments()`, `voice.audio`, `voice.report` |

The schema names change when a field is removed or changes its meaning. New keys may appear without a new name.

## Trial with the present widgets

`tools/decoder/s6_trial.py` puts decoded fixtures into `FieldTree`, `ByteView` and `ByteSelection` of S6, without changing them. `wire_view(result)` provides the attributes that these classes read.

| Measured | Result |
|---|---|
| Messages shown | 219 of 219: all committed fixtures |
| Selecting a field highlights its octets | 6,250 of 6,250 |
| Selecting these octets leads back to the same field | 5,430 of 6,250 |

The remaining 820 fields share their octets with a smaller or equal field. This cannot be solved with octet positions; see point 2 below.

![A published movement authority in the widgets of the desktop application](s6-trial.png)

The picture shows an official vector. It is a trial of the interface, not a feature of the desktop application.

## What S6 has to change

1. **Another kind of event.** `Event.decoded()` always calls the fictional DEMO format, and `check()` accepts only messages of the DEMO catalogue. ETCS records need their own type, for example with `raw` and `decoded()` returning `wire_view(record.decoded())`.
2. **Bit positions.** `ByteSelection` works with octets. Exact selection needs a bit range; `WireField.source` holds the original field with `bit_offset` and `bit_length`. The binary view can then mark single bits.
3. **Texts.** `FieldTree` looks up `field.<key>` in the language tables. ETCS names are not there. Use `source.name`, `source.label` and `source.label_he` instead. `Inspector` needs the same for issue codes and explanations.
4. **Storage.** The table `experiments` has `CHECK (synthetic = 1)`, and `events` has mandatory columns for channel and level that have no meaning here. Migrations are append-only, so add a new one. Proposed table, untested in S6:

```sql
CREATE TABLE protocol_records (
    experiment_id INTEGER NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    no INTEGER NOT NULL,
    t_ms INTEGER NOT NULL,
    direction TEXT NOT NULL,
    protocol TEXT NOT NULL,
    container TEXT NOT NULL,
    system_version TEXT NOT NULL,
    bit_length INTEGER NOT NULL,
    raw BLOB NOT NULL,
    fixture_id TEXT NOT NULL,
    origin TEXT NOT NULL,
    source TEXT NOT NULL,
    PRIMARY KEY (experiment_id, no)
) WITHOUT ROWID;
```

   A published vector is not synthetic in the sense of S6. Whether `synthetic` gets a second value or the new table carries the origin alone is a decision for S6 and the owner.

5. **Store octets, not results.** A record has no decoded values. Decode again when it is shown. Then an old database cannot disagree with a corrected decoder.

## What S6 must show

- The origin of each message (`OFFICIAL_VECTOR`, `PUBLISHED_EXAMPLE`, `LAB_GENERATED`) next to it, and DEMO events clearly apart from decoded ETCS data.
- `UNSUPPORTED` as its own state, neither accepted nor rejected.
- No wording that suggests reception. Suggested text: "Decoded from a fixture. Not received, not authenticated."

## Performance

The decoder takes well under a millisecond to a few milliseconds per message in this environment. Decoding on selection is enough; a list view should read titles once.
