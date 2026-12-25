"""Additive noise, multipath and oscillator/clock impairments."""

from __future__ import annotations

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq

from .units import finite, non_negative, positive, positive_int


def awgn(x, esn0_db, rng, samples_per_symbol_energy=1.0):
    """Add circular complex noise for a given Es/N0.

    ``samples_per_symbol_energy`` is the sum of |x|^2 over one symbol: 1 for
    symbol-spaced unit-energy points or unit-energy pulse shaping, and ``sps``
    for a unit-envelope waveform at ``sps`` samples per symbol.
    """
    x = np.asarray(x)
    n0 = float(positive("samples_per_symbol_energy", samples_per_symbol_energy)) / 10 ** (
        float(finite("esn0_db", esn0_db)) / 10)
    w = rng.standard_normal(x.shape) + 1j * rng.standard_normal(x.shape)
    return x + np.sqrt(n0 / 2) * w


def frequency_offset(x, offset_hz, sample_rate_hz, phase_rad=0.0):
    n = np.arange(np.shape(x)[-1])
    return x * np.exp(1j * (2 * np.pi * float(finite("offset_hz", offset_hz)) * n
                            / float(positive("sample_rate_hz", sample_rate_hz)) + phase_rad))


def sample_clock_offset(x, ppm, delay_samples=0.0):
    """Resample as if the receiver clock ran ``ppm`` fast.

    Output sample n is the input at n/(1+ppm 1e-6)+delay, by cubic spline. Use
    at least 8 samples per symbol to keep interpolation error far below the
    effect being studied. Positions beyond the record are dropped.
    """
    x = np.asarray(x)
    ppm = float(finite("ppm", ppm))
    if abs(ppm) >= 1e5:
        raise ValueError("|ppm| must be below 100000")
    pos = np.arange(x.size) / (1 + ppm * 1e-6) + float(delay_samples)
    pos = pos[(pos >= 0) & (pos <= x.size - 1)]
    return CubicSpline(np.arange(x.size), x)(pos)


def wiener_phase_noise(n, linewidth_hz, sample_rate_hz, rng):
    """Phase of a free-running oscillator with Lorentzian linewidth (rad)."""
    var = 2 * np.pi * float(non_negative("linewidth_hz", linewidth_hz)) / float(
        positive("sample_rate_hz", sample_rate_hz))
    return np.cumsum(np.sqrt(var) * rng.standard_normal(positive_int("n", n)))


def quantize(x, bits, full_scale):
    """Mid-rise uniform quantiser per real component, clipping at full scale."""
    b = positive_int("bits", bits)
    fs = float(positive("full_scale", full_scale))
    step = 2 * fs / 2**b

    def q(v):
        return (np.clip(np.floor(v / step), -(2 ** (b - 1)), 2 ** (b - 1) - 1) + 0.5) * step

    x = np.asarray(x)
    return q(x.real) + 1j * q(x.imag) if np.iscomplexobj(x) else q(x)


# --- multipath --------------------------------------------------------------

def tapped_delay_line(x, delays_s, gains, sample_rate_hz):
    """Pass ``x`` through taps rounded to the sample grid.

    ``gains`` is (taps,) for a static channel or (taps, len(x)) for a
    time-varying one, evaluated at the output instant.
    """
    x = np.asarray(x, complex)
    d = np.rint(non_negative("delays_s", delays_s) * sample_rate_hz).astype(int)
    g = np.asarray(gains, complex)
    if g.shape[0] != d.size:
        raise ValueError("gains and delays_s must have the same number of taps")
    out = np.zeros(x.size, complex)
    for k, delay in enumerate(d):
        if delay >= x.size:
            continue
        delayed = np.concatenate([np.zeros(delay, complex), x[: x.size - delay]])
        out += g[k] * delayed
    return out


def delay_statistics(delays_s, powers_lin):
    """Mean excess delay and rms delay spread of a discrete profile (s)."""
    t = non_negative("delays_s", delays_s)
    p = non_negative("powers_lin", powers_lin)
    if t.shape != p.shape or p.sum() <= 0:
        raise ValueError("delays and powers must match and carry some power")
    p = p / p.sum()
    mean = float(np.sum(p * t))
    return mean, float(np.sqrt(max(np.sum(p * t**2) - mean**2, 0.0)))


def frequency_correlation(delays_s, powers_lin, df_hz):
    """Normalised WSSUS frequency correlation: transform of the power profile."""
    p = np.asarray(powers_lin, float)
    ph = np.exp(-2j * np.pi * np.multiply.outer(np.asarray(df_hz, float), np.asarray(delays_s, float)))
    return ph @ (p / p.sum())


def coherence_bandwidth(delays_s, powers_lin, level=0.5):
    """First separation where |frequency correlation| falls to ``level``.

    The search runs up to 5 / (rms delay spread). Returns ``inf`` if the level is
    never reached there, as for a single tap or a dominant one.
    """
    if not 0 < level < 1:
        raise ValueError("level must lie in (0, 1)")
    _, rms = delay_statistics(delays_s, powers_lin)
    if rms == 0:
        return float("inf")
    # |C(f)| cannot change faster than 2 pi * (delay span), so this step cannot
    # jump over a dip of any consequence. Blocks keep memory use flat.
    t = np.asarray(delays_s, float)
    step = 1 / (200 * (t.max() - t.min()))
    block = max(1, 2_000_000 // t.size)
    start, stop = 0, int(np.ceil(5 / rms / step))
    while start < stop:
        f = step * np.arange(start, min(start + block, stop) + 1)
        idx = np.nonzero(np.abs(frequency_correlation(t, powers_lin, f)) <= level)[0]
        if idx.size:
            break
        start += block
    else:
        return float("inf")
    i = idx[0]
    g = lambda v: float(np.abs(frequency_correlation(delays_s, powers_lin, [v]))[0] - level)
    return float(brentq(g, f[i] - step, f[i]))


def exponential_profile(rms_delay_s, spacing_s, span=8.0):
    """Discretised one-sided exponential power-delay profile, unit power."""
    t = np.arange(0, span * float(positive("rms_delay_s", rms_delay_s)), float(positive("spacing_s", spacing_s)))
    p = np.exp(-t / rms_delay_s)
    return t, p / p.sum()
