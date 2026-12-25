"""Spectrum estimation and measurements on spectra. Pure functions on NumPy arrays; powers are linear unless named ``_db``.

Scale: a complex tone whose I and Q reach the largest 16-bit value has the power 1, that is 0 dBFS. A bin shows the power
of a tone in it. Noise power therefore depends on the resolution bandwidth, which every frame states.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

FULL_SCALE = 32768.0
FLOOR = 1e-20  # -200 dBFS
# Cosine sums: F. J. Harris, "On the use of windows for harmonic analysis with the discrete Fourier transform", 1978.
# The flat top window has the coefficients of the function flattop in MATLAB and SciPy.
_COSINES = {
    "rectangular": (1.0,),
    "hann": (0.5, 0.5),
    "hamming": (0.54, 0.46),
    "blackman": (0.42, 0.5, 0.08),
    "blackman-harris": (0.35875, 0.48829, 0.14128, 0.01168),
    "flat-top": (0.21557895, 0.41663158, 0.277263158, 0.083578947, 0.006947368),
}
WINDOWS = tuple(_COSINES)
FFT_SIZES = tuple(2**n for n in range(8, 17))


@lru_cache(maxsize=32)
def window(name: str, n: int) -> np.ndarray:
    """Periodic window, which is the right form for spectral analysis."""
    phase = 2 * np.pi * np.arange(n) / n
    w = sum((-1) ** k * a * np.cos(k * phase) for k, a in enumerate(_COSINES[name]))
    w = np.broadcast_to(w, n).astype(np.float32)
    w.setflags(write=False)
    return w


@lru_cache(maxsize=32)
def enbw(name: str, n: int) -> float:
    """Equivalent noise bandwidth in bins."""
    w = window(name, n).astype(float)
    return float(n * np.sum(w**2) / np.sum(w) ** 2)


def to_complex(i: np.ndarray, q: np.ndarray) -> np.ndarray:
    z = np.empty(len(i), np.complex64)
    z.real, z.imag = i, q
    z *= np.float32(1 / FULL_SCALE)
    return z


def power_spectra(z: np.ndarray, name: str, n: int, hop: int) -> np.ndarray:
    """Power of each bin for each transform, in FFT order. ``z`` has to hold n + k * hop samples."""
    w = window(name, n)
    blocks = np.lib.stride_tricks.sliding_window_view(z, n)[::hop]
    f = np.fft.fft(blocks * w, axis=1)
    p = f.real**2
    p += f.imag**2
    p *= np.float32(1 / float(w.sum(dtype=float)) ** 2)
    return p


def db(p) -> np.ndarray:
    return 10 * np.log10(np.maximum(p, FLOOR))


def noise_floor(p: np.ndarray, transforms: float, quantile: float = 0.25) -> float:
    """Mean noise power per bin, from the weakest quarter of the bins.

    The bins of averaged noise follow a gamma distribution. Its quantile (Wilson and Hilferty) turns the observed quarter
    value into the mean. Signals raise the result only when they fill clearly more than half of the band.
    """
    k = max(1.0, transforms)
    z = -0.6744897501960817  # quarter of the normal distribution
    ratio = (1 - 1 / (9 * k) + z / (3 * math.sqrt(k))) ** 3
    return max(float(np.quantile(p, quantile)) / ratio, FLOOR)


def peak(p: np.ndarray, name: str = "") -> tuple[float, float]:
    """Position in bins and power of the highest peak, from a parabola through three levels in dB.

    The level of a tone between two bins is then right within 0.1 dB for Blackman-Harris and 0.35 dB for Hann. The flat top
    window needs no correction of the level: that is its purpose.
    """
    k = int(np.argmax(p))
    if k in (0, len(p) - 1):
        return float(k), float(p[k])
    a, b, c = (float(x) for x in db(p[k - 1 : k + 2]))
    curve = a - 2 * b + c
    if curve >= 0:
        return float(k), float(p[k])
    shift = 0.5 * (a - c) / curve
    if name == "flat-top":
        return k + shift, float(p[k])
    return k + shift, 10 ** ((b - 0.25 * (a - c) * shift) / 10)


def occupied_bandwidth(p: np.ndarray, noise: float, transforms: float, percent: float = 99.0) -> tuple[float, float] | None:
    """Lower and upper edge in bins. Beyond each edge lies half of the remaining power.

    The noise floor is subtracted first, and bins that do not stand clear of it count as empty. The result is None when
    fewer than half a percent of the power, or nothing, stands clear.
    """
    threshold = noise * max(2.0, 1 + 6 / math.sqrt(max(1.0, transforms)), 0.0)
    if transforms < 4:
        threshold = noise * 12  # single transforms scatter widely
    signal = np.where(p > threshold, p - noise, 0.0).astype(float)
    total = signal.sum()
    if total <= 0:
        return None
    cumulative = np.concatenate(([0.0], np.cumsum(signal))) / total
    edges = np.arange(len(p) + 1) - 0.5
    tail = (1 - percent / 100) / 2

    def crossing(level: float, side: str) -> float:
        k = int(np.clip(np.searchsorted(cumulative, level, side), 1, len(p)))
        step = cumulative[k] - cumulative[k - 1]
        return float(edges[k - 1] + (level - cumulative[k - 1]) / step) if step > 0 else float(edges[k])

    return crossing(tail, "right"), crossing(1 - tail, "left")


def band_power(p: np.ndarray, enbw_bins: float) -> float:
    """Power in a range of bins. The noise bandwidth of the window is taken out."""
    return float(np.sum(p, dtype=float)) / enbw_bins


def reduce_max(x: np.ndarray, columns: int) -> np.ndarray:
    """Fewer columns, each with the highest value of its bins."""
    if len(x) <= columns:
        return x
    step = -(-len(x) // columns)
    if len(x) % step:
        x = np.concatenate((x, np.full(step - len(x) % step, x[-1], x.dtype)))
    return x.reshape(-1, step).max(axis=1)
