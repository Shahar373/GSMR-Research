"""Radio view of a scenario: an adapter interface and the illustrative model used in this release.

A future adapter can wrap the RF/DSP laboratory of the repository. It has to provide the calls of
``RadioAdapter`` and an honest ``AdapterInfo``. The application shows ``calibrated`` and ``note`` beside every plot.
"""

from __future__ import annotations

import bisect
import math
import random
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from .scenarios import CELLS, LabParams, Scenario

CELL_SPACING_M = 1500.0
TRACK_M = CELL_SPACING_M * len(CELLS)
BINS = 512
CHANNELS = 15
CHANNEL_STEP_KHZ = 200.0  # illustrative grid; the panel is not a map of a real band
SPAN_KHZ = 1600.0
FRAME_MS = 50
ACTIVITY_MS = 500


@dataclass(frozen=True, slots=True)
class AdapterInfo:
    key: str
    version: str
    calibrated: bool
    unit: str


@dataclass(frozen=True, slots=True)
class LinkState:
    cell: int  # index of the strongest cell
    levels: tuple[float, ...]  # level of every cell, dB (sim)
    noise_db: float
    position_m: float
    speed_kmh: float

    def snr(self, cell: int) -> float:
        return self.levels[cell] - self.noise_db


@dataclass(frozen=True, slots=True)
class Quality:
    """Figures of a measured spectrum as a whole."""

    peak_db: float
    peak_offset_hz: float
    noise_db: float
    peak_to_noise_db: float
    occupied_hz: float  # 99 % of the power above the noise


@dataclass(slots=True)
class SpectrumFrame:
    t_ms: int
    power_db: np.ndarray
    noise_db: float
    origin: str = "SIMULATED"
    span_khz: float = 2 * SPAN_KHZ
    centre_hz: float | None = None  # None: an arbitrary centre
    unit: str = "dB (sim)"
    quality: Quality | None = None


class RadioAdapter(Protocol):
    info: AdapterInfo
    offsets_khz: np.ndarray

    def set_params(self, t_ms: float, params: LabParams) -> None: ...

    def params_at(self, t_ms: float) -> LabParams: ...

    def pilot_db(self, t_ms: float) -> float: ...

    def extra_loss(self, t_ms: float) -> float: ...

    def link(self, terminal: int, t_ms: float) -> LinkState: ...

    def frame(self, t_ms: float, activity: Iterable[tuple[int, float, float]]) -> SpectrumFrame:
        """``activity`` holds (channel, level in dB, age in ms) of recent events."""


def channel_offset_khz(channel: int) -> float:
    return (channel - (CHANNELS + 1) / 2) * CHANNEL_STEP_KHZ


