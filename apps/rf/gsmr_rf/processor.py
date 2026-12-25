"""Turns samples from the ring into frames. No thread and no clock of its own, so tests are deterministic."""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, replace

import numpy as np

from . import dsp
from .api import WATERFALL_COLUMNS, AnalysisConfig, FrameMeta, Measurements, Source, SpectrumFrame, WaterfallFrame
from .ring import Ring

BATCH = 1 << 18  # samples per step, limits memory and the time of one step
SHED_ABOVE = 0.5  # fill of the ring from which old samples are left out


@dataclass(frozen=True, slots=True)
class StreamInfo:
    """What the samples are. A new one starts with every change of frequency, rate, filter or manual gain."""

    source: Source
    device: str
    center_hz: float
    sample_rate: float
    bandwidth_khz: int


@dataclass(slots=True)
class DeviceState:
    """Slowly changing values that the source reports. Written by the source, copied into frames."""

    gain_reduction_db: float | None = None
    lna_state: int | None = None
    system_gain_db: float | None = None
    agc: str = "OFF"
    overload: bool = False


def validated(c: AnalysisConfig) -> AnalysisConfig:
    size = min(dsp.FFT_SIZES, key=lambda n: abs(n - c.fft_size))
    span = tuple(sorted(map(float, c.span_hz))) if c.span_hz else None
    return replace(
        c, fft_size=size, window=c.window if c.window in dsp.WINDOWS else "blackman-harris",
        averages=int(np.clip(c.averages, 1, 1000)), overlap=float(np.clip(c.overlap, 0, 0.75)),
        frame_rate=float(np.clip(c.frame_rate, 1, 60)), obw_percent=float(np.clip(c.obw_percent, 50, 99.99)),
        span_hz=span if span and span[1] > span[0] else None)  # fmt: skip


@dataclass(slots=True)
class _Sum:
    power: np.ndarray | None = None
    highest: np.ndarray | None = None
    ffts: int = 0
    samples: int = 0
    work: float = 0.0
    clipping: bool = False
    incomplete: bool = False


@dataclass(slots=True)
class Result:
    spectrum: SpectrumFrame
    waterfall: WaterfallFrame
    work_s: float
    latency_s: float


