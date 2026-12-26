# Can OnAir and GSMR Analyzer be connected?

**Short answer:** technically yes, through a CSV or JSON file. Under the present project rules it would bring almost nothing, so the recommendation is to keep the applications independent and to improve GSMR Analyzer itself.

Labels are defined in the [architecture review](architecture-review.md#what-was-reviewed).

## Interfaces that exist

| Interface | Exists | Carries GSM-R cell data | Documented | Usable as a contract |
|---|---|---|---|---|
| CSV file | Yes | Summary, 11 columns | Existence yes, columns no | Weak: no version, no producer, no origin |
| JSON file | Yes | The same 11 columns | Same | Same |
| Remote API, `/api/v1/telemetry` | Yes | **No** | Yes | Not useful for GSM-R |
| Remote API, `/api/v1/events`, UDP, MQTT, saved messages | Yes | **No** GSM-R event found | Yes | Not useful for GSM-R |
| Server panel, `/app/v1/panel` | Yes | **Yes, nearly everything** | Yes, for OnAir's own page | Weak: generated from internal structs |
| Wireshark output (pcapng, GSMTAP) | Yes | Raw broadcast blocks | Yes | Standard container, but it is a capture |
| Plugin | Yes | **No**: samples or events only | Yes, with a stability promise | Good contract, wrong data |
| Saved session | Yes | Yes | Internal | None: discarded when a struct changes |
| Offline report (PDF, HTML) for GSM-R | None found | | | |

### CSV and JSON

"Save results" writes these columns ([code](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/app/gsmr/gsmr_ui.cpp#L115-L121)):

`time, frequency_hz, mode, operator, arfcn, bsic, lac, cell_id, band, level_db, snr_db`

The writer was compiled alone in this session and given two invented rows (**TESTED**). It produced RFC 4180 style CSV with CRLF, and JSON as a plain list of objects. No receiver code was built or run.

| Weakness | Consequence |
|---|---|
| `time` is the moment of **export**, the same in every row, in local time without a zone | A file does not say when a cell was seen |
| No name or version of the program, no format version | A change of columns cannot be recognised safely |
| **No sign of origin**: a file from the built-in test signal looks like a file from a radio | Synthetic and received data cannot be told apart reliably |
| `mode` and `band` hold the same value | One column adds nothing |
| Empty means "not received yet"; `-` is used for the operator | An importer needs special rules |
| In JSON, a value that looks like a number becomes a number, otherwise text. A field can change its type between rows | An importer must accept both |
| Level is relative to the radio's full scale | Not a calibrated power |

The third point is decisive for a project that must always separate synthetic from received data.

### Remote API

The documentation offers "the active mode's telemetry". For GSM-R the answer holds only the block that every mode has: state, lock, SNR, frequency offset, counters. The header says so ([rx_json.h](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/core/include/dect2/results/rx_json.h#L3-L8)): the lists and tables of other modes "are not exported here". The event stream is fed by automation events, and no GSM-R event was found in the receiver, the screen or the event catalogue (**CODE**).

This is a good example of why the interfaces were not assumed. From the API page alone one would expect cell data.

### Server panel

`onair-server` returns every public field of the GSM-R structure as JSON, with a description of the fields ([WEB-SCHEMA-3.9.md](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/docs/WEB-SCHEMA-3.9.md#L31)). It is the richest source. It is also the least suitable as a contract:

- it is generated from C++ structs, and a renamed member changes the output at once. No promise of compatibility was found;
- it is described as the way OnAir's own page works, not as an interface for others;
- it needs a running server, a session and HTTP;
- lists are cut at 200 rows, and the size of an answer is limited.

### Plugins

A plugin receives samples or automation events. It never receives the decoded GSM-R table. A plugin that delivers GSM-R data would have to contain its own GSM-R decoder. That is excluded by the task and by [ADR-0002](../decisions/ADR-0002-synthetic-only.md).

### Wireshark output

The files hold broadcast blocks as received. To read them, GSMR Analyzer would need a decoder for real GSM messages and a capture import. Both are excluded, and capture files must not be committed.

## Three strategies

**A.** Independent applications with a documented file format. **B.** Integration through OnAir's supported interfaces. **C.** Fully independent applications.

| Criterion | A. File interchange | B. Supported interfaces | C. Independent |
|---|---|---|---|
| Engineering effort | Medium: importer, checks, new data class, database migration, tests, texts in two languages | High: client, connection states, login, version handling, and everything in A | None for OnAir |
| Maintenance | Medium: check the columns with each OnAir release | High: internal structs change without notice | None |
| Stability | Good at run time. The format can drift unnoticed | Weak: two running programs, undocumented changes | Best |
| Licensing | Low risk: separate programs, a data file | Low for HTTP between separate programs; a plugin needs more care | No question arises |
| Windows deployment | No change to our package. The user installs OnAir separately | OnAir or its server must run, with token and port | No change |
| Fit with S6 | Needs a deliberate change: S6 has no import, and its database accepts synthetic rows only | **Conflicts**: a test in S6 forbids network, radio and process code | Fits as it is |
| Fit with project rules | Only for synthetic data, and only after the owner changes ADR-0002 | Conflicts: a live link to a receiver | Fits |
| Value under the present rules | **Very low**, see below | Very low | The work goes into our own application |

Effort is a comparison, not an estimate in days.

The S6 facts: the database column is constrained to [synthetic only](https://github.com/Shahar373/GSMR-Research/blob/5e289583a8231b47c0c1e8a14a2bbf7a89513b80/apps/desktop/gsmr_analyzer/storage/store.py#L26), the architecture states [no import](https://github.com/Shahar373/GSMR-Research/blob/5e289583a8231b47c0c1e8a14a2bbf7a89513b80/docs/desktop/architecture.md#L83), and a test [rejects network and process modules](https://github.com/Shahar373/GSMR-Research/blob/5e289583a8231b47c0c1e8a14a2bbf7a89513b80/apps/desktop/tests/test_desktop_core.py#L269).

## Why the value of A is low today

The only OnAir data that the rules could admit is the output of its built-in test signal. That signal has three scenes with one to three cells each and fixed values ([generator](https://github.com/adswill/OnAir-SDR/blob/d411bcfdc2e2cef0ca376d21c677d8a267a1b671/core/include/dect2/gsmr/gsmr_gen.h#L5-L13)). An import would show **at most three constant summary rows**. GSMR Analyzer can produce richer fictional data by itself.

Real value would appear only with files from real networks. That would be extraction of signalling from live networks, carried out by another program. The [project rules](../../CLAUDE.md) exclude it, and moving the reception into OnAir does not change this. Nothing in this review argues for changing that rule.

## Recommendation

1. **Now: C.** Keep the applications independent. Put the effort into the improvements in [desktop options](desktop-integration-options.md), none of which needs OnAir.
2. **Later, only if there is a need: A.** The [conditions and a format outline](desktop-integration-options.md#if-file-interchange-is-ever-approved) are written down, so that the decision can be made on facts. It needs an owner decision and a new ADR first.
3. **Do not do B.** No interface combines a supported contract with GSM-R data. The rich one is internal, the stable one carries other data. It would also give up the offline property of GSMR Analyzer.
4. **Do not fork, embed or bundle OnAir.** Reasons are in the [licensing review](licensing-review.md) and in the [functions outside this project](documented-capabilities.md#functions-outside-this-project).

## Confirmed and assumed

| Statement | Status |
|---|---|
| The CSV and JSON export exists and has the eleven columns above | Confirmed in code; the writer was run with invented rows |
| The documented API gives no GSM-R cell data | Confirmed in code |
| The server panel contains the GSM-R fields | Confirmed in code; no server was run |
| Plugins do not receive decoded GSM-R data | Confirmed in documentation and header |
| No GSM-R automation event exists | Confirmed by search in the reviewed files; a full audit was not made |
| The v5.7 Windows package behaves like the source | **Assumed**; the package was not installed |
| OnAir's decoded values are correct | **Unknown** |
| The columns will stay as they are | **Assumed not**: nothing promises it |
| The operator column identifies test data | **Not reliable**: `001-01` is written for the test signal, but any laboratory network could use a test code |

## What would change the recommendation

- OnAir publishes a versioned export format with program version, time of observation and origin of the data. A request to the project for this would be harmless and useful to others. It was not sent; that is for the owner to decide.
- The owner decides, in a separate review, to admit a clearly bounded class of imported data.
