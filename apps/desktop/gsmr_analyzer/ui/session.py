"""State shared by all panels: the running source or the opened experiment, the selection, and the recording.

The session knows sources only through ``SourceRunner`` and ``ReplaySource``. It never starts a source that the user did not
choose; when a source fails, the panels stay empty and show why.
"""

from __future__ import annotations

import bisect
import time
from collections import Counter
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal

from .. import __version__
from ..core.events import Event
from ..core.scenarios import SCENARIOS, LabParams
from ..core.stats import Stats
from ..sources.base import FINAL, Mode, Origin
from ..sources.lab import FEED_NAME, LAB_SCENARIO, LabFeedSource
from ..sources.replay import ReplaySource
from ..sources.rf import DEVICES, LiveRfSource
from ..sources.runner import SourceRunner, Status
from ..sources.simulation import SimulationSource
from ..storage.service import StorageService

STOPPED, RUNNING, PAUSED = "STOPPED", "RUNNING", "PAUSED"
SPEEDS = (0.25, 0.5, 1.0, 2.0, 5.0, 10.0)
DEFAULT_LIMIT = 100_000
WRITE_EVERY_MS = 500
MAX_PICTURES = 32  # spectra kept for a slow picture rate
ORIGIN_OF_MODE = {Mode.SIMULATION: Origin.SIMULATED, Mode.LAB_LIVE: Origin.LAB_GENERATED, Mode.LIVE_RF: Origin.MEASURED,
                  Mode.REPLAY: Origin.REPLAYED}  # fmt: skip


