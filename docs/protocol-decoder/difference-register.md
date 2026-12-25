# Differences between decoder and published sequences

A *difference* is a published message whose rows the decoder does not reproduce completely. Each is classified on its own, from its rows and the description of its test step. `tools/decoder/difference_register.py` contains the reasoning as code, and `decoder/fixtures/official-differences.json` keeps the messages as regression tests.

| Class | Meaning |
|---|---|
| DELIBERATE_INVALID_TEST | The step asks for data that a train cannot interpret |
| PUBLISHED_SOURCE_INCONSISTENCY | The step expects a normal message, but its rows contradict each other or the specification |
| UNSUPPORTED_FEATURE | The specification defines it, the decoder does not know it |
| DECODER_DEFECT | The decoder is wrong |
| AMBIGUOUS_SPECIFICATION | Two readings of the text are possible |
| UNRESOLVED | None of these can be shown |

## Result

| Edition of the sequences | Messages | Deliberate | Inconsistent source | Unresolved | Unsupported, defect, ambiguous |
|---|---:|---:|---:|---:|---:|
| 2.3.3 | 26 | 1 | 25 | 0 | 0 |
| 3.2.0 | 27 | 10 | 16 | 1 | 0 |
| 4.0.0 | 169 | 30 | 136 | 3 | 0 |

The 23 differences of the first phase are the first table below. The report of that phase called them "all explained". That was too strong: one of them has no explanation that can be shown.

## Why the decoder is not simply assumed to be right

An explanation alone proves nothing, so three experiments were made that could have shown a decoder defect.

| Experiment | Reasoning | Result |
|---|---|---|
| Recompute only the length fields, keep all other rows | If the published lengths are the fault, everything must now be equal. If a definition in the decoder is wrong, it stays different | 2.3.3: 21 of 21 equal. 3.2.0: all 13 marked below equal. 4.0.0: 73 of 78 equal |
| Decode messages of 4.0.0 with the definitions of the other versions | If the rows were printed for another version, one version must reproduce them completely | 49 messages are equal in another version than the declared one |
| Compare the definitions with the tables of the specification, independently of the vectors | A wrong definition would show up in both | No unexplained difference, see the [validation report](validation-report.md) |

The five messages of 4.0.0 that stay different are `3060100_01` step 135 in three files, where the rows of message 34 end too early, and `4080433_01` step 194 in two files, which has the layout of another version and a wrong length as well.

No defect of the decoder was found among the differences. That is a statement about these messages, not a proof for all input.

## The 23 differences of the first phase

