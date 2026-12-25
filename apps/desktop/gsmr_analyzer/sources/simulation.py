"""The built-in demonstration scenarios as a data source."""

from __future__ import annotations

from ..core.engine import Simulation
from ..core.radio import activity_at
from ..core.scenarios import CELLS, SCENARIOS, LabParams
from .base import Batch, Mode, Origin, SourceInfo, TerminalView

MAX_STEP_MS = 1_000  # simulated time per read; longer gaps, such as a suspended computer, are skipped


class SimulationSource:
    def __init__(self, scenario: str, seed: int, params: LabParams, speed: float = 1.0):
        self.info = SourceInfo("simulation", Mode.SIMULATION, Origin.SIMULATED, scenario, can_pause=True, has_controls=True)
        self._sim = Simulation(SCENARIOS[scenario], seed, params)
        self._recent: list = []
        self.params, self.speed = params, speed  # written by the display, read once per step

    def open(self) -> None: ...

    def close(self) -> None: ...

    def params_log(self) -> list:
        return self._sim.radio.log

    def read(self, elapsed_ms: float) -> Batch:
        sim = self._sim
        sim.set_params(self.params)
        events = sim.advance_to(sim.now + min(elapsed_ms * self.speed, MAX_STEP_MS))
        self._recent = (self._recent + events)[-400:]
        frame = sim.radio.frame(sim.now, activity_at(self._recent, sim.now, 0, len(self._recent)))
        terminals = []
        for t in sim.terminals:
            link = sim.radio.link(t.index, sim.now)
            terminals.append(TerminalView(t.name, CELLS[t.cell] if t.linked else "", link.snr(t.cell if t.linked else link.cell), t.linked))
        return Batch(events, [frame], terminals, sim.now)
