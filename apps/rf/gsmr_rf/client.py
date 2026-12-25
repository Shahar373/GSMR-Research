"""The side of the application. Every method returns at once; ``poll`` hands over what has arrived."""

from __future__ import annotations

import contextlib
import multiprocessing
import threading
import time
from collections import deque
from dataclasses import dataclass, field

from . import service
from .api import AnalysisConfig, DeviceInfo, Notification, Performance, ReceiverConfig, Severity, Source, SpectrumFrame, State, Status, WaterfallFrame
from .engine import MAX_NEWS, MAX_ROWS

SILENCE_S = 20.0  # opening and starting a device may take several seconds


@dataclass(slots=True)
class Update:
    """News since the last call of ``poll``. ``None`` and empty lists mean that nothing changed."""

    status: Status | None = None
    spectrum: SpectrumFrame | None = None
    waterfall: list[WaterfallFrame] = field(default_factory=list)
    notifications: list[Notification] = field(default_factory=list)
    devices: list[DeviceInfo] | None = None
    performance: Performance | None = None


class RfClient:
    """Controls an engine. Nothing is started, and no radio library is loaded, before the first command that needs it.

    ``isolated=False`` runs the engine in a thread of this process, for tests.
    """

    def __init__(self, *, library: str | None = None, allow_untested_api: bool = False, log: str | None = None, isolated: bool = True):
        self._options = {"library": library, "allow_untested_api": allow_untested_api, "log": log}
        self._isolated = isolated
        self._worker = self._connection = self._reader = None
        self._lock = threading.Lock()
        self._inbox = Update()
        self._rows: deque = deque(maxlen=MAX_ROWS)
        self._news: deque = deque(maxlen=MAX_NEWS)
        self._heard = 0.0
        self._broken = False
        self._source, self._argument = Source.SIMULATION, None
        self._receiver, self._analysis = ReceiverConfig(), AnalysisConfig()
        self.status = Status(Source.SIMULATION, State.STOPPED, time.time())
        self.frames_replaced = 0  # spectra that arrived while the application had not yet taken the previous one

    # ---- commands
    def set_source(self, source: Source, argument: str | None = None) -> None:
        """LIVE RF (with a serial number, or None for the first free device), SIMULATION, or REPLAY with a file."""
        self._source, self._argument = Source(source), argument
        self._command("set_source", self._source, argument)
        with self._lock:  # what the previous source has sent must not appear any more
            self._inbox.spectrum = None
            self._rows.clear()
            self.status = self._inbox.status = Status(self._source, State.STOPPED, time.time(), receiver=self._receiver, analysis=self._analysis)

    def list_devices(self) -> None:
        self._ensure()
        self._command("list_devices")

    def start(self) -> None:
        self._ensure()
        self._command("start")

    def stop(self) -> None:
        self._command("stop")

    def set_receiver(self, config: ReceiverConfig) -> None:
        self._receiver = config
        self._command("set_receiver", config)

    def set_analysis(self, config: AnalysisConfig) -> None:
        self._analysis = config
        self._command("set_analysis", config)

    def reset_hold(self) -> None:
        self._command("reset_hold")

    def start_recording(self, path: str) -> None:
        self._command("start_recording", str(path))

    def stop_recording(self) -> None:
        self._command("stop_recording")

    def close(self, timeout: float = 8.0) -> bool:
        """Release the device and end the engine. True if it ended by itself."""
        if self._worker is None:
            return True
        self._command("shutdown")
        self._worker.join(timeout)
        clean = not self._worker.is_alive()
        self._drop()
        return clean

    # ---- results
    def poll(self) -> Update:
        with self._lock:
            update, self._inbox = self._inbox, Update()
            update.waterfall, update.notifications = list(self._rows), list(self._news)
            self._rows.clear()
            self._news.clear()
        if self._connection and (self._broken or not self._worker.is_alive() or time.perf_counter() - self._heard > SILENCE_S):
            running = self.status.state
            detail = "no sign of life" if self._worker.is_alive() else f"exit code {getattr(self._worker, 'exitcode', None)}"
            self._drop()
            update.notifications.append(Notification("ENGINE_LOST", Severity.ERROR, time.time(), {}, f"{detail}, state was {running}"))
            update.status = Status(self._source, State.ERROR, time.time(), receiver=self._receiver, analysis=self._analysis)
        if update.status:
            self.status = update.status
            if update.status.receiver and update.status.state is State.STREAMING:
                self._receiver = update.status.receiver
        return update

    # ---- internals
    def _command(self, name: str, *arguments) -> None:
        if self._connection:
            with contextlib.suppress(OSError, ValueError):  # poll reports a lost engine
                self._connection.send((name, arguments))

    def _ensure(self) -> None:
        """Start the engine if it does not run, and give it the present settings."""
        if self._connection:
            return
        context = multiprocessing.get_context("spawn")
        self._connection, other = context.Pipe()
        if self._isolated:
            self._worker = context.Process(target=service.main, args=(other, self._options), name="rf-engine", daemon=True)
        else:
            self._worker = threading.Thread(target=service.serve, args=(other, self._options), name="rf-engine", daemon=True)
        self._worker.start()
        if self._isolated:
            other.close()  # so that the end of the engine is noticed
        self._heard, self._broken = time.perf_counter() + 10, False  # starting a process takes time
        self._reader = threading.Thread(target=self._read, args=(self._connection,), name="rf-reader", daemon=True)
        self._reader.start()
        self._command("set_source", self._source, self._argument)
        self._command("set_receiver", self._receiver)
        self._command("set_analysis", self._analysis)

    def _read(self, connection) -> None:
        try:
            while True:
                items = connection.recv()
                with self._lock:
                    if connection is not self._connection:
                        return
                    self._heard = max(self._heard, time.perf_counter())
                    for item in items:
                        self._sort(item)
        except (EOFError, OSError):
            if connection is self._connection:
                self._broken = True

    def _sort(self, item) -> None:
        kind = item.source if isinstance(item, Status) else item.meta.source if isinstance(item, SpectrumFrame | WaterfallFrame) else self._source
        if kind is not self._source:
            return  # sent before the engine learned of the new source
        if isinstance(item, SpectrumFrame):
            self.frames_replaced += self._inbox.spectrum is not None
            self._inbox.spectrum = item
        elif isinstance(item, WaterfallFrame):
            self._rows.append(item)
        elif isinstance(item, Status):
            self._inbox.status = item
        elif isinstance(item, Performance):
            self._inbox.performance = item
        elif isinstance(item, Notification):
            self._news.append(item)
        elif isinstance(item, list):
            self._inbox.devices = item

    def _drop(self) -> None:
        connection, self._connection = self._connection, None
        if self._isolated and self._worker.is_alive():
            self._worker.terminate()  # the library hangs; the device service releases the device when the process is gone
            self._worker.join(2)
        self._reader.join(2)  # it ends with the engine; closing the pipe under a thread that reads from it is not safe
        with contextlib.suppress(OSError):
            connection.close()
        self._worker = None
