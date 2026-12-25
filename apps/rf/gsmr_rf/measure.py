"""Markers and cursors. They work on any ``SpectrumFrame``, so an application needs no signal processing of its own."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import dsp
from .api import SpectrumFrame


@dataclass(frozen=True, slots=True)
class Reading:
    frequency_hz: float
    level_db: float


@dataclass(frozen=True, slots=True)
class CursorReading:
    low: Reading
    high: Reading
    delta_hz: float
    delta_db: float
    band_power_db: float
    density_db: float  # mean power in 1 Hz between the cursors


def _index(frame: SpectrumFrame, frequency_hz: float) -> int | None:
    m = frame.meta
    k = round((frequency_hz - m.center_hz) / m.bin_hz) + m.fft_size // 2
    return k if 0 <= k < m.fft_size else None


def marker(frame: SpectrumFrame, frequency_hz: float) -> Reading | None:
    """Level of the bin at a frequency. None outside the measured range."""
    k = _index(frame, frequency_hz)
    return None if k is None else Reading(frequency_hz, float(frame.trace_db[k]))


def marker_to_peak(frame: SpectrumFrame, near_hz: float | None = None, width_hz: float | None = None) -> Reading:
    """The highest peak, of the whole trace or of a range around a frequency."""
    m, lo, hi = frame.meta, 0, len(frame.trace_db)
    if near_hz is not None:
        half = max(3, round((width_hz or m.sample_rate / 50) / 2 / m.bin_hz))
        k = min(max(round((near_hz - m.center_hz) / m.bin_hz) + m.fft_size // 2, 0), hi - 1)
        lo, hi = max(0, k - half), min(hi, k + half + 1)
    at, power = dsp.peak(10 ** (frame.trace_db[lo:hi].astype(float) / 10), m.window)
    return Reading(m.center_hz + (lo + at - m.fft_size // 2) * m.bin_hz, float(dsp.db(power)))


def cursors(frame: SpectrumFrame, a_hz: float, b_hz: float) -> CursorReading | None:
    a_hz, b_hz = sorted((a_hz, b_hz))
    low, high = marker(frame, a_hz), marker(frame, b_hz)
    if low is None or high is None:
        return None
    k0, k1 = _index(frame, a_hz), _index(frame, b_hz)
    power = dsp.band_power(10 ** (frame.trace_db[k0 : k1 + 1].astype(float) / 10), frame.meta.enbw_bins)
    width = (k1 - k0 + 1) * frame.meta.bin_hz
    return CursorReading(low, high, b_hz - a_hz, high.level_db - low.level_db, float(dsp.db(power)), float(dsp.db(power) - 10 * np.log10(width)))
