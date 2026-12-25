# Validation report

State of phase 2 of session S7. The baseline for comparison is commit `570adc4`, the end of phase 1.

## Three kinds of evidence, never added up

| Category | What it is | Amount | Result |
|---|---|---:|---|
| **A. Published rows** | Test sequences of the European Union Agency for Railways. They give every variable with length and value. The octets were assembled here from the rows | 60,144 messages in three editions | 59,707 reproduced completely |
| **B. Published octets** | Octets printed by a publisher, untouched | **None for ETCS messages of versions 1.0 to 3.0** | See below for what does exist |
| **C. Laboratory fixtures** | Made here from the text of the specification, by a program that does not use the decoder's definitions | 38 messages | All as expected |

Category A is strong evidence for structure: which field comes when, how long it is, when optional parts exist, how often groups repeat. If the decoder were wrong in any of these, it would lose the position. It is **not** independent evidence for the order of bits within the octets or for the meaning of values, because the octets were made here. Category C shows consistency only. The fictional DEMO messages of the desktop application are not evidence of any kind.

## A. Published rows

### Method

1. `official_vectors.py convert` joins the published values, each in its published length, to a bit string. This step knows nothing about packets or messages.
2. The decoder receives the octets, the container type and the declared system version, and nothing else.
3. The decoded leaves are compared with the rows: same names, lengths, values, order. Six variables were renamed between editions; the names are treated as equal and listed in `schema.SYNONYMS`.

### Result by edition of the sequences

| | 2.3.3 | 3.2.0 | 4.0.0 |
|---|---:|---:|---:|
| Files read | 93 documents | 741 databases | 3,190 documents |
| Messages decoded | 7,253 | 10,755 | 42,136 |
| Of these different from each other | 5,263 | 4,512 | 13,233 |
| **All published values equal** | **7,214** | **10,712** | **41,781** |
| Values in these | 140,660 | 205,907 | 826,468 |
| Refused, version or message not defined | 13 | 17 | 186 |
| In the [difference register](difference-register.md) | 26 | 27 | 169 |
| Not convertible, rows without a usable value | 104 | 128 | 0 |

In edition 3.2.0 one message is both refused and in the register. Edition 4.0.0 prints most sequences once per system version, so its number of messages overstates the variety; the line below it is the better measure. Edition 3.2.0 has 34 more databases that are encrypted. They were not opened.

### Result by system version

Edition and system version are different things. The numbers of messages read, by the version that the message uses:

| Edition | 1.0 | 1.1 | 2.0 | 2.1 | 2.2 | 2.3 | 3.0 | 3.1 and 3.2 | Not defined |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2.3.3 | 7,228 | – | 13 | – | – | – | – | – | 12 |
| 3.2.0 | 116 | 19 | 96 | 10,508 | – | – | – | 2 | 14 |
| 4.0.0 | 776 | 143 | 502 | 12,803 | 12,956 | 8 | 14,769 | 4 | 175 |

Coverage by container, message, packet, variable, condition and nested group stands in the [capability matrix](capability-matrix.md), with separate tables for official vectors and laboratory fixtures.

### The definitions that depended on laboratory fixtures

At the end of phase 1 there were 19 for version 2.1. Four are now complete in official vectors: packets 5, 46, 63 and 67 to the train. For the other 15, no published message contains these variables:

| Packet | Not in any official vector of version 2.1 |
|---|---|
| 3 | Speed dependent braking factors and their second set (8 variables) |
| 27 | Speed categories in the repeated part (4) |
| 51, 52, 70 | The repeated part (6 each) |
| 13, 79 | Country in both places (2 each) |
| 49, 90, 136 | Country (1 each) |
| 72, 76 | National system in the text condition (1 each) |
| 1 to the trackside | Train length without integrity confirmation (1) |
| 44 to the train | National content (1); not standardised |
| 44 to the trackside | The whole packet (4) |

All of them, apart from the content of packet 44, are decoded in laboratory fixtures and were compared with the published tables. The committed excerpts cover the same variables and outcomes as the complete collections.

## B. Published octets

| Source | What it contains | Use |
|---|---|---|
| [SUBSET-085-V400, Annex A2] | 18 balise telegrams as octets of user data, but with M_VERSION 0.0 and an older layout | All 18 are refused as unsupported, which is right. One is a regression test. They say nothing about versions 1.0 to 3.0 |
| [SUBSET-094-V400, 8.3.4.2] | One interface message of the test facility | Its octets agree with its table and confirm that the most significant bit comes first. It is not an ETCS message. In v3.1.0 the example contradicted its table (DISC-46, DISC-56) |
| [SUBSET-103-V110, H.1.3.17] | A loop telegram, but only after channel coding | Not used. Removing the coding is outside [ADR-0006](../decisions/ADR-0006-offline-application-decoder.md) |
| [TS-102610, 5.3 and 6] | Element for functional numbers: four printed examples | All reproduced. This is voice, not ETCS |