| Message | Container | Class | Finding | What the step of the sequence says | Edition 4.0.0 |
|---|---|---|---|---|---|
| `3050300_19#56.1` | radio | PUBLISHED_SOURCE_INCONSISTENCY | L_PACKET 110 is 16 bits too small for packet 11. **With recomputed lengths all values are equal** | Validated train data | SV21#61.7 consistent |
| `3100200_01#54.1` | radio | PUBLISHED_SOURCE_INCONSISTENCY | L_PACKET is 0 although the packet has content; the step expects a normal message; L_MESSAGE leaves out packet 2. **With recomputed lengths all values are equal** | Session Established including packet 2 is transmitted | SV21#54.6 has a correct L_PACKET, L_MESSAGE is still too small |
| `3100200_01#123.1` | radio | PUBLISHED_SOURCE_INCONSISTENCY | L_PACKET is 0 although the packet has content; the step expects a normal message. **With recomputed lengths all values are equal** | New MA with optional packets ... received and accepted from RBC | SV21#116.18 consistent |
| `3120400_01#65.1` | balise | PUBLISHED_SOURCE_INCONSISTENCY | L_PACKET is 0 although the packet has content; the step expects a normal message. **With recomputed lengths all values are equal** | Complete message including Mode Profile is accepted | not found |
| `3120400_01#70.1` | balise | PUBLISHED_SOURCE_INCONSISTENCY | L_PACKET is 0 although the packet has content; the step expects a normal message. **With recomputed lengths all values are equal** | One Balise Group message containing packet 12, packet 80 ... is received | not found |
| `3120400_01#196.1` | balise | PUBLISHED_SOURCE_INCONSISTENCY | L_PACKET is 0 although the packet has content; the step expects a normal message. **With recomputed lengths all values are equal** | One Balise Group message containing packet 12, packet 80 ... is received | not found |
| `3131030_11#39.1` | balise | PUBLISHED_SOURCE_INCONSISTENCY | rows stand after packet 255, where a receiver stops reading [SUBSET-026-V360, 7.4.2.39] | containing packet 12, packet 21 and packet 27 is received | SV21#39.0 without these rows |
| `3131060_13#39.2` | balise | PUBLISHED_SOURCE_INCONSISTENCY | rows stand after packet 255, where a receiver stops reading [SUBSET-026-V360, 7.4.2.39] | containing packet 12, packet 21 and packet 27 is received | SV21#39.1 without these rows |
| `3131060_13#63.2` | balise | PUBLISHED_SOURCE_INCONSISTENCY | rows stand after packet 255, where a receiver stops reading [SUBSET-026-V360, 7.4.2.39] | containing packet 12 (MA), packet 21 (Gradient) and packet 27 (SSP) is received | SV21#59.7 without these rows |
| `3160200_08#44.1` | balise | DELIBERATE_INVALID_TEST | the step asks for an unknown or invalid packet (155) | a balise telegram includes invalid value(s) | SV21#44.2 uses other invalid values |
| `3160200_19#48.1` | balise | UNRESOLVED | L_PACKET 172 is 8 bits too small for packet 72; the step wants a telegram that cannot be decoded but does not say why. **With recomputed lengths all values are equal** | The telegram of a balise can not be decoded | SV21#47.4 consistent |
| `3160300_01#197.1` | radio | DELIBERATE_INVALID_TEST | the step asks for an unknown or invalid packet (155) | The on-board equipment receives an inconsistent radio message | SV21#148.31 the same |
| `3170300_02_LOOP#88.1` | loop | DELIBERATE_INVALID_TEST | the step asks for a version that differs in Y and a dummy packet (155) | a compatible M_VERSION only differing by Y | SV21#65.8 the same with version 2.3 |
| `4070201_01#60.1` | balise | PUBLISHED_SOURCE_INCONSISTENCY | L_PACKET is 0 although the packet has content; the step expects a normal message. **With recomputed lengths all values are equal** | containing packet 138, packet 139 is received | SV21#58.2 consistent |
| `4080406_01#68.1` | radio | DELIBERATE_INVALID_TEST | the step asks for an unknown or invalid packet (155) | General message containing Unknown packet is received | SV21#72.9 the same |
| `4080406_02_RIU#69.1` | radio | DELIBERATE_INVALID_TEST | the step asks for an unknown or invalid packet (155) | General message containing Unknown packet is received | SV21#64.9 the same |
| `4080440_02_LOOP#56.1` | loop | PUBLISHED_SOURCE_INCONSISTENCY | rows stand after packet 255, where a receiver stops reading [SUBSET-026-V360, 7.4.2.39]; packet 255 is printed four times | One Euroloop message containing packet 65 is received | not found |
| `5080300_01#39.1` | balise | PUBLISHED_SOURCE_INCONSISTENCY | L_PACKET is 0 although the packet has content; the step expects a normal message. **With recomputed lengths all values are equal** | containing packet 12 (MA), packet 21 (Gradient) and packet 27 (SSP) is received | not found |
| `5080400_01#99.1` | balise | PUBLISHED_SOURCE_INCONSISTENCY | L_PACKET is 0 although the packet has content; the step expects a normal message. **With recomputed lengths all values are equal** | The train passes a balise group containing 'Danger for SH' information (packet 132) | not found |
| `5080400_03#56.1` | radio | PUBLISHED_SOURCE_INCONSISTENCY | L_PACKET is 0 although the packet has content; the step expects a normal message; L_MESSAGE leaves out packet 2. **With recomputed lengths all values are equal** | Session Established including packet 2 is transmitted | SV21#53.6 has a correct L_PACKET, L_MESSAGE is still too small |
| `5080400_03#78.1` | radio | PUBLISHED_SOURCE_INCONSISTENCY | L_PACKET 53 is 85 bits too small for packet 63. **With recomputed lengths all values are equal** | Message 2 ... including packet 63 | SV21#80.10 consistent |
| `5080400_04#140.1` | balise | PUBLISHED_SOURCE_INCONSISTENCY | L_PACKET is 0 although the packet has content; the step expects a normal message. **With recomputed lengths all values are equal** | containing packet 12, packet 21, packet 27, packet 49, packet 80 is received | not found |
| `7040200_03#60.1` | radio | DELIBERATE_INVALID_TEST | the step asks for an unknown or invalid packet (155) | a radio message with an undefined packet identifier NID_PACKET | SV21#62.9 the same |

