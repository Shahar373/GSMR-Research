"""The measurement engine: a source, a ring, the analysis thread, and supervision of the device.

``Engine`` is used from one control thread, which calls ``handle`` for commands and ``tick`` regularly. Results collect in
``outbox``. The class knows nothing about processes or windows; ``service`` and ``client`` add those.
"""

from __future__ import annotations

import logging
import threading
import time
from collections import deque
from dataclasses import replace

import numpy as np

from .api import AnalysisConfig, Notification, Performance, ReceiverConfig, RfError, Severity, Source, SpectrumFrame, State, Status, WaterfallFrame
from .processor import DeviceState, Processor, Result
from .recording import Recorder, Recording
from .ring import Ring
from .sources.sdrplay import SdrplaySource
from .sources.simulation import SimulationSource
from .sysmon import CpuMeter, memory_mb

log = logging.getLogger(__name__)

RING_SAMPLES = 1 << 22  # 0.4 s at 10 MS/s; 16 MB
RECONNECT_EVERY_S = 2.0
REPORT_EVERY_S = 0.5
MAX_ROWS = 256
MAX_NEWS = 200


class Outbox:
    """Holds the newest spectrum, a limited number of waterfall lines, and limited news. Writers never wait for a reader."""

    def __init__(self):
        self._lock = threading.Lock()
        self.ready = threading.Event()
        self.replaced = 0
        self._spectrum: SpectrumFrame | None = None
        self._rows: deque = deque(maxlen=MAX_ROWS)
        self._news: deque = deque(maxlen=MAX_NEWS)
        self._latest: dict = {}

    def frame(self, spectrum: SpectrumFrame, row: WaterfallFrame) -> None:
        with self._lock:
            self.replaced += self._spectrum is not None
            self._spectrum = spectrum
            self._rows.append(row)
        self.ready.set()

    def news(self, item) -> None:
        """Every item counts: notifications and lists of devices."""
        with self._lock:
            self._news.append(item)
        self.ready.set()

    def latest(self, item) -> None:
        """Only the newest object of a type counts: status and performance."""
        with self._lock:
            self._latest[type(item)] = item
        self.ready.set()

    def drop_frames(self) -> None:
        with self._lock:
            self._spectrum = None
            self._rows.clear()

    def take(self) -> list:
        with self._lock:
            items = [*self._latest.values(), *self._news, *self._rows]
            if self._spectrum is not None:
                items.append(self._spectrum)
            self._latest, self._spectrum = {}, None
            self._news.clear()
            self._rows.clear()
            self.ready.clear()
        return items


