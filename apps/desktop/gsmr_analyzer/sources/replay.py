"""Deterministic playback of a stored experiment.

A replay can be moved to any time, so it is not read like a stream: the display asks for the state at a time. The result
depends only on the stored experiment and that time.
"""

from __future__ import annotations

from collections import Counter

import numpy as np

from ..core.events import Event
from ..core.radio import ADAPTERS, SpectrumFrame, activity_at
from ..core.scenarios import CELLS, SCENARIOS, LabParams
from ..core.stats import stats_of
from .base import Mode, Origin, SourceInfo, TerminalView
from .lab import LAB_SCENARIO

RECENT = 400


class ReplaySource:
    def __init__(self, meta: dict, events: list[Event], marks: dict):
        self.meta, self.events, self.marks = meta, events, marks
        self.info = SourceInfo("replay", Mode.REPLAY, Origin.REPLAYED, meta["name"], can_pause=True)
        self.stats = stats_of(events)
        self._radio, self._terminals = None, 0
        if meta["scenario"] in SCENARIOS and meta["adapter"] in ADAPTERS:
            scenario = SCENARIOS[meta["scenario"]]
            self._terminals = scenario.terminals
            self._radio = ADAPTERS[meta["adapter"]](scenario, meta["seed"])
            self._radio.set_params(0.0, LabParams.from_dict(meta["params_log"][0][1]))
            self._radio.load_log(meta["params_log"][1:])
        elif meta["scenario"] != LAB_SCENARIO:
            raise ValueError(f"unknown scenario or model: {meta['scenario']}, {meta['adapter']}")
        self.times = np.fromiter((e.t_ms for e in events), np.int64, len(events))
        self._channels = np.fromiter((e.channel for e in events), np.int64, len(events))

    @classmethod
    def load(cls, store, experiment: int) -> ReplaySource:
        return cls(*store.load(experiment))

    @property
    def span(self) -> tuple[int, int]:
        return (int(self.times[0]), int(self.times[-1])) if len(self.times) else (0, 0)

    def params_log(self) -> list:
        return self._radio.log if self._radio else []

    def params_at(self, t_ms: float) -> LabParams | None:
        return self._radio.params_at(t_ms) if self._radio else None

    def position(self, t_ms: float) -> int:
        """Number of events up to and including this time."""
        return int(np.searchsorted(self.times, t_ms, side="right"))

    def channels(self, position: int) -> tuple[Counter, dict[int, Event]]:
        counts = np.bincount(self._channels[:position], minlength=16).tolist()
        last = {e.channel: e for e in self.events[max(0, position - RECENT) : position] if e.channel}
        return Counter(dict(enumerate(counts))), last

    def frame(self, t_ms: float, position: int) -> SpectrumFrame | None:
        if self._radio is None:
            return None  # laboratory fixtures have no spectrum, and none is invented for them
        frame = self._radio.frame(t_ms, activity_at(self.events, t_ms, max(0, position - RECENT), position))
        frame.origin = Origin.REPLAYED
        return frame

    def terminals(self, t_ms: float) -> list[TerminalView]:
        views = []
        for i in range(self._terminals):
            link = self._radio.link(i, t_ms)
            snr = link.snr(link.cell)
            views.append(TerminalView(f"SIM-TRAIN-{i + 1:02d}", CELLS[link.cell] if snr > 0 else "", snr, snr > 0))
        return views
