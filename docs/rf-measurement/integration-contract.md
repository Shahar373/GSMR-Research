# Integration contract for the RF measurement engine

This is contract version 1 (`gsmr_rf.api.CONTRACT_VERSION`). It is written for the desktop application of session S6 (`apps/desktop` on `feature/desktop-analyzer-v0.1`). Nothing on that branch was changed.

The engine is in [`apps/rf/gsmr_rf`](../../apps/rf/gsmr_rf). The boundary is [`api.py`](../../apps/rf/gsmr_rf/api.py) (data) and [`client.py`](../../apps/rf/gsmr_rf/client.py) (commands and results).

## Rules that the contract guarantees

1. **No radio library at startup.** Importing `gsmr_rf.client` or `gsmr_rf.ui.widget` loads no SDRplay library and starts no process. Both happen with the first `list_devices()` or `start()`, and in the engine process, never in the application.
2. **The source is explicit.** `Source.LIVE_RF`, `Source.SIMULATION` or `Source.REPLAY`. The engine never changes it. If the device fails, the state becomes `ERROR` or `RECONNECTING` and no frames arrive.
3. **Every frame says what it is.** `meta.source`, `meta.origin` (what was recorded, in a replay), `meta.measured`, `meta.unit` (`dBFS`) and `meta.calibrated` (`False` for every source of this version).
4. **Measurement does not wait for the window.** `poll()` never blocks. An application that stops polling receives the newest spectrum later, not a queue of old ones.
5. **Only spectra leave the engine.** There is no way to obtain samples through the contract.

## With Qt: the ready-made panel

```python
from gsmr_rf.ui.session import RfSession
from gsmr_rf.ui.widget import RfMeasurementWidget

session = RfSession(log="engine.log")   # starts nothing
page = RfMeasurementWidget(session)     # a QWidget
session.close()                         # when the application ends; releases the device
```

The language is shared through `gsmr_rf.ui.lang.tr.set("he")`. An own view can connect to the signals of `RfSession` instead:

| Signal | Object | When |
|---|---|---|
| `status_changed` | `Status` | connection state, device, driver, receiver and analysis settings in use |
| `spectrum` | `SpectrumFrame` | the newest one, at most about 30 per second |
| `waterfall` | list of `WaterfallFrame` | all lines since the last call, at most the newest 256 |
| `notification` | `Notification` | errors, warnings, events |
| `devices` | list of `DeviceInfo` | answer to `list_devices()` |
| `performance` | `Performance` | twice per second |

## Without Qt

```python
from gsmr_rf.api import ReceiverConfig, Source
from gsmr_rf.client import RfClient

if __name__ == "__main__":                       # needed on Windows, the engine is a new process
    client = RfClient()
    client.set_source(Source.LIVE_RF, None)      # None: the first free device, or a serial number
    client.set_receiver(ReceiverConfig(center_hz=100e6, sample_rate=2e6))
    client.start()
    update = client.poll()                       # call it regularly
    client.close()
```

| Command | Effect |
|---|---|
| `set_source(source, argument)` | stops, then selects. `argument` is a serial number or the file of a recording |
| `list_devices()` | the answer arrives in `Update.devices` |
| `start()`, `stop()` | a second start or stop has no effect |
| `set_receiver(ReceiverConfig)` | also while running. Values that the device does not accept are adjusted and reported (`SETTINGS_ADJUSTED`) |
| `set_analysis(AnalysisConfig)` | also while running |
| `reset_hold()`, `start_recording(path)`, `stop_recording()` | |
| `close()` | returns `True` if the engine ended by itself |

## Data

- `Status`: `source`, `state` (`STOPPED`, `STARTING`, `STREAMING`, `RECONNECTING`, `ERROR`), `device`, `driver` (with the API version), `receiver`, `analysis`, `bandwidth_khz` in use, `recording`, `replay_origin`, `reconnect_attempts`.
- `SpectrumFrame`: `trace_db`, `peak_hold_db` (`float32`, lowest frequency first), `measurements`, `meta`. `meta.frequencies()` gives the axis.
- `WaterfallFrame`: one line of at most 2048 columns; each column keeps its highest bin.
- `FrameMeta.time_utc` is the clock of the computer when the last sample arrived. It is not a hardware time stamp.
- `FrameMeta.incomplete`: samples are missing before or inside the frame. `overload` comes from the device, `clipping` from the samples.
- `Performance`: received, lost and skipped samples, buffer use, callback time, processing time, latency, processor and memory use. *Lost* means missing against our will. *Skipped* means left out on purpose because the analysis was too slow.
- `Notification`: `code`, `severity`, `params`, `detail`. `gsmr_rf.texts.explain(notification, "he")` gives the sentence for the user.
- Markers and cursors for any frame: `gsmr_rf.measure`.

## What S6 has to do

1. Make `gsmr_rf` importable and add it to the packages that its architecture test allows. The engine uses `multiprocessing`; that stays inside `gsmr_rf`.
2. Call `multiprocessing.freeze_support()` as the first statement of its main module. Without it a packaged program opens a second window instead of an engine.
3. Collect `gsmr_rf` in its PyInstaller file.
4. Keep live results out of the project database, whose schema requires `synthetic = 1`. The panel stores nothing by itself.
5. Keep the source label visible wherever a frame or a picture of it is shown.

`RadioAdapter` of S6 is a function of seed and time. It fits simulated scenes and cannot describe a device that is running, so this contract stands beside it and does not replace it.

## Compatibility

Fields may be added within a version. If a field is removed or changes its meaning, `CONTRACT_VERSION` increases. A test keeps this page and the code on the same version.
