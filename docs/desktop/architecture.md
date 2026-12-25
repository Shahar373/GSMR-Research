# Architecture of the desktop application

## Parts

| Package | Responsibility | Needs Qt |
|---|---|---|
| `core` | Scenarios, event generator, demo format, radio model, statistics, export | no |
| `storage/store.py` | SQLite history and settings | no |
| `storage/service.py` | Runs database work on its own thread | yes |
| `i18n` | English and Hebrew texts, sentences for events | no |
| `ui` | Windows, panels, plots, table, inspector | yes |

Everything that can be tested without a window is kept free of Qt. A test enforces this.

## Threads

- The **main thread** draws and handles input. Filters over the event buffer run in slices of at most 8 ms.
- The **simulation thread** runs the generator in step with the clock. It writes to a mailbox that holds about 20,000 events. If the main thread is late, the simulation waits, so no event is lost and memory stays bounded. Pictures may be skipped; events may not.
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

The decoder accepts only this format. It is called only for frames that the generator made or that come from the application's own database. There is no function to open or paste other data.

## History

One SQLite file in WAL mode.

- Each schema change is one transaction. A copy of the file is made first.
- A file from a newer version is refused and left as it is.
- A damaged file is renamed and a new one is started.
- A recording that was interrupted keeps every batch already written and is marked as recovered. Batches are written about twice per second.

The table `experiments` has a constraint that every experiment is synthetic. Rows that the application could not have written are refused at loading. This prevents accidents, not deliberate misuse.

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

These are decisions for this application only, so no ADR number was used.