class Processor:
    def __init__(self, ring: Ring, config: AnalysisConfig | None = None, device: DeviceState | None = None):
        self.ring, self.config = ring, validated(config or AnalysisConfig())
        self.device = device or DeviceState()
        self.info: StreamInfo | None = None
        self.skipped = 0
        self.sequence = 0
        self.times: deque = deque(maxlen=500)  # work and latency of recent frames
        self._sum = _Sum()
        self._average = self._hold = None
        self._tail = 0  # samples at the read position that a transform has already used
        self._weight = 0  # frames in the average so far

    # ---- control
    def configure(self, config: AnalysisConfig) -> None:
        old, self.config = self.config, validated(config)
        if (old.fft_size, old.window) != (self.config.fft_size, self.config.window):
            self.restart()
        elif old.averages != self.config.averages:
            self._weight = min(self._weight, self.config.averages)
        if old.overlap != self.config.overlap:
            self._sum = _Sum(incomplete=self._sum.incomplete)

    def restart(self) -> None:
        self._sum, self._average, self._hold, self._weight = _Sum(), None, None, 0

    def reset_hold(self) -> None:
        self._hold = None

    # ---- work
    @property
    def hop(self) -> int:
        return max(1, round(self.config.fft_size * (1 - self.config.overlap)))

    def step(self) -> Result | None:
        """Use what is waiting, up to one batch. Returns a frame when one is complete."""
        ring, c, started = self.ring, self.config, time.perf_counter()
        n, hop = c.fft_size, self.hop
        ready, reached = ring.segment()
        for info in reached:
            if info is not None:  # other tuning or other gain: nothing from before may be mixed in
                self.info = info
                self.restart()
            else:  # a gap inside one frame: keep what was collected, and say so
                self._sum.incomplete = True
        if self.info is None:
            ring.advance(ready)
            self.skipped += ready
            return None
        if ring.available > SHED_ABOVE * ring.capacity and ready > 2 * n:
            keep = max(2 * n, int(0.1 * ring.capacity))
            drop = max(0, ready - keep)
            if drop:
                ring.advance(drop)
                ready -= drop
                self.skipped += max(0, drop - self._tail)
                self._tail = 0
                self._sum.incomplete = True
        if ready < n:
            if ring.available > ready:  # a mark follows; this rest is too short for a transform
                ring.advance(ready)
                self.skipped += max(0, ready - self._tail)
                self._tail = 0
            return None

        wanted = self.info.sample_rate / c.frame_rate
        missing = max(1, int(np.ceil((wanted - self._sum.samples) / hop)))
        k = min(missing, (ready - n) // hop + 1, max(1, BATCH // n))
        take = n + (k - 1) * hop
        i, q = ring.copy(take)
        ring.advance(k * hop)
        self._tail = n - hop
        arrival, behind = ring.last_write, ring.available
        # The highest value of either sign; the smallest 16-bit number has no positive counterpart, so both ends are checked.
        clipping = max(int(i.max()), int(q.max()), -int(i.min()) - 1, -int(q.min()) - 1) >= 32766
        p = dsp.power_spectra(dsp.to_complex(i, q), c.window, n, hop)
        s = self._sum
        total, highest = p.sum(axis=0, dtype=np.float64), p.max(axis=0)
        s.power = total if s.power is None else s.power + total
        s.highest = highest if s.highest is None else np.maximum(s.highest, highest)
        s.ffts += k
        s.samples += k * hop
        s.clipping |= clipping
        s.work += time.perf_counter() - started
        if s.samples < wanted:
            return None
        begun = time.perf_counter()
        spectrum, waterfall = self._finish(s, arrival, behind)
        now = time.perf_counter()
        work, latency = s.work + now - begun, now - arrival + behind / self.info.sample_rate
        self._sum = _Sum()
        self.times.append((work, latency))
        return Result(spectrum, waterfall, work, latency)

    def _finish(self, s: _Sum, arrival: float, behind: int) -> tuple[SpectrumFrame, WaterfallFrame]:
        c, info, d = self.config, self.info, self.device
        mean = np.fft.fftshift(s.power / s.ffts)
        self._weight = min(self._weight + 1, c.averages)
        self._average = mean if self._average is None else self._average + (mean - self._average) / self._weight
        highest = np.fft.fftshift(s.highest)
        self._hold = highest if self._hold is None else np.maximum(self._hold, highest)
        noise_bins = dsp.enbw(c.window, c.fft_size)
        self.sequence += 1
        meta = FrameMeta(
            source=info.source, origin=info.source, device=info.device, sequence=self.sequence,
            time_utc=time.time() - (time.perf_counter() - arrival) - behind / info.sample_rate,
            center_hz=info.center_hz, sample_rate=info.sample_rate, bandwidth_khz=info.bandwidth_khz, fft_size=c.fft_size,
            window=c.window, enbw_bins=noise_bins, rbw_hz=noise_bins * info.sample_rate / c.fft_size, ffts=s.ffts, averages=self._weight,
            gain_reduction_db=d.gain_reduction_db, lna_state=d.lna_state, system_gain_db=d.system_gain_db, agc=d.agc,
            overload=d.overload, clipping=s.clipping, incomplete=s.incomplete)  # fmt: skip
        # Overlapping transforms are not independent, so only the time that they cover counts.
        independent = max(1.0, s.samples / c.fft_size) * max(1, 2 * self._weight - 1)
        measured = self._measure(self._average, meta, independent)
        spectrum = SpectrumFrame(meta, dsp.db(self._average).astype(np.float32), dsp.db(self._hold).astype(np.float32), measured)
        return spectrum, WaterfallFrame(meta, dsp.db(dsp.reduce_max(mean, WATERFALL_COLUMNS)).astype(np.float32))

    def _measure(self, p: np.ndarray, m: FrameMeta, independent: float) -> Measurements:
        n, half = m.fft_size, m.fft_size // 2
        # Noise is taken from the middle of the filter, because its edges are attenuated.
        inner = max(16, int(0.4 * min(m.sample_rate, m.bandwidth_khz * 1e3 or m.sample_rate) / m.bin_hz))
        noise = dsp.noise_floor(p[max(0, half - inner) : half + inner], independent)
        lo, hi = 0, n
        if self.config.span_hz:
            a, b = ((f - m.center_hz) / m.bin_hz + half for f in self.config.span_hz)
            lo, hi = int(np.clip(round(a), 0, n - 1)), int(np.clip(round(b) + 1, 1, n))
            if hi - lo < 4:  # the range lies outside of the picture
                lo, hi = 0, n
        at, power = dsp.peak(p[lo:hi], m.window)
        edges = dsp.occupied_bandwidth(p[lo:hi], noise, independent, self.config.obw_percent)

        def hz(bins: float) -> float:
            return m.center_hz + (lo + bins - half) * m.bin_hz

        low, high = (hz(edges[0]), hz(edges[1])) if edges else (None, None)
        return Measurements(
            noise_floor_db=float(dsp.db(noise)), noise_density_db=float(dsp.db(noise / m.rbw_hz)),
            total_power_db=float(dsp.db(dsp.band_power(p, m.enbw_bins))), peak_hz=hz(at), peak_db=float(dsp.db(power)),
            obw_hz=high - low if edges else None, obw_low_hz=low, obw_high_hz=high)  # fmt: skip
