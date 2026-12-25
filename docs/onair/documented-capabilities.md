# OnAir: documented GSM-R capabilities

What OnAir 5.7 shows its users about GSM-R, from its documentation and source code at commit `d411bcf`. Labels are defined in the [architecture review](architecture-review.md#what-was-reviewed).

This is a description of another program's screens. It is not a guide to receiving anything. The project does not collect signalling from live networks ([rules](../../CLAUDE.md), [ADR-0002](../decisions/ADR-0002-synthetic-only.md)).

## Four activities that must not be confused

| | Spectrum visualisation | Public broadcast system information | Educational protocol inspection | Offline laboratory analysis |
|---|---|---|---|---|
| Question answered | How strong is the signal at each frequency? | What does a cell announce to every mobile? | How is a message built, and what does each field mean? | How does a model behave under chosen conditions? |
| Input | Radio samples | Decoded broadcast messages | A message definition and an example | Generated data |
| Needs reception | Yes, or generated samples | Yes, or a test signal | **No** | **No** |
| Understands content | No | Broadcast fields only | Yes, of the example | Depends on the model |
| OnAir | Yes | Yes | Partly: names and values, few explanations | A built-in test signal; not a laboratory |
| GSMR Analyzer (S6) | Synthetic picture only | No | Yes, for a fictional format | Yes, scenarios with a seed |
| Allowed in this project | Synthetic only | **Not from live networks** | Yes | Yes |

"Public" describes who the message is addressed to. It does not mean that every use of it is permitted. This project draws its line more narrowly than OnAir does.

## Capability matrix

**Shown** is the desktop window. **CSV/JSON** is "Save results" in the GSM-R screen. **API** is the documented remote API. **Panel** is the browser panel of `onair-server`. **Capture** is the Wireshark output.

| Information | Shown | CSV/JSON | API | Panel | Capture |
|---|---|---|---|---|---|
| Spectrum and waterfall | Yes | No | Yes, spectrum lines | Yes | No |
| Carrier number, frequency, band | Yes | Yes | No | Yes | No; the channel field is always 0 |
| Base station identity code | Yes | Yes | No | Yes | No |
| Network code, area code, cell identity | Yes | Yes | No | Yes | As raw octets |
| Level and SNR | Yes, uncalibrated | Yes, rounded to whole numbers | SNR of the strongest cell only | Yes | No |
| First and last time seen | "Seen ... ago" | **No** | No | Yes | Time of decoding |
| Cell selection and access parameters | Yes | **No** | No | Yes | As raw octets |
| Channel and neighbour lists | Yes | **No** | No | Yes | As raw octets |
| Packet and 3G/4G neighbour indications | Yes | **No** | No | Yes | As raw octets |
| Cell broadcast text | Yes, on one cell type | **No** | No | Yes | No |
| Load of the common control channel | Counts by message kind | **No** | No | Yes | No |
| Raw octets of a few message types | Yes, as hex | **No** | No | **No**, only the type number | Yes |
| Explanation of a field, clause of the standard | Short tooltips; no clause shown | No | No | Label and unit | No |

All rows are **CODE**, from [gsmr_ui.cpp](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/app/gsmr/gsmr_ui.cpp), [gsmr_tel.h](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/core/include/dect2/gsmr/gsmr_tel.h), [rx_json.cpp](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/core/src/results/rx_json.cpp), [the generated panel writer](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/core/src/results/web_schema_gen.cpp#L6110) and [gsmr_rx.cpp](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/core/src/gsmr/gsmr_rx.cpp#L309). The layout of the CSV and JSON files was also **TESTED**; see [integration feasibility](integration-feasibility.md#csv-and-json).

The main result: **OnAir shows much more than it exports.** The file has eleven columns that summarise a cell. The details of system information stay on the screen.

## What OnAir says it does not do

| Statement | Label |
|---|---|
| Paging, assignments, traffic channels, the uplink, group calls and ETCS data are out of scope | [DOC, code comment](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/core/include/dect2/gsmr/gsmr_rx.h#L7-L9) |
| Paging and access grant messages are counted by kind; their contents are not parsed, kept or exported | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/CELL-3.9.md#L25-L28), and consistent with the data structure read |

We read the data structures and found no subscriber field. We did not audit all code paths.

## How far the GSM-R mode was tested

Upstream sources do not agree:

| Source | Statement |
|---|---|
| [CELL-3.9.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/CELL-3.9.md#L16) | The results come from simulated signals only |
| [REAL-SIGNALS.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/REAL-SIGNALS.md#L45-L52) | GSM-R is in the list of modes that still need a real recording for testing |
| [QA-4.0.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/QA-4.0.md#L157) | The mode passes all listed checks |
| [SENSITIVITY-GAPS.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/SENSITIVITY-GAPS.md#L208) | "Not measured: no valid output on the clean test signal" |

Some issues in the upstream tracker have GSM-R in their title (for example #872, #998, #999). Only the titles were seen. **We therefore treat the correctness of decoded values as unknown.** It is another reason not to use OnAir output as evidence.

## Points of terminology and standards

- OnAir calls 921 to 925 MHz the "GSM-R" band and marks ARFCN 955 to 973 as railway channels. The channel range agrees with the position in [DISC-09](../00-foundation/discrepancies.md). This repository says "UIC band" for the frequencies.
- The mode also covers public GSM bands. A row labelled "GSM-R" says only that the **carrier number** is in that range. It does not prove that the network conforms to the railway profile.
- The export labels bands with a simple rule: carriers in the railway range are "GSM-R", those above 1.7 GHz "DCS 1800", all others "GSM 900" ([code](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/app/gsmr/gsmr_ui.cpp#L118)). The mode also handles GSM 850 and PCS 1900, so these get a wrong label in the file. The screen names them correctly.
- The code comments refer to 3GPP TS 44.018 and TS 45-series documents. The baseline of this repository is Release 1999 ([ADR-0003](../decisions/ADR-0003-release-baseline.md)). Field descriptions must not be taken from OnAir.

## Functions outside this project

OnAir is a general program with 412 listed modes. Some functions lie beyond the limits of this project, and they affect the recommendation:

| Function | Why it matters | Label |
|---|---|---|
| **GSM-R is in the table of transmit modes**, which means that OnAir can send its GSM-R test signal through a radio that can transmit | Transmission into railway spectrum is excluded here without exception. RSP receivers cannot transmit, other radios can | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/TRANSMIT.md#L144) |
| The remote API can start a transmission | A program connected to it could be extended to do so | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/REMOTE-API.md#L14) |
| Modes for train data of other railway systems (LBJ, KLW, TDCS) | Collection of operational railway traffic | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/MODES-DETAIL.md#L92-L93) |
| Decryption of some voice systems with the user's own keys | Outside the scope of this project | [DOC](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/CHANGELOG-5.7.md) |

None of these was examined further.
