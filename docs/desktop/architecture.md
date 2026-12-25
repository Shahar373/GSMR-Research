# Architecture of the desktop application

## Parts

| Package | Responsibility | Needs Qt |
|---|---|---|
| `core` | Scenarios, event generator, demo format, parsers, radio model, statistics, export | no |
| `sources` | Data sources, their thread, the bounded queue, recovery | no |
| `storage/store.py` | SQLite history and settings | no |
| `storage/service.py` | Runs database work on its own thread | yes |
| `i18n` | English and Hebrew texts, sentences for events | no |
| `ui` | Windows, panels, plots, table, inspector | yes |

Everything that can be tested without a window is kept free of Qt. A test enforces this.

## Modes and sources

The panels know nothing about the simulation. They receive events and spectra from `Session`, and the session reads any object that follows the interface `DataSource` in `sources/base.py`.

| Mode | Source | Provenance | State in this version |
|---|---|---|---|
| SIMULATION | `SimulationSource`: the built-in scenarios | `SIMULATED` | complete |
| REPLAY | `ReplaySource`: an experiment from the history | `REPLAYED`, with the original provenance beside it | complete |
| LAB LIVE | `LabFeedSource`: a feed that a laboratory program writes | `LAB_GENERATED` | complete for DEMO-TLV frames |
| LIVE RF | `LiveRfSource`: power spectra from a device | `MEASURED` | interface and display only, **no driver** |

`IMPORTED` is reserved. This version has no import.

LIVE RF conflicts with [ADR-0002](../decisions/ADR-0002-synthetic-only.md). The change it needs is written down as a [proposal](proposed-adr-0007-live-sources.md) and is not in force.

**Rules for provenance**

- Every event carries origin, source and a UTC time. The table, the inspector, the filters, both exports and the database show or keep them. Every plot carries its provenance in the picture.
- The runner compares the origin of each event and spectrum with the origin that the source declared. A difference ends the source with an error.
- One runner serves one source. If the source fails, the panels stay empty and say why. There is no code path to another source; only the user changes the mode.
- The database accepts `SIMULATED` and `LAB_GENERATED` only, so a measurement cannot be stored by accident.

**Interface of a source**

| Call | Meaning |
|---|---|
| `info` | Key, mode, origin; whether the source can wait or pause |
| `open()` | Connect. `SourceLost` means try again, `SourceUnavailable` means that trying again cannot help. |
| `read(elapsed_ms)` | Everything since the last call, without waiting: events, spectra, number of missing and invalid items |
| `close()` | Release everything; called after every `open`, also after a failure |

### Delivery

```text
source --read every 40 ms--> runner thread --> bounded queue --> main thread --> panels
                                  ^                 |
                                  +-- waits if full-+   (only a source that can wait)
```