A web search found no other published example with an explained content. Unexplained captures from networks were not looked for and would not be used.

**Independent coverage of ETCS messages by published octets is therefore zero.** What remains untested by an independent source is mainly the packing of bits into octets. It rests on the rule in the specification and on the example of SUBSET-094.

## Checks against the text

`check_srs.py` reads the tables of the specification and compares order and length of all fields with the definitions in the code.

| System version | Text | Result |
|---|---|---|
| 2.1 | v3.6.0, chapters 7 and 8 | No difference |
| 2.3, 3.0 | v4.0.0, chapters 6 to 8 | No difference |
| 2.0 | v3.6.0, chapters 6 to 8 | One: the list of packets to the trackside does not name packet 2. The decoder still reads it |
| 2.2 | v4.0.0, chapters 6 to 8 | Two, both effects of chapter 6: message 4 does not exist, message 150 has no Q_DESK. The program does not know these two rules |
| 1.0, 1.1 | v3.6.0, chapter 6 | Packet 70 has a value that only v2.3.0 defines. Packet 76 and message 38 stand only in v2.3.0 and were compared by reading. The length of Q_NVSRBKTRG is not printed in chapter 6 (DISC-47, DISC-48) |

The program does not check the conditions of optional fields or the wording of values. Conditions are covered by vectors where the matrix says so.

A second test builds a message for every definition and every branch in all seven versions, from the definitions, and decodes it again. This finds errors in the program, not in the reading of the text.

## Comparison with the baseline

Decoder of `570adc4` and present decoder, on the same 10,755 messages of edition 3.2.0, comparing verdict, findings, and name, position, value and unit of every field:

| Messages | Change |
|---:|---|
| 10,617 | Identical. This includes **every message of versions 2.0 and 2.1** |
| 137 | Versions 1.0, 1.1 and 3.2: refused before, decoded now |
| 1 | A loop message of version 2.15: decoded as 2.1 with a warning before, refused now. v4.0.0 calls 2.4 to 2.15 not valid [SUBSET-026-V400, 7.5.1.79] |

One statement of the first report was too strong: that all 23 differences are explained. One is not. See the [difference register](difference-register.md).

## Performance

Decoder alone, without any user interface. Each batch ran in its own process and repeats the 1,077 committed messages (194 bits on average).

| Path | Messages | Messages/s | Median ms | P95 ms | P99 ms | Peak memory MiB | Growth MiB | Exceptions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Decode | 1,000 | 10,050 | 0.077 | 0.209 | 0.381 | 26.7 | 0.06 | 0 |
| Decode | 10,000 | 9,955 | 0.080 | 0.213 | 0.369 | 26.9 | 0.06 | 0 |
| Decode | 100,000 | 13,101 | 0.061 | 0.165 | 0.266 | 31.1 | 0.06 | 0 |
| Inspector document | 1,000 | 5,722 | 0.143 | 0.378 | 0.619 | 26.9 | 0.14 | 0 |
| Inspector document | 10,000 | 7,265 | 0.111 | 0.298 | 0.475 | 26.9 | 0.14 | 0 |
| Inspector document | 100,000 | 8,479 | 0.098 | 0.250 | 0.420 | 31.1 | 0.14 | 0 |

- **Machine:** virtual, 4 logical processors of an Intel Xeon at 2.10 GHz, 15.7 GiB, Linux 6.18, CPython 3.13.18. One process, one thread. Nothing was measured on Windows.
- Speed varied by about 40 % between runs on this shared machine. The batches do not show that larger ones are faster.
- *Growth* is memory in use after the batch minus before it. The higher peak for 100,000 is the list of measured times.
- No verdict changed between repetitions. In the batch of 100,000 decodings 87,551 messages were accepted, 10,035 rejected and 2,414 not supported, as the fixtures intend.
- **Display, measured separately** with the widgets of the desktop application and without a screen: median 4.3 ms, P95 8.9 ms, P99 10.7 ms per message. Drawing takes far longer than decoding.

Repeat it with `tools/decoder/benchmark.py`.

## Robustness

| Test | Result |
|---|---|
| Every vector cut at many positions, random octets, random changes | No exception; every bit accounted for |
| Wrong lengths, unknown packets and messages | Reported with a code, a position and a clause |
| All 128 values of M_VERSION | Seven decoded, 13 read as 3.0 with a warning, the rest refused |
| Same input twice | Same JSON |

## Voice

