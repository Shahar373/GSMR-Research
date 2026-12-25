"""Background thread that runs the simulation in step with the clock.

Events go into a bounded mailbox that the main thread empties. If the main thread is behind, the simulation waits, so no
event is lost and memory stays bounded.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field

from PySide6.QtCore import QObject, Qt, QThread, QTimer, Signal, Slot

from ..core.engine import Simulation
from ..core.events import Event
from ..core.radio import SpectrumFrame, activity_at
from ..core.scenarios import CELLS, SCENARIOS, LabParams

TICK_MS = 40
MAX_PENDING = 20_000
MAX_STEP_MS = 1_000  # simulated time per tick; longer gaps, such as a suspended computer, are skipped


@dataclass(slots=True)
class TerminalView:
    name: str
    cell: str
    snr_db: float
    linked: bool


@dataclass(slots=True)
class Packet:
    """What the main thread receives at one collection."""

    events: list[Event] = field(default_factory=list)
    frames: list[SpectrumFrame] = field(default_factory=list)
    terminals: list[TerminalView] = field(default_factory=list)
    t_ms: float = 0.0
    waiting: bool = False


class SimulationWorker(QObject):
    _start = Signal(str, int, object, int)
    _halt = Signal()

    def __init__(self):
        super().__init__()
        self._lock = threading.Lock()
        self._packet = Packet()
        self._sim: Simulation | None = None
        self._params: LabParams | None = None
        self._speed = 1.0
        self._running = False
        self._recent: list[Event] = []
        self._start.connect(self._on_start, Qt.ConnectionType.QueuedConnection)
        self._halt.connect(self._on_halt, Qt.ConnectionType.QueuedConnection)
        self._timer: QTimer | None = None
        self._generation = 0

    # ---- called from the main thread
    def start(self, scenario: str, seed: int, params: LabParams, speed: float) -> None:
        self._speed, self._running, self._params = speed, True, params
        with self._lock:
            self._packet = Packet()
            self._generation += 1
        self._start.emit(scenario, seed, params, self._generation)

    def set_running(self, running: bool) -> None:
        self._running = running

    def set_speed(self, speed: float) -> None:
        self._speed = speed

    def set_params(self, params: LabParams) -> None:
        self._params = params

    def halt(self) -> None:
        self._running = False
        self._halt.emit()

    def collect(self) -> Packet:
        with self._lock:
            packet, self._packet = self._packet, Packet(t_ms=self._packet.t_ms, waiting=self._packet.waiting)
        return packet

    def params_log(self) -> list:
        return self._sim.radio.log if self._sim else []

    # ---- worker thread
    @Slot(str, int, object, int)
    def _on_start(self, scenario, seed, params, generation):
        self._mine = generation
        self._sim = Simulation(SCENARIOS[scenario], seed, params)
        self._recent = []
        self._last = time.perf_counter()
        if self._timer is None:
            self._timer = QTimer(self)
            self._timer.setTimerType(Qt.TimerType.PreciseTimer)
            self._timer.timeout.connect(self._tick)
        self._timer.start(TICK_MS)

    @Slot()
    def _on_halt(self):
        if self._timer is not None:
            self._timer.stop()

    def _tick(self):
        now = time.perf_counter()
        elapsed, self._last = (now - self._last) * 1000, now
        if not self._running or self._mine != self._generation:
            return
        with self._lock:
            waiting = len(self._packet.events) >= MAX_PENDING
            self._packet.waiting = waiting
        if waiting:
            return
        sim = self._sim
        sim.set_params(self._params)
        events = sim.advance_to(sim.now + min(elapsed * self._speed, MAX_STEP_MS))
        self._recent = (self._recent + events)[-400:]
        frame = sim.radio.frame(sim.now, activity_at(self._recent, sim.now, 0, len(self._recent)))
        terminals = []
        for t in sim.terminals:
            link = sim.radio.link(t.index, sim.now)
            cell = t.cell if t.linked else link.cell
            terminals.append(TerminalView(t.name, CELLS[cell] if t.linked else "", link.snr(cell), t.linked))
        with self._lock:
            if self._mine != self._generation:
                return
            p = self._packet
            p.events += events
            p.frames = [*p.frames[-7:], frame]  # a slow display skips pictures, never events
            p.terminals, p.t_ms = terminals, sim.now


class SimulationThread:
    """Owns the thread and the worker that lives in it."""

    def __init__(self):
        self.thread = QThread()
        self.thread.setObjectName("simulation")
        self.worker = SimulationWorker()
        self.worker.moveToThread(self.thread)
        self.thread.start()

    def close(self) -> None:
        self.worker.halt()
        self.thread.quit()
        self.thread.wait(5000)