| Subject | Behaviour |
|---|---|
| Queue | 20,000 events. When it is full, a source that can wait is not read. For any other source the oldest events are dropped and counted. |
| Spectra | At most 8 wait in the queue; newer ones replace older ones, counted separately |
| Connection | `CONNECTING`, `CONNECTED`, `RECONNECTING`, `ENDED`, `UNAVAILABLE`, `FAILED`, each with a reason in words |
| Recovery | After a loss, new attempts with pauses from 0.5 s, doubling to 5 s, until the user stops |
| Counters | received, delivered, dropped, missing (gaps in the producer's numbers), invalid, connection losses |
| Latency | time in the queue (median and maximum of the last 512 batches), time of a read, time of the panels, and the age of an event on arrival if the producer states its time |
| Time | Producer's UTC time if there is one, otherwise the arrival. Ages compare two clocks and are exact only on the same computer. |
| Display rate | Panels and spectra have their own rates in the settings (5 to 60 Hz). They do not change how a source is read. |

### Laboratory feed

A text file `lab-feed/current.jsonl` in the data folder, with one JSON object per line. The producer only appends; a restart writes a new file.

```json
{"format": "gsmr-analyzer-lab-feed", "version": 1, "origin": "LAB_GENERATED", "session": "bench-1", "producer": "my program", "authorisation": "own fixtures", "container": "DEMO-TLV", "start_utc_us": 1798200000000000}
{"no": 1, "utc_us": 1798200000100000, "frame": "44454d4f..."}
{"heartbeat": 1798200000600000}
{"end": true}
```

- A feed is live only while it grows. Lines from before the connection are skipped, and silence of 3 s counts as a loss, so a producer sends a heartbeat at least once per second.
- A feed without the declarations is refused. The application cannot check whether they are true; they prevent mistakes, not misuse.
- `LabFeedWriter` in `sources/lab.py` writes the format with the standard library only. The button "Start test producer" and the option `--lab-producer SECONDS` write fictional frames for trying the mode.

### Later connections

- **S2 models** supply spectra through `RadioAdapter` (below) and stay inside the simulation source.
- **S7 parsers** enter through `core/parsers.py`: a class with a container name, the standard it follows, and `parse(bytes)`. A parser never fetches data. Its result needs a mapping from the S7 field tree to the field list of the inspector, and events of a real application format need their own message catalogue. Neither exists yet. ADR-0006 on the S7 branch has to be accepted first.

## Threads

- The **main thread** draws and handles input. Filters over the event buffer run in slices of at most 8 ms.
- The **source thread** connects and reads the source and fills the queue. Each start uses a new one.
- The **storage thread** does all database work, exports and comparisons, in order.

## Events and determinism

An event has a number, a time, a direction, a layer, a category, a message, an endpoint, a status, a channel, a relative level, an exchange number and the bytes of a DEMO-TLV frame.

The same scenario, seed and history of control changes give the same events, however the time is divided. The radio model is a pure function of seed, logged parameters and time. A stored experiment therefore keeps the events and the parameter log, but not the spectrum: replay computes the same pictures again.

The layers `RADIO`, `LINK`, `CONTROL`, `SERVICE` and `DATA` are groups for teaching. They are not GSM layer names.

## DEMO-TLV

The format exists so that the inspector has bytes to show. It was invented for this application, and no field comes from a standard.

| Bytes | Field |
|---|---|
| 0 to 3 | `DEMO` |
| 4 | Version |
| 5 | Direction |
| 6 to 7 | Message code |
| 8 to 11 | Sequence number |
| 12 to 15 | Time in ms |
| 16 to 17 | Body length |
| 18 onwards | Elements: tag, length, value |
| last 4 | CRC-32 |

The decoder accepts only this format. Frames come from the generator, from a laboratory feed or from the application's own database. There is no function to open or paste other data.

## History

One SQLite file in WAL mode.

- Each schema change is one transaction. A copy of the file is made first.
- A file from a newer version is refused and left as it is.
- A damaged file is renamed and a new one is started.
- A recording that was interrupted keeps every batch already written and is marked as recovered. Batches are written about twice per second.

The table `experiments` has a constraint that every experiment is synthetic, which includes laboratory fixtures. Rows that the application could not have written are refused at loading. This prevents accidents, not deliberate misuse.

## Connection to the RF/DSP laboratory

The laboratory of research session S2 is on the branch `research/rf-dsp-laboratory` and is not merged here. Nothing of it was copied. The application defines the interface `RadioAdapter` in `core/radio.py`:

| Call | Purpose | Laboratory modules that could supply it |
|---|---|---|
| `set_params`, `params_at` | Controls with their time | none, the adapter keeps the log |
| `link(terminal, t)` | Level of each cell, noise, position | `pathloss`, `mobility`, `fading`, `linkbudget` |
| `pilot_db`, `extra_loss` | Level of the broadcast channels, scenario losses | `linkbudget` |
| `frame(t, activity)` | Spectrum picture | `spectral`, `modulation` |
| `info` | Name, version, unit, and whether it is calibrated | the laboratory's validation report |

An adapter must be a pure function of seed, parameters and time, and fast enough for 25 pictures per second. The application shows `info` beside the plots. An adapter may call itself calibrated only if the laboratory's own validation supports it; laboratory results are theory and simulation, not measurements.

Work that remains: register the adapter in `ADAPTERS`, offer the choice in the settings, map the controls, and test that a replay is reproducible. The interface has been used with one model only, so it may need changes.

## Design decisions

| Decision | Reason |
|---|---|
| Own dependencies in `apps/desktop/requirements/` | The foundation stays on Python and NumPy ([ADR-0004](../decisions/ADR-0004-stdlib-and-numpy.md)). It does not import the application, and its tests run without Qt. |
| A desktop application now, before the protocol model of Phase 3 to 7 | The owner asked for it. The [earlier proposal](../11-application/proposed-software-architecture.md) had left the viewer for Phase 11. The fictional format is not a substitute for the protocol model. |
| PySide6-Essentials, not the full PySide6 | The smaller package; the add-ons are not used |
| A folder instead of a single executable | Qt stays replaceable, as the LGPL requires, and the start is faster |
| No code signing | No certificate is available. The guides say that the files are unsigned and how to check them. |
| No import | [ADR-0002](../decisions/ADR-0002-synthetic-only.md) |
| No radio driver | [ADR-0002](../decisions/ADR-0002-synthetic-only.md), until the owner decides on the [proposal](proposed-adr-0007-live-sources.md) |
| A file as laboratory feed, not a network port | The application stays without network code, and any program can write a text file |

These are decisions for this application only, so no ADR number was used. The exception is the proposal for live sources, because it would change ADR-0002.
