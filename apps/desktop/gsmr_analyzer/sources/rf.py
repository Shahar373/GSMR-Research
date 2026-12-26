"""LIVE RF: general-purpose spectrum measurements.

**This version has no device driver.** Rule 4 of ADR-0002 excludes interfaces to radio hardware. ADR-0007 proposes a narrow
exception. Until the owner accepts it, ``DEVICES`` stays empty and the mode reports that it is unavailable. It never shows
other data instead.

The contract is narrow on purpose: a driver returns power spectra and nothing else. There is no call that passes samples on,
so nothing behind this interface can demodulate or record a signal.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from ..core.radio import Quality, SpectrumFrame
from .base import Batch, Mode, Origin, SourceInfo, SourceUnavailable


@dataclass(frozen=True, slots=True)
class PowerSpectrum:
    utc_us: int
    centre_hz: float
    span_hz: float
    power_db: np.ndarray  # evenly spaced from centre - span/2 to centre + span/2
    unit: str = "dBFS"  # relative to full scale; "dBm" only for a calibrated chain
    lost: int = 0  # spectra that the device skipped


class SpectrumDevice(Protocol):
    """A receive-only driver. Raises SourceLost when the device disappears."""

    label: str

    def open(self) -> None: ...

    def read(self) -> list[PowerSpectrum]:
        """The spectra since the last call, without waiting."""

    def close(self) -> None: ...


DEVICES: dict[str, Callable[[], SpectrumDevice]] = {}  # see the note at the top before adding an entry


def power_spectrum(samples: np.ndarray, bins: int) -> np.ndarray:
    """Averaged power of complex samples in dB relative to full scale, for use inside a driver. A full-scale tone gives 0 dB."""
    blocks = len(samples) // bins
    if blocks < 1:
        raise ValueError("fewer samples than bins")
    window = np.hanning(bins)
    parts = np.fft.fft(samples[: blocks * bins].reshape(blocks, bins) * window, axis=1) / window.sum()
    power = np.fft.fftshift((np.abs(parts) ** 2).mean(axis=0))
    return 10 * np.log10(np.maximum(power, 1e-20))


def quality(power_db: np.ndarray, span_hz: float) -> Quality:
    """Figures of a spectrum as a whole. They say nothing about what a signal carries."""
    # Estimate mean power in a noise-dominated spectrum. Reject isolated tones
    # before averaging. This heuristic assumes fewer than half the bins are busy.
    baseline = np.median(power_db)
    background = power_db[power_db <= baseline + 12]
    noise = float(10 * np.log10(np.mean(10 ** (background / 10))))
    peak = int(np.argmax(power_db))
    linear = 10 ** (power_db / 10)
    signal = np.maximum(linear - 10 ** (noise / 10), 0)
    signal[power_db < noise + 6] = 0
    width = 0.0
    # Guard against isolated noise peaks. For exponential power the union
    # bound across N bins is 0.001 with a known mean. Here it is estimated.
    if signal.sum() > 0 and linear[peak] > 10 ** (noise / 10) * np.log(len(linear) / 0.001):
        share = np.cumsum(signal) / signal.sum()
        width = float((np.searchsorted(share, 0.995) - np.searchsorted(share, 0.005) + 1) * span_hz / len(power_db))
    offset = (peak - len(power_db) // 2) * span_hz / len(power_db)
    return Quality(float(power_db[peak]), float(offset), noise, float(power_db[peak]) - noise, width)


class LiveRfSource:
    def __init__(self, device: SpectrumDevice | None = None):
        self._device = device
        self.info = SourceInfo("rf", Mode.LIVE_RF, Origin.MEASURED, device.label if device else "", can_wait=False, has_events=False)
        self.delay_ms: float | None = None
        self._start_us = 0

    def open(self) -> None:
        if self._device is None:
            raise SourceUnavailable("RF_NO_DRIVER")
        self._device.open()
        self._start_us = self._start_us or time.time_ns() // 1000

    def read(self, elapsed_ms: float) -> Batch:
        now = time.time_ns() // 1000
        frames, missing = [], 0
        for s in self._device.read():
            q = quality(s.power_db, s.span_hz)
            t = max(0, (s.utc_us - self._start_us) // 1000)
            frames.append(SpectrumFrame(t, s.power_db.astype(np.float32), q.noise_db, self.info.origin, s.span_hz / 1000, s.centre_hz, s.unit, q))
            self.delay_ms = (now - s.utc_us) / 1000
            missing += s.lost
        return Batch(frames=frames, t_ms=(now - self._start_us) / 1000, missing=missing)

    def close(self) -> None:
        if self._device is not None:
            self._device.close()
