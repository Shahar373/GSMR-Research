"""State shared by all panels: the running simulation or the opened experiment, the selection, and the recording."""

from __future__ import annotations

import bisect
import time
from collections import Counter

import numpy as np
from PySide6.QtCore import QObject, QTimer, Signal

from .. import __version__
from ..core.events import Event
from ..core.radio import ADAPTERS, activity_at
from ..core.scenarios import CELLS, SCENARIOS, LabParams
from ..core.stats import Stats, stats_of
from ..storage.service import StorageService
from .worker import SimulationThread, TerminalView

LIVE, REPLAY = "LIVE", "REPLAY"
STOPPED, RUNNING, PAUSED = "STOPPED", "RUNNING", "PAUSED"
SPEEDS = (0.25, 0.5, 1.0, 2.0, 5.0, 10.0)
DEFAULT_LIMIT = 100_000
WRITE_EVERY_MS = 500


class Session(QObject):
    reset = Signal()  # events were replaced
    added = Signal(list)
    trimmed = Signal(int)  # the oldest n events left the buffer
    state_changed = Signal()
    time_changed = Signal(float)
    frame = Signal(object)  # SpectrumFrame
    terminals = Signal(list)
    selected = Signal(object)  # Event or None
    marks_changed = Signal(int)
    recording_changed = Signal()
    saved = Signal(str)
    failed = Signal(str)

    def __init__(self, storage: StorageService, limit: int = DEFAULT_LIMIT):
        super().__init__()
        self.storage, self.limit = storage, limit
        self.sim = SimulationThread()
        self.mode, self.state = LIVE, STOPPED
        self.events: list[Event] = []
        self.dropped = 0
        self.stats = Stats()
        self.channel_counts: Counter = Counter()
        self.channel_last: dict[int, Event] = {}
        self.marks: dict[int, tuple[bool, str]] = {}
        self.scenario = "NORMAL"
        self.seed = SCENARIOS["NORMAL"].seed
        self.params = SCENARIOS["NORMAL"].params
        self.speed = 1.0
        self.t_ms = 0.0
        self.waiting = False
        self.current: Event | None = None
        self.experiment: dict | None = None  # the stored experiment that marks are written to
        self.recording: dict | None = None
        self._unwritten: list[Event] = []
        self._last_write = 0.0
        self._radio = None
        self._times = np.zeros(0, np.int64)
        self._channels = np.zeros(0, np.int64)
        self.position = 0  # number of events already played in a replay
        self._clock = QTimer(self)
        self._clock.setInterval(33)
        self._clock.timeout.connect(self._tick)
        self._last_tick = 0.0
        self._last_follow = 0.0

    # ---- live simulation
    def choose(self, scenario: str) -> None:
        """Select a scenario and load its default controls. Does not touch a running simulation."""
        s = SCENARIOS[scenario]
        self.scenario, self.seed, self.params = scenario, s.seed, s.params
        self.state_changed.emit()

    def start(self) -> None:
        if self.state == PAUSED:
            self.state = RUNNING
            if self.mode == LIVE:
                self.sim.worker.set_running(True)
            self._run_clock()
        elif self.state == STOPPED:
            if self.mode == REPLAY and self.events:
                if self.position >= len(self.events):
                    self._place(self._times[0])
                self.state = RUNNING
                self._run_clock()
            else:
                self.start_live()
        self.state_changed.emit()

    def start_live(self) -> None:
        self._clear(LIVE)
        self.state = RUNNING
        self.sim.worker.start(self.scenario, self.seed, self.params, self.speed)
        self._run_clock()
        self.state_changed.emit()

    def pause(self) -> None:
        if self.state != RUNNING:
            return
        if self.mode == LIVE:
            self.sim.worker.set_running(False)
            self._collect()
        self._clock.stop()
        self.state = PAUSED
        self.state_changed.emit()

    def stop(self) -> None:
        if self.state == STOPPED:
            return
        if self.mode == LIVE:
            self.sim.worker.halt()
            self._collect()
        self._clock.stop()
        self.state = STOPPED
        self.stop_recording()
        if self.mode == REPLAY and len(self._times):
            self._place(self._times[0])
        self.state_changed.emit()

    def set_speed(self, speed: float) -> None:
        self.speed = speed
        self.sim.worker.set_speed(speed)
        self.state_changed.emit()

    def set_params(self, params: LabParams) -> None:
        self.params = params
        if self.mode == LIVE:
            self.sim.worker.set_params(params)

    def leave_replay(self) -> None:
        if self.mode == REPLAY:
            self._clear(LIVE)
            self.state_changed.emit()

    def _clear(self, mode: str) -> None:
        self._clock.stop()
        self.sim.worker.halt()
        self.stop_recording()
        self.mode, self.state = mode, STOPPED
        self.events, self.dropped, self.stats, self.marks = [], 0, Stats(), {}
        self.channel_counts, self.channel_last = Counter(), {}
        self.experiment, self._radio, self.position, self.t_ms = None, None, 0, 0.0
        self.select(None)
        self.reset.emit()
        self.time_changed.emit(0.0)

    def _run_clock(self) -> None:
        self._last_tick = time.perf_counter()
        self._clock.start()

    def _tick(self) -> None:
        now = time.perf_counter()
        elapsed, self._last_tick = (now - self._last_tick) * 1000, now
        if self.mode == LIVE:
            self._collect()
        else:
            self._play(min(elapsed, 500) * self.speed)

    def _collect(self) -> None:
        packet = self.sim.worker.collect()
        self.waiting = packet.waiting
        if packet.events:
            self._take(packet.events)
        for frame in packet.frames:
            self.frame.emit(frame)
        if packet.frames:
            self.t_ms = packet.t_ms
            self.terminals.emit(packet.terminals)
            self.time_changed.emit(self.t_ms)
        self._write()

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
    def start_recording(self, name: str) -> None:
        if self.recording is not None or self.mode != LIVE:
            return
        record = {"id": None, "name": name}
        scenario, seed, log = self.scenario, self.seed, self.sim.worker.params_log() or [(0.0, self.params.as_dict())]
        if self.state == STOPPED:
            log = [(0.0, self.params.as_dict())]

        def create(store):
            record["id"] = store.create(name, scenario, seed, "illustrative", __version__, log)

        if self.state == STOPPED:
            self.start_live()
        elif self.state == RUNNING:
            self._collect()  # events that already exist belong to the time before the recording
        self.storage.run(create, on_error=self._recording_failed)
        self.recording, self._unwritten, self._last_write = record, [], time.perf_counter()
        self.recording_changed.emit()

    def stop_recording(self) -> None:
        if self.recording is None:
            return
        self._write(force=True)
        record, self.recording = self.recording, None
        log = self.sim.worker.params_log() or None
        self.storage.run(lambda store: store.finish(record["id"], log), lambda _: self.saved.emit(record["name"]), self._storage_error)
        if self.mode == LIVE:
            self.experiment = record
        self.recording_changed.emit()

    def save(self, name: str) -> None:
        """Store the events that are in the buffer now."""
        events, marks, log = list(self.events), dict(self.marks), self._params_log()
        scenario, seed, record = self.scenario, self.seed, {"id": None, "name": name}

        def work(store):
            record["id"] = store.create(name, scenario, seed, "illustrative", __version__, log)
            for i in range(0, len(events), 5000):
                store.append(record["id"], events[i : i + 5000])
            store.set_marks(record["id"], marks)
            store.finish(record["id"])

        def done(_):
            if self.recording is None and self.events and events and self.events[-1] is events[-1]:
                self.experiment = record
            self.saved.emit(name)

        self.storage.run(work, done, self._storage_error)

    def _params_log(self) -> list:
        log = self._radio.log if self._radio is not None else self.sim.worker.params_log()
        return log or [(0.0, self.params.as_dict())]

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
        def work(store):
            meta, events, marks = store.load(experiment)
            if meta["scenario"] not in SCENARIOS or meta["adapter"] not in ADAPTERS or not meta["synthetic"]:
                raise ValueError(f"unknown scenario or model: {meta['scenario']}, {meta['adapter']}")
            radio = ADAPTERS[meta["adapter"]](SCENARIOS[meta["scenario"]], meta["seed"])
            first = LabParams.from_dict(meta["params_log"][0][1])
            radio.set_params(0.0, first)
            radio.load_log(meta["params_log"][1:])
            return meta, events, marks, radio, stats_of(events)

        self.storage.run(work, self._opened, self._storage_error)

    def _opened(self, result) -> None:
        meta, events, marks, radio, stats = result
        self._clear(REPLAY)
        self.events, self.marks, self.stats, self._radio = events, marks, stats, radio
        self.experiment, self.scenario, self.seed = meta, meta["scenario"], meta["seed"]
        self.params = radio.params_at(events[0].t_ms if events else 0)
        self._times = np.fromiter((e.t_ms for e in events), np.int64, len(events))
        self._channels = np.fromiter((e.channel for e in events), np.int64, len(events))
        self._terminal_count = SCENARIOS[self.scenario].terminals
        self.reset.emit()
        if events:
            self._place(self._times[0])
        self.state_changed.emit()

    @property
    def span(self) -> tuple[int, int]:
        """First and last time of the opened experiment."""
        return (int(self._times[0]), int(self._times[-1])) if self.mode == REPLAY and len(self._times) else (0, 0)

    def _play(self, step_ms: float) -> None:
        end = self.span[1]
        self._place(min(self.t_ms + step_ms, end))
        if self.t_ms >= end:
            self._clock.stop()
            self.state = STOPPED
            self.state_changed.emit()

    def seek(self, t_ms: float) -> None:
        if self.mode == REPLAY and len(self._times):
            first, last = self.span
            self._place(min(max(t_ms, first), last), follow=True)

    def seek_to(self, event: Event) -> None:
        """Move the replay position to an event of the opened experiment."""
        if self.mode == REPLAY and self.events:
            self._place(event.t_ms, index=event.no - self.events[0].no)

    def step(self, by: int) -> None:
        """Go to the previous or next event. Playback is paused."""
        if self.mode != REPLAY or not self.events:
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
        self.position = int(np.searchsorted(self._times, self.t_ms, side="right"))
        self.channel_counts = Counter(dict(enumerate(np.bincount(self._channels[: self.position], minlength=16).tolist())))
        activity = activity_at(self.events, self.t_ms, max(0, self.position - 400), self.position)
        self.channel_last = {}
        for e in self.events[max(0, self.position - 400) : self.position]:
            if e.channel:
                self.channel_last[e.channel] = e
        self.params = self._radio.params_at(self.t_ms)
        now = time.perf_counter()
        if index is not None or follow or self.state != RUNNING or now - self._last_follow > 0.1:
            self._last_follow = now
            self.select(self.events[self.position - 1 if index is None else index] if self.position else None)
        self.frame.emit(self._radio.frame(self.t_ms, activity))
        self.terminals.emit(self._replay_terminals())
        self.time_changed.emit(self.t_ms)

    def _replay_terminals(self) -> list[TerminalView]:
        views = []
        for i in range(self._terminal_count):
            link = self._radio.link(i, self.t_ms)
            snr = link.snr(link.cell)
            views.append(TerminalView(f"SIM-TRAIN-{i + 1:02d}", CELLS[link.cell] if snr > 0 else "", snr, snr > 0))
        return views

    def close(self) -> None:
        self._clock.stop()
        if self.state != STOPPED and self.mode == LIVE:
            self.sim.worker.halt()
            self._collect()
        self.stop_recording()
        self.sim.close()