class Engine:
    def __init__(self, library: str | None = None, allow_untested_api: bool = False, ring_samples: int = RING_SAMPLES):
        self.outbox = Outbox()
        self.library, self.allow_untested_api = library, allow_untested_api
        self.kind, self.serial, self.replay_path = Source.SIMULATION, None, None
        self.receiver, self.analysis = ReceiverConfig(), AnalysisConfig()
        self.state, self._since = State.STOPPED, time.time()
        self.device_state = DeviceState()
        self.ring = Ring(ring_samples)
        self.processor = Processor(self.ring, self.analysis, self.device_state)
        self.recorder: Recorder | None = None
        self.attempts = 0
        self._source: SdrplaySource | SimulationSource | None = None
        self._live: SdrplaySource | None = None  # kept while stopped, for the list of devices
        self._replay: Recording | None = None
        self._thread: threading.Thread | None = None
        self._halt = threading.Event()
        self._processor_lock = threading.Lock()
        self._next_attempt = self._next_report = 0.0
        self._cpu = CpuMeter()
        self._reset_counters()
        self._report_status()

    # ---- commands
    def handle(self, name: str, *arguments) -> None:
        method = getattr(self, f"do_{name}", None)
        if method is None:
            raise ValueError(f"unknown command {name}")
        try:
            method(*arguments)
        except RfError as e:
            self._notify(e.code, Severity.ERROR, e.detail, **e.params)
        self._report_status()

    def do_set_source(self, kind: Source, argument: str | None = None) -> None:
        """Choose where data come from. ``argument`` is a serial number for LIVE RF and a file for REPLAY."""
        self.do_stop()
        self.kind = Source(kind)
        self.serial = argument if self.kind is Source.LIVE_RF else None
        self.replay_path = argument if self.kind is Source.REPLAY else None
        self.outbox.drop_frames()

    def do_list_devices(self) -> None:
        live = self._live_source()
        try:
            devices = live.list_devices()
        except RfError:
            self.outbox.news([])
            raise
        finally:
            if not live.streaming:
                live.close()
        self.outbox.news(devices)

    def do_start(self) -> None:
        if self.state in (State.STARTING, State.STREAMING, State.RECONNECTING):
            return
        self.attempts = 0
        self._set_state(State.STARTING)
        self._reset_counters()
        self.outbox.drop_frames()
        with self._processor_lock:
            self.processor.restart()
        try:
            if self.kind is Source.REPLAY:
                if not self.replay_path:
                    raise RfError("REPLAY_FILE", "no file was chosen", path="")
                self._replay = Recording(self.replay_path)
                self._run(self._play)
            else:
                self._source = self._live_source() if self.kind is Source.LIVE_RF else SimulationSource(self.ring, self.device_state)
                self._begin()
        except BaseException:
            # There is deliberately no other source to fall back to.
            self._end()
            self._set_state(State.ERROR)
            raise
        self._set_state(State.STREAMING)

    def do_stop(self) -> None:
        self.do_stop_recording()
        self._end()
        if self.state is not State.STOPPED:
            self._set_state(State.STOPPED)

    def do_set_receiver(self, config: ReceiverConfig) -> None:
        wanted, before = config, self.receiver
        self.receiver = config
        if self.state is not State.STREAMING or self._source is None:
            return
        try:
            self.receiver = self._source.apply(config)
        except RfError:
            self.receiver = before
            if not self._source.streaming:
                self._lose(RfError("DEVICE_LOST", "the stream did not start again after a change of settings"))
            raise
        self._tell_adjusted(wanted)

    def do_set_analysis(self, config: AnalysisConfig) -> None:
        with self._processor_lock:
            self.processor.configure(config)
            self.analysis = self.processor.config

    def do_reset_hold(self) -> None:
        with self._processor_lock:
            self.processor.reset_hold()
            self._replay_hold = None

    def do_start_recording(self, path: str) -> None:
        self.do_stop_recording()
        if self.kind is Source.REPLAY or self.state is not State.STREAMING:
            raise RfError("RECORDING_FAILED", "recording needs a running measurement", path=path)
        self.recorder = Recorder(path, self.kind)

    def do_stop_recording(self) -> None:
        recorder, self.recorder = self.recorder, None
        if recorder:
            recorder.close()
            if recorder.error:
                self._notify("RECORDING_FAILED", Severity.ERROR, recorder.error, path=str(recorder.path))
            self._notify("RECORDING_SAVED", Severity.INFO, path=str(recorder.path), frames=recorder.written, left_out=recorder.left_out)

    def close(self) -> None:
        try:
            self.do_stop()
        finally:
            if self._live:
                self._live.close()

    # ---- running
    def _live_source(self) -> SdrplaySource:
        if self._live is None:
            self._live = SdrplaySource(self.ring, self.device_state, None, self.library, self.allow_untested_api)
        if not self._live.streaming:
            self._live.serial = self.serial
        return self._live

    def _begin(self) -> None:
        wanted = self.receiver
        self.receiver = self._source.start(self.receiver)
        self._tell_adjusted(wanted)
        self._run(self._analyse)

    def _run(self, target) -> None:
        self._halt.clear()
        self._thread = threading.Thread(target=target, name="rf-analysis", daemon=True)
        self._thread.start()

    def _end(self) -> None:
        self._halt.set()
        if self._source:
            self._source.stop()
            self._keep_counters()
        if self._thread:
            self._thread.join(10)
            if self._thread.is_alive():
                log.error("the analysis thread did not stop")
            self._thread = None
        if self._replay:
            self._replay.close()
            self._replay = None
        self._source = None
        # Nothing of this run may appear in the next one.
        self.ring.advance(self.ring.available)
        self.ring.segment()
        with self._processor_lock:
            self.processor.info = None

    def _analyse(self) -> None:
        while not self._halt.is_set():
            try:
                with self._processor_lock:
                    result = self.processor.step()
                    more = self.ring.available >= self.processor.config.fft_size
                if result:
                    self._publish(result)
            except Exception:
                log.exception("analysis failed")
                self._notify("ANALYSIS_FAILED", Severity.ERROR)
                self._halt.wait(0.5)
                more = False
            if not more:
                self._halt.wait(0.004)

    def _publish(self, result: Result) -> None:
        self.frames += 1
        self.outbox.frame(result.spectrum, result.waterfall)
        if recorder := self.recorder:
            recorder.add(result.spectrum)

    def _play(self) -> None:
        """Show a recording in its own time."""
        self._replay_hold = None
        begun = first = None
        try:
            while not self._halt.is_set():
                frame = self._replay.next()
                if frame is None:
                    self._replay_done = True
                    return
                if first is None or not 0 <= frame.meta.time_utc - last < 2:  # leave out pauses
                    begun, first = time.perf_counter(), frame.meta.time_utc
                last = frame.meta.time_utc
                if self._halt.wait(max(0.0, begun + frame.meta.time_utc - first - time.perf_counter())):
                    return
                with self._processor_lock:
                    hold = self._replay_hold
                    same = hold is not None and hold[0] == (frame.meta.center_hz, frame.meta.sample_rate, frame.meta.fft_size)
                    levels = np.maximum(hold[1], frame.trace_db) if same else frame.trace_db
                    self._replay_hold = ((frame.meta.center_hz, frame.meta.sample_rate, frame.meta.fft_size), levels)
                self.frames += 1
                self.outbox.frame(replace(frame, peak_hold_db=levels), WaterfallFrame(frame.meta, _narrow(frame.trace_db)))
        except RfError as e:
            self._replay_error = e

    # ---- supervision
    def tick(self) -> None:
        now = time.perf_counter()
        if self.state is State.STREAMING and self._source is not None:
            try:
                for code, severity, params in self._source.poll():
                    self._notify(code, severity, **params)
            except RfError as e:
                self._lose(e)
            self._watch_buffer()
        elif self.state is State.STREAMING and self.kind is Source.REPLAY and (self._replay_done or self._replay_error):
            error = self._replay_error
            self._end()
            if error:
                self._notify(error.code, Severity.ERROR, error.detail, **error.params)
            else:
                self._notify("REPLAY_END", Severity.INFO)
            self._set_state(State.ERROR if error else State.STOPPED)
        elif self.state is State.RECONNECTING and now >= self._next_attempt:
            self._reconnect()
        if self.recorder and self.recorder.error:
            self.do_stop_recording()
            self._report_status()
        if now >= self._next_report:
            self._next_report = now + REPORT_EVERY_S
            self.outbox.latest(self.performance())

    def _lose(self, error: RfError) -> None:
        """The device is gone. Keep the choice of source, show that nothing is measured, and look for the device again."""
        lost = self._source.device if self._source else None
        self._notify("DEVICE_LOST", Severity.ERROR, error.detail, device=f"{lost.model} {lost.serial}" if lost else "")
        self._end()
        if lost and self.kind is Source.LIVE_RF:
            self.serial = lost.serial  # another device must not take its place unnoticed
        self.attempts, self._last_failure = 0, None
        self._next_attempt = time.perf_counter() + 1.0
        self._set_state(State.RECONNECTING)

    def _reconnect(self) -> None:
        self.attempts += 1
        self._source = self._live_source()
        try:
            self._begin()
        except RfError as e:
            log.info("attempt %d: %s", self.attempts, e)
            self._end()
            if e.code != self._last_failure and e.code not in ("DEVICE_NOT_FOUND", "NO_DEVICE"):
                self._notify(e.code, Severity.WARNING, e.detail, **e.params)
            self._last_failure = e.code
            self._next_attempt = time.perf_counter() + RECONNECT_EVERY_S
            self._report_status()
            return
        self._notify("RECONNECTED", Severity.INFO, attempts=self.attempts)
        self._set_state(State.STREAMING)

    def _watch_buffer(self) -> None:
        now = time.perf_counter()
        if self.ring.overflow > self._told_overflow and now > self._quiet_until:
            self._notify("BUFFER_OVERFLOW", Severity.WARNING, samples=self.ring.overflow - self._told_overflow)
            self._told_overflow, self._quiet_until = self.ring.overflow, now + 5

    def _tell_adjusted(self, wanted: ReceiverConfig) -> None:
        changed = [f for f in ReceiverConfig.__dataclass_fields__ if getattr(wanted, f) != getattr(self.receiver, f)]
        if changed:
            self._notify("SETTINGS_ADJUSTED", Severity.INFO, settings=", ".join(changed))

    # ---- reports
    def _notify(self, code: str, severity: Severity, detail: str = "", **params) -> None:
        log.log(logging.ERROR if severity is Severity.ERROR else logging.INFO, "%s %s %s", code, params or "", detail)
        self.outbox.news(Notification(code, severity, time.time(), params, detail))

    def _set_state(self, state: State) -> None:
        self.state, self._since = state, time.time()
        self._report_status()

    def status(self) -> Status:
        s = self._source
        return Status(
            source=self.kind, state=self.state, since=self._since, device=s.device if s else None, driver=s.driver if s else None,
            receiver=self.receiver, analysis=self.analysis, bandwidth_khz=s.bandwidth_khz if s else 0,
            recording=str(self.recorder.path) if self.recorder else None, replay_origin=self._replay.origin if self._replay else None,
            reconnect_attempts=self.attempts)  # fmt: skip

    def _report_status(self) -> None:
        self.outbox.latest(self.status())

    def _reset_counters(self) -> None:
        self._begun = time.perf_counter()
        self.frames = 0
        self._received = self._lost = self._settling = 0  # of earlier connections in this run
        self._told_overflow = self.ring.overflow
        self._zero_overflow, self._zero_skipped, self._zero_replaced = self.ring.overflow, self.processor.skipped, self.outbox.replaced
        self._quiet_until = 0.0
        self._last = (self._begun, 0, 0)
        self._replay_done, self._replay_error, self._replay_hold, self._last_failure = False, None, None, None
        self.processor.times.clear()

    def _keep_counters(self) -> None:
        c = self._source.counters()
        self._received, self._lost, self._settling = self._received + c["received"], self._lost + c["lost"], self._settling + c["settling"]
        if isinstance(self._source, SdrplaySource):
            self._source.received = self._source.lost = self._source.settling = 0

    def performance(self) -> Performance:
        now, c = time.perf_counter(), self._source.counters() if self._source else dict.fromkeys(("received", "lost", "settling", "calls", "busy_us", "max_us"), 0)
        received = self._received + c["received"]
        then, before, frames = self._last
        self._last = (now, received, self.frames)
        times = np.array(list(self.processor.times) or [(0.0, 0.0)])
        running = self.state is State.STREAMING
        return Performance(
            time_utc=time.time(), running_s=now - self._begun if self.state is not State.STOPPED else 0.0, samples_received=received,
            measured_rate=(received - before) / (now - then) if running else 0.0, lost_before_host=self._lost + c["lost"],
            lost_buffer_full=self.ring.overflow - self._zero_overflow, skipped_analysis=self.processor.skipped - self._zero_skipped,
            discarded_settling=self._settling + c["settling"], buffer_fill=self.ring.available / self.ring.capacity,
            buffer_peak=self.ring.take_peak() / self.ring.capacity, callback_mean_us=c["busy_us"] / c["calls"] if c["calls"] else 0.0,
            callback_max_us=c["max_us"], frames=self.frames, frame_rate=(self.frames - frames) / (now - then) if running else 0.0,
            frames_replaced=self.outbox.replaced - self._zero_replaced, processing_mean_ms=1e3 * float(times[:, 0].mean()),
            processing_p95_ms=1e3 * float(np.quantile(times[:, 0], 0.95)), processing_max_ms=1e3 * float(times[:, 0].max()),
            latency_mean_ms=1e3 * float(times[:, 1].mean()), latency_max_ms=1e3 * float(times[:, 1].max()),
            engine_cpu_percent=self._cpu.percent(), engine_memory_mb=memory_mb())  # fmt: skip


def _narrow(levels: np.ndarray) -> np.ndarray:
    from .api import WATERFALL_COLUMNS
    from .dsp import reduce_max

    return reduce_max(levels, WATERFALL_COLUMNS)