`3160200_19` stays **unresolved**. The step wants a telegram that cannot be decoded, and the wrong length would cause exactly that. But the step does not say so, and the same kind of wrong length occurs elsewhere by mistake. Both readings fit.

## New differences in edition 3.2.0

They concern messages that were refused as unsupported before.

| Message | Container | Class | Finding | What the step of the sequence says | Edition 4.0.0 |
|---|---|---|---|---|---|
| `3170300_01_LOOP#48.1` | loop | DELIBERATE_INVALID_TEST | the step asks for information that cannot be interpreted (packet 155) | The Onboard is not able to interpret the information |  |
| `3170300_01_LOOP#78.2` | balise | DELIBERATE_INVALID_TEST | the step asks for packet 0 in a telegram with X = 1, where it is not defined | the system version number X equals to 1 and contains a packet with NID_PACKET = 0 | SV21 3170300_04#61.6 the same |
| `3170300_02_LOOP#48.1` | balise | DELIBERATE_INVALID_TEST | the step asks for packet 0 in a telegram with X = 1, where it is not defined | The BG system version is X = 1 | SV21 3170300_03#50.4 the same |
| `4041400_01#39.1` | balise | DELIBERATE_INVALID_TEST | the step asks for a version above that of the train; packet 72 does not exist in version 3 | M_VERSION in BGa message is greater than the highest M_VERSION supported | SV21#39.0 uses version 6.0 |

## Editions 2.3.3 and 4.0.0

One line per finding. The complete list by message is `register` in the fixture file; one or more examples of each finding are kept as vectors.

| Edition | Class | Finding | Messages | Equal with recomputed lengths |
|---|---|---|---:|---:|
| 2.3.3 | DELIBERATE_INVALID_TEST | unknown packet 155, a dummy packet according to the sequences | 1 | – |
| 2.3.3 | PUBLISHED_SOURCE_INCONSISTENCY | NID_PACKET is printed with a length other than 8 bits | 1 | – |
| 2.3.3 | PUBLISHED_SOURCE_INCONSISTENCY | a length field contradicts the rows | 21 | 21 |
| 2.3.3 | PUBLISHED_SOURCE_INCONSISTENCY | a train message is printed with the header of a track message | 1 | – |
| 2.3.3 | PUBLISHED_SOURCE_INCONSISTENCY | rows stand after packet 255, where a receiver stops reading [SUBSET-026-V360, 7.4.2.39] | 1 | – |
| 2.3.3 | PUBLISHED_SOURCE_INCONSISTENCY | the first packet is printed without its header | 1 | – |
| 4.0.0 | DELIBERATE_INVALID_TEST | packet 0 in a telegram with X = 1, where it is not defined | 6 | – |
| 4.0.0 | DELIBERATE_INVALID_TEST | unknown packet 155, a dummy packet according to the sequences | 18 | – |
| 4.0.0 | DELIBERATE_INVALID_TEST | version above that of the train under test, content is to be ignored; packet 72 does not exist in version 3 | 6 | – |
| 4.0.0 | PUBLISHED_SOURCE_INCONSISTENCY | a length field contradicts the rows | 78 | 73 |
| 4.0.0 | PUBLISHED_SOURCE_INCONSISTENCY | message 157 is printed without its mandatory variable Q_STATUS | 9 | – |
| 4.0.0 | PUBLISHED_SOURCE_INCONSISTENCY | the rows have the layout of another system version than the session | 49 | – |
| 4.0.0 | UNRESOLVED | the step expects packet 207 to be used in version 2; no edition read defines it there | 3 | – |

The three unresolved messages of edition 4.0.0 belong to sequence `6060500_03`: the step expects packet 207 to be used in loop messages of version 2, and no edition that was read defines it there (DISC-53).

The same message often occurs in several files, since edition 4.0.0 prints each sequence once per system version. The counts are messages, not independent faults.