class Session(QObject):
    reset = Signal()  # events were replaced
    added = Signal(list)
    trimmed = Signal(int)  # the oldest n events left the buffer
    state_changed = Signal()
    link_changed = Signal()  # connection state of the source, or its reason
    time_changed = Signal(float)
    frame = Signal(object)  # SpectrumFrame
    terminals = Signal(list)
    selected = Signal(object)  # Event or None
    marks_changed = Signal(int)
    recording_changed = Signal()
    saved = Signal(str)
    failed = Signal(str)

    def __init__(self, storage: StorageService, limit: int = DEFAULT_LIMIT, folder: Path | None = None):
        super().__init__()
        self.storage, self.limit = storage, limit
        self.feed_path = (folder or Path()) / "lab-feed" / FEED_NAME
        self.factories = {
            Mode.SIMULATION: lambda: SimulationSource(self.scenario, self.seed, self.params, self.speed),
            Mode.LAB_LIVE: lambda: LabFeedSource(self.feed_path),
            Mode.LIVE_RF: lambda: LiveRfSource(next(iter(DEVICES.values()))() if DEVICES else None),
        }
        self.mode, self.state = Mode.SIMULATION, STOPPED
        self._mode_before = Mode.SIMULATION
        self.runner: SourceRunner | None = None
        self.replay: ReplaySource | None = None
        self.status = Status()
        self.display_ms = 0.0  # time the panels needed for the slowest recent delivery
        self.events: list[Event] = []
        self.dropped = 0  # events that left the memory because of its limit, not lost by a source
        self.stats = Stats()
        self.channel_counts: Counter = Counter()
        self.channel_last: dict[int, Event] = {}
        self.marks: dict[int, tuple[bool, str]] = {}
        self.scenario = "NORMAL"
        self.seed = SCENARIOS["NORMAL"].seed
        self.params = SCENARIOS["NORMAL"].params
        self.speed = 1.0
        self.t_ms = 0.0
        self.current: Event | None = None
        self.experiment: dict | None = None  # the stored experiment that marks are written to
        self.recording: dict | None = None
        self._unwritten: list[Event] = []
        self._last_write = 0.0
        self.position = 0  # number of events already played in a replay
        self._clock, self._picture_clock = QTimer(self), QTimer(self)
        self._clock.timeout.connect(self._tick)
        self._picture_clock.timeout.connect(self._show_pictures)
        self.set_refresh(30, 25)
        self._pictures: list = []
        self._last_tick = 0.0
        self._last_follow = 0.0

    # ---- mode, source, provenance
    @property
    def live(self) -> bool:
        """Data arrives from a running source, in contrast to a stored experiment."""
        return self.mode != Mode.REPLAY

    @property
    def source(self):
        return self.runner.source if self.runner else None

    @property
    def origin(self) -> Origin:
        """Provenance of what is on screen."""
        return ORIGIN_OF_MODE[self.mode]

    def provenance(self, event: Event) -> str:
        return event.origin if self.live else Origin.REPLAYED

    @property
    def shown_scenario(self) -> str:
        """Scenario of the events on screen; empty for a measurement."""
        if self.replay:
            return self.replay.meta["scenario"]
        return {Mode.SIMULATION: self.scenario, Mode.LAB_LIVE: LAB_SCENARIO}.get(self.mode, "")

    @property
    def can_record(self) -> bool:
        """Measurements are never stored, see ADR-0007."""
        return self.mode in (Mode.SIMULATION, Mode.LAB_LIVE)

    def set_mode(self, mode: Mode) -> None:
        """Change to another live source. It starts only with ``start``. A replay begins with ``open_experiment``."""
        if mode == Mode.REPLAY:
            raise ValueError("open an experiment instead")
        if mode != self.mode:
            self._clear(mode)
            self.state_changed.emit()

    def set_refresh(self, events_hz: int, pictures_hz: int) -> None:
        """How often the panels are updated. It does not change how often a source is read."""
        self._clock.setInterval(round(1000 / events_hz))
        self._picture_clock.setInterval(round(1000 / pictures_hz))

    # ---- running
    def choose(self, scenario: str) -> None:
        """Select a scenario and load its default controls. Does not touch a running simulation."""
        s = SCENARIOS[scenario]
        self.scenario, self.seed, self.params = scenario, s.seed, s.params
        self.state_changed.emit()

    def start(self) -> None:
        if self.state == PAUSED:
            self.state = RUNNING
            if self.live:
                self.runner.pause(False)
            self._run_clock()
        elif self.state == STOPPED:
            if not self.live:
                if not self.events:
                    return
                if self.position >= len(self.events):
                    self._place(self.span[0])
                self.state = RUNNING
                self._run_clock()
            else:
                self.start_live()
        self.state_changed.emit()

    def start_live(self) -> None:
        self._clear(self.mode)
        self.state = RUNNING
        self.runner = SourceRunner(self.factories[self.mode]())
        self.runner.start()
        self._set_status(self.runner.status())
        self._run_clock()
        self.state_changed.emit()

    def pause(self) -> None:
        if self.state != RUNNING or not self.can_pause:
            return
        self.state = PAUSED
        if self.live:
            self.runner.pause(True)
            self._collect()
        self._stop_clock()
        self.state_changed.emit()

    @property
    def can_pause(self) -> bool:
        return not self.live or bool(self.runner and self.runner.source.info.can_pause)

    def stop(self) -> None:
        if self.state == STOPPED:
            return
        self._end_runner()
        self._stop_clock()
        self.state = STOPPED
        self.stop_recording()
        if not self.live and self.events:
            self._place(self.span[0])
        self.state_changed.emit()

    def _end_runner(self) -> None:
        if self.runner and self.state != STOPPED:
            self.runner.stop(2.0)
            self._collect()

    def set_speed(self, speed: float) -> None:
        self.speed = speed
        if isinstance(self.source, SimulationSource):
            self.source.speed = speed
        self.state_changed.emit()

    def set_params(self, params: LabParams) -> None:
        self.params = params
        if isinstance(self.source, SimulationSource):
            self.source.params = params

    def leave_replay(self) -> None:
        if not self.live:
            self._clear(self._mode_before)
            self.state_changed.emit()

    def _clear(self, mode: Mode) -> None:
        self._end_runner()
        self._clock.stop()
        self._picture_clock.stop()
        self.stop_recording()
        if self.live:
            self._mode_before = self.mode
        self.mode, self.state = mode, STOPPED
        self.runner, self.replay, self._pictures, self.display_ms = None, None, [], 0.0
        self.events, self.dropped, self.stats, self.marks = [], 0, Stats(), {}
        self.channel_counts, self.channel_last = Counter(), {}
        self.experiment, self.position, self.t_ms = None, 0, 0.0
        self.select(None)
        self.reset.emit()
        self.terminals.emit([])
        self.time_changed.emit(0.0)
        self._set_status(Status())

    def _run_clock(self) -> None:
        self._last_tick = time.perf_counter()
        self._clock.start()
        self._picture_clock.start()

    def _stop_clock(self) -> None:
        self._clock.stop()
        self._picture_clock.stop()
        self._show_pictures()

    def _tick(self) -> None:
        now = time.perf_counter()
        elapsed, self._last_tick = (now - self._last_tick) * 1000, now
        if self.live:
            self._collect()
        else:
            self._play(min(elapsed, 500) * self.speed)

    def _collect(self) -> None:
        begin = time.perf_counter()
        ended = self.runner.status().link in FINAL  # asked before the last events are taken
        delivery = self.runner.collect()
        if delivery.events:
            self._take(delivery.events)
        self._pictures = (self._pictures + delivery.frames)[-MAX_PICTURES:]
        if delivery.terminals is not None:
            self.terminals.emit(delivery.terminals)
        if delivery.t_ms > self.t_ms:
            self.t_ms = delivery.t_ms
            self.time_changed.emit(self.t_ms)
        self._write()
        self.display_ms = max(self.display_ms * 0.98, (time.perf_counter() - begin) * 1000)
        self._set_status(self.runner.status())
        if ended and self.state == RUNNING:
            self._stop_clock()
            self.state = STOPPED
            self.stop_recording()
            self.state_changed.emit()

    def _set_status(self, status: Status) -> None:
        old, self.status = self.status, status
        if (old.link, old.reason, old.detail) != (status.link, status.reason, status.detail):
            self.link_changed.emit()

    def _show_pictures(self) -> None:
        if self.replay:
            frame = self.replay.frame(self.t_ms, self.position)
            if frame is not None:
                self.frame.emit(frame)
                self.terminals.emit(self.replay.terminals(self.t_ms))
            return
        pictures, self._pictures = self._pictures, []
        for frame in pictures:
            self.frame.emit(frame)

    def _take(self, batch: list[Event]) -> None:
        self.events += batch
        self.stats.add(batch)
        for e in batch:
            if e.channel:
                self.channel_counts[e.channel] += 1
                self.channel_last[e.channel] = e
        if self.recording is not None:
            self._unwritten += batch
        self.added.emit(batch)
        if len(self.events) > self.limit * 1.1:
            n = len(self.events) - self.limit
            for e in self.events[:n]:
                self.marks.pop(e.no, None)
            del self.events[:n]
            self.dropped += n
            self.trimmed.emit(n)

    # ---- selection, bookmarks, notes
    def select(self, event: Event | None) -> None:
        if event is not self.current:
            self.current = event
            self.selected.emit(event)

    def find(self, no: int) -> Event | None:
        i = bisect.bisect_left(self.events, no, key=lambda e: e.no)
        return self.events[i] if i < len(self.events) and self.events[i].no == no else None

    def related(self, event: Event, most: int = 12) -> list[Event]:
        """Other events of the same exchange, near the event in time."""
        if not event.txn:
            return []
        i = bisect.bisect_left(self.events, event.no, key=lambda e: e.no)
        near = self.events[max(0, i - 3000) : i + 3000]
        found = [e for e in near if e.txn == event.txn and e is not event]
        found.sort(key=lambda e: abs(e.no - event.no))
        return sorted(found[:most], key=lambda e: e.no)

    def set_mark(self, no: int, bookmark: bool, note: str) -> None:
        if bookmark or note:
            self.marks[no] = (bookmark, note)
        else:
            self.marks.pop(no, None)
        target = self.recording or self.experiment
        if target is not None:
            self._write(force=True)
            self.storage.run(lambda store: store.set_mark(target["id"], no, bookmark, note), on_error=self._storage_error)
        self.marks_changed.emit(no)

    # ---- recording and saving
    def _description(self) -> dict:
        """What a stored experiment says about its source."""
        if self.mode == Mode.LAB_LIVE:
            sessions = self.source.sessions if self.source else []
            return {"scenario": LAB_SCENARIO, "seed": 0, "adapter": "none", "log": [(0.0, {})], "origin": Origin.LAB_GENERATED,
                    "declaration": list(sessions)}  # fmt: skip
        log = (self.source.params_log() if self.source else None) or [(0.0, self.params.as_dict())]
        return {"scenario": self.scenario, "seed": self.seed, "adapter": "illustrative", "log": log, "origin": Origin.SIMULATED,
                "declaration": []}  # fmt: skip

    @staticmethod
    def _create(store, name: str, d: dict) -> int:
        return store.create(name, d["scenario"], d["seed"], d["adapter"], __version__, d["log"], d["origin"], d["declaration"])

    def start_recording(self, name: str) -> None:
        if self.recording is not None or not self.can_record:
            return
        if self.state == STOPPED:
            self.start_live()
        elif self.state == RUNNING:
            self._collect()  # events that already exist belong to the time before the recording
        record, description = {"id": None, "name": name}, self._description()

        def create(store):
            record["id"] = self._create(store, name, description)

        self.storage.run(create, on_error=self._recording_failed)
        self.recording, self._unwritten, self._last_write = record, [], time.perf_counter()
        self.recording_changed.emit()

    def stop_recording(self) -> None:
        if self.recording is None:
            return
        self._write(force=True)
        record, self.recording = self.recording, None
        d = self._description()
        self.storage.run(lambda store: store.finish(record["id"], d["log"], d["declaration"]), lambda _: self.saved.emit(record["name"]), self._storage_error)
        if self.live:
            self.experiment = record
        self.recording_changed.emit()

    def save(self, name: str) -> None:
        """Store the events that are in the buffer now."""
        if not self.can_record:
            return
        events, marks, description = list(self.events), dict(self.marks), self._description()
        record = {"id": None, "name": name}

        def work(store):
            record["id"] = self._create(store, name, description)
            for i in range(0, len(events), 5000):
                store.append(record["id"], events[i : i + 5000])
            store.set_marks(record["id"], marks)
            store.finish(record["id"])

        def done(_):
            if self.recording is None and self.events and events and self.events[-1] is events[-1]:
                self.experiment = record
            self.saved.emit(name)

        self.storage.run(work, done, self._storage_error)

    def _write(self, force: bool = False) -> None:
        if self.recording is None or not self._unwritten:
            return
        now = time.perf_counter()
        if force or (now - self._last_write) * 1000 >= WRITE_EVERY_MS:
            batch, self._unwritten, self._last_write, record = self._unwritten, [], now, self.recording
            self.storage.run(lambda store: store.append(record["id"], batch), on_error=self._recording_failed)

    def _recording_failed(self, error: Exception) -> None:
        self.recording, self._unwritten = None, []
        self.recording_changed.emit()
        self._storage_error(error)

    def _storage_error(self, error: Exception) -> None:
        self.failed.emit(f"{type(error).__name__}: {error}")

    # ---- replay
    def open_experiment(self, experiment: int) -> None:
        self.storage.run(lambda store: ReplaySource.load(store, experiment), self._opened, self._storage_error)

    def _opened(self, replay: ReplaySource) -> None:
        self._clear(Mode.REPLAY)
        self.replay = replay
        self.events, self.marks, self.stats, self.experiment = replay.events, replay.marks, replay.stats, replay.meta
        if replay.meta["scenario"] in SCENARIOS:
            self.scenario, self.seed = replay.meta["scenario"], replay.meta["seed"]
        self.reset.emit()
        if self.events:
            self._place(self.span[0])
        self.state_changed.emit()

    @property
    def span(self) -> tuple[int, int]:
        """First and last time of the opened experiment."""
        return self.replay.span if self.replay else (0, 0)

    def _play(self, step_ms: float) -> None:
        end = self.span[1]
        self._place(min(self.t_ms + step_ms, end))
        if self.t_ms >= end:
            self._stop_clock()
            self.state = STOPPED
            self.state_changed.emit()

    def seek(self, t_ms: float) -> None:
        if self.replay and self.events:
            first, last = self.span
            self._place(min(max(t_ms, first), last), follow=True)

    def seek_to(self, event: Event) -> None:
        """Move the replay position to an event of the opened experiment."""
        if self.replay and self.events:
            self._place(event.t_ms, index=event.no - self.events[0].no)

    def step(self, by: int) -> None:
        """Go to the previous or next event. Playback is paused."""
        if not self.replay or not self.events:
            return
        if self.state == RUNNING:
            self.pause()
        i = self.current_index()
        i = min(max(i + by, 0), len(self.events) - 1)
        self._place(self.events[i].t_ms, index=i)

    def current_index(self) -> int:
        """Index of the event at the replay position. Events at the same time are told apart by the selection."""
        i = max(0, self.position - 1)
        if self.current is not None and self.current.t_ms == self.t_ms:
            j = self.current.no - self.events[0].no
            if 0 <= j < len(self.events) and self.events[j] is self.current:
                return j
        return i

    def _place(self, t_ms: float, index: int | None = None, follow: bool | None = None) -> None:
        self.t_ms = float(t_ms)
        self.position = self.replay.position(self.t_ms)
        self.channel_counts, self.channel_last = self.replay.channels(self.position)
        self.params = self.replay.params_at(self.t_ms) or self.params
        now = time.perf_counter()
        if index is not None or follow or self.state != RUNNING or now - self._last_follow > 0.1:
            self._last_follow = now
            self.select(self.events[self.position - 1 if index is None else index] if self.position else None)
        if self.state != RUNNING:
            self._show_pictures()
        self.time_changed.emit(self.t_ms)

    def close(self) -> None:
        self._end_runner()
        self._clock.stop()
        self._picture_clock.stop()
        self.stop_recording()