class IllustrativeRadio:
    """Smooth curves that react plausibly to the controls. Levels are relative and have no physical calibration.

    Every result depends only on the seed, the logged parameters and the time, so a replay shows the same picture.
    """

    info = AdapterInfo("illustrative", "1", False, "dB (sim)")

    def __init__(self, scenario: Scenario, seed: int, params: LabParams | None = None):
        self.scenario, self.seed = scenario, seed
        self._log: list[tuple[float, float, LabParams]] = [(0.0, 0.0, params or scenario.params)]  # time, distance, params
        rng = random.Random(f"radio-{seed}")
        self._start = [rng.random() * TRACK_M for _ in range(16)]
        self._direction = [1 if i % 2 == 0 else -1 for i in range(16)]
        self._ripple = [[(rng.uniform(40, 260), rng.random() * math.tau) for _ in range(5)] for _ in range(16)]
        self.offsets_khz = np.linspace(-SPAN_KHZ, SPAN_KHZ, BINS)
        shape = [10 ** (-3 * ((self.offsets_khz - channel_offset_khz(c)) / 110.0) ** 2) for c in range(1, CHANNELS + 1)]
        self._shapes = np.array(shape)  # a Gaussian outline, chosen for looks and not a modulation spectrum

    # ---- parameters
    def set_params(self, t_ms: float, params: LabParams) -> None:
        last_t, _, last = self._log[-1]
        if t_ms < last_t:
            raise ValueError("parameters can only change forward in time")
        if params == last:
            return
        entry = (t_ms, self._distance(t_ms), params)
        if t_ms == last_t:
            self._log[-1] = entry
        else:
            self._log.append(entry)

    def params_at(self, t_ms: float) -> LabParams:
        return self._entry(t_ms)[2]

    @property
    def log(self) -> list[tuple[float, dict]]:
        return [(t, p.as_dict()) for t, _, p in self._log]

    def load_log(self, log: list) -> None:
        for t, p in log:
            self.set_params(t, LabParams.from_dict(p))

    def _entry(self, t_ms):
        return self._log[max(0, bisect.bisect_right(self._log, t_ms, key=lambda e: e[0]) - 1)]

    def _distance(self, t_ms: float) -> float:
        t0, s0, p = self._entry(t_ms)
        speed = 0.0 if p.mobility == "STATIC" else p.speed_kmh
        return s0 + max(0.0, t_ms - t0) / 3.6e6 * speed * 1000

    # ---- link
    def position(self, terminal: int, t_ms: float) -> float:
        travelled, p = self._distance(t_ms), self.params_at(t_ms)
        if p.mobility == "SHUTTLE":
            x = (self._start[terminal] + travelled) % (2 * TRACK_M)
            return x if x <= TRACK_M else 2 * TRACK_M - x
        return (self._start[terminal] + self._direction[terminal] * travelled) % TRACK_M

    def extra_loss(self, t_ms: float) -> float:
        return sum(g.loss(t_ms) for g in self.scenario.gates)

    def link(self, terminal: int, t_ms: float) -> LinkState:
        p, x = self.params_at(t_ms), self.position(terminal, t_ms)
        ripple = sum(math.sin(math.tau * x / wave + phase) for wave, phase in self._ripple[terminal]) / 5
        base = p.strength_db - self.extra_loss(t_ms) + p.fading_db * ripple
        levels = []
        for c in range(len(CELLS)):
            gap = abs(x - (c + 0.5) * CELL_SPACING_M)
            gap = min(gap, TRACK_M - gap)  # the demo track is a ring
            levels.append(base - 35 * math.log10(max(gap, 100) / 100))
        best = max(range(len(CELLS)), key=levels.__getitem__)
        speed = 0.0 if p.mobility == "STATIC" else p.speed_kmh
        return LinkState(best, tuple(levels), p.noise_db, x, speed)

    def pilot_db(self, t_ms: float) -> float:
        return self.params_at(t_ms).strength_db - 30 - self.extra_loss(t_ms)

    # ---- spectrum
    def frame(self, t_ms: float, activity: Iterable[tuple[int, float, float]]) -> SpectrumFrame:
        step = int(t_ms // FRAME_MS)
        p = self.params_at(t_ms)
        rng = np.random.default_rng((self.seed & 0xFFFFFFFF, step))
        power = np.zeros(CHANNELS)
        power[: len(CELLS)] = 10 ** (self.pilot_db(t_ms) / 10)
        for channel, level, age in activity:
            if 1 <= channel <= CHANNELS and 0 <= age <= ACTIVITY_MS:
                power[channel - 1] = max(power[channel - 1], 10 ** ((level - 24 * age / ACTIVITY_MS) / 10))
        wobble = 10 ** (rng.normal(0, 0.8, CHANNELS) / 10)
        noise = 10 ** (p.noise_db / 10) * rng.gamma(6.0, 1 / 6.0, BINS)
        total = (power * wobble) @ self._shapes + noise
        return SpectrumFrame(step * FRAME_MS, (10 * np.log10(total)).astype(np.float32), p.noise_db)


def activity_at(events: list, t_ms: float, start: int, stop: int) -> list[tuple[int, float, float]]:
    """Activity from ``events[start:stop]``, which must be ordered by time. The newest event of a channel wins."""
    seen: dict[int, tuple[int, float, float]] = {}
    for i in range(stop - 1, start - 1, -1):
        e = events[i]
        age = t_ms - e.t_ms
        if age > ACTIVITY_MS:
            break
        if e.channel and age >= 0 and e.channel not in seen:
            seen[e.channel] = (e.channel, e.level_db, age)
    return list(seen.values())


ADAPTERS = {IllustrativeRadio.info.key: IllustrativeRadio}