Full rate codec: bit exact with all speech and homing sequences of ETSI, see [codec research](codec-research.md). Numbers and priorities are tested against values worked out from the EIRENE text. The element for functional numbers follows [TS-102610].

## Sources of the sequences

The agency allows reproduction if the source is acknowledged. The repository contains excerpts with the acknowledgement, not the collections.

| Archive | SHA-256 |
|---|---|
| `sos1_index037c_-_subset-076-6-3_v233.zip` | `ba12ef54afaccf62a97b8a2844dbcb38254f8e5cc9f854e61099ac435826a422` |
| `subset_076-6-3_v320_1_out_of_6.zip` | `d7a0a0f749070bef9ade4c1c046eb96ae2c1334cbba9b472cc64a5612d5d3ae3` |
| `subset_076-6-3_v320_2_out_of_6.zip` | `0d7b5a7e3213d25f3467fbec029a51e1d6cf9c89286181e56034e832415d4ff5` |
| `subset_076-6-3_v320_3_out_of_6.zip` | `cb0bb9c621c02c1d5ca92a25d321c527767064df76b0aed19cd578b4f738706b` |
| `subset_076-6-3_v320_4_out_of_6.zip` | `16e22e6c9e082c8543b96e26826180ccb1881a8e289e5d72df0644e6e56f8c29` |
| `subset_076-6-3_v320_5_out_of_6.zip` (address ends in `_0.zip`) | `47c5cef51b3ff8a87ce488314e6ba5afcc7909c47196aeeda67ee0be93f15778` |
| `subset_076-6-3_v320_6_out_of_6.zip` | `a3d2d83599ce1cdbc88817eda07f95dec350bcbb0e37e2e3bc7beb31178081c3` |
| 4.0.0, part 1 of 13 | `b848bcd315d6683ce2ff7c291acab98a44affa9e4540fae5387c98931380397f` |
| 4.0.0, part 2 of 13 | `a73ecfbf1458b189489bc9dbc309e7961d96c3409e83dcf482f91afef43e5a8a` |
| 4.0.0, part 3 of 13 | `9a8ca39af397a7044123097a96864608ee963ca416fde1260c236d9dc665ce90` |
| 4.0.0, part 4 of 13 | `0d64fa41e75d8665116db992b708191493c8d41493199a1f0e4a51ea383d6305` |
| 4.0.0, part 5 of 13 | `c27caf93fda0ec990a7aecb1fbee936d29b6a62b318ccb179b2a6dd4937f6a30` |
| 4.0.0, part 6 of 13 | `c19abf3a433d6bc025e1acd67bef852f6b85c0d11ca003c170e2ee61520491d7` |
| 4.0.0, part 7 of 13 | `e3664c0e6b424e450b796ada8f2b194140e4bf8ed055ebd42e7c934eff4f24d6` |
| 4.0.0, part 8 of 13 | `a92edc8726b1674854730960fb9fc8f7cf113fe73978201261eed8d7b9703a98` |
| 4.0.0, part 9 of 13 | `f11477ea93c975c1de473f603cbccd263f634e18c1ed294d9fcf9521b30f5b7a` |
| 4.0.0, part 10 of 13 | `bdc89f02c6a0891d8d2e67222dddca020bcd37f8c2f45ce839da53389c229cab` |
| 4.0.0, part 11 of 13 | `54fa6334b79b84941e8baead66ed290d47beee6fdfe385d357f2899c65e1d3d5` |
| 4.0.0, part 12 of 13 | `e4411b455b355f33f974f89c8f0d5691464c3060534e5d1af3e821b38b8ef608` |
| 4.0.0, part 13 of 13 | `9d6fda990e4c09007b6a72ee0c2c9392cd52cf65b645a8ec43026a4ac5d2cf61` |

The thirteen archives of edition 4.0.0 are named `index37c_subset-076-6-3v4.0.0 (partN of 13).zip`. To repeat a run, use `official_vectors.py convert FOLDER --edition EDITION ARCHIVE...` and `verify FOLDER`. The folders `external/etcs-vectors`, `-233` and `-400` are ignored by git; if they exist, `test_complete_collection` runs on them.

## Repository checks

| Command | Result on 2026-12-25 |
|---|---|
| `python3 -m pytest -q` | 2,888 passed with the three complete collections present. In a fresh clone 2,885 passed, 3 skipped. Phase 1 had 860 |
| `python3 tools/validate_repo.py` | No problems found |
| `python3 simulations/run_all.py --check` | Results match |
| `python3 tools/decoder/build_lab_fixtures.py --check` | Current |
| `python3 tools/decoder/capabilities.py --check` | Current |
| `python3 tools/build_traceability.py --check` | Current |

All tests run offline. Tests of the codec are skipped where libgsm is missing, tests of the complete collections where these are missing.
