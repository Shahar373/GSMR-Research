"""Generic baseband modulators: linear constellations and binary/M-ary CPM."""

from __future__ import annotations

import numpy as np
from scipy.special import erfc

from .units import positive, positive_int


def random_bits(n, rng):
    return rng.integers(0, 2, int(n), dtype=np.int8)


# --- linear constellations --------------------------------------------------

def _gray(n):
    return n ^ (n >> 1)


def psk_constellation(order):
    """Unit-energy Gray-labelled M-PSK; index = integer value of the bit group."""
    m = positive_int("order", order)
    if m < 2 or m & (m - 1):
        raise ValueError("order must be a power of two >= 2")
    points = np.empty(m, complex)
    offset = np.pi / 4 if m == 4 else 0.0
    for k in range(m):
        points[_gray(k)] = np.exp(1j * (2 * np.pi * k / m + offset))
    return points


def qam_constellation(order):
    """Unit-energy Gray-labelled square M-QAM."""
    m = positive_int("order", order)
    side = int(round(np.sqrt(m)))
    if side * side != m or side & (side - 1) or side < 2:
        raise ValueError("order must be 4, 16, 64, ...")
    bits = int(np.log2(side))
    pam = np.empty(side)
    for k in range(side):
        pam[_gray(k)] = 2 * k - side + 1
    idx = np.arange(m)
    pts = pam[idx >> bits] + 1j * pam[idx & (side - 1)]
    return pts / np.sqrt(np.mean(np.abs(pts) ** 2))


def bits_to_index(bits, bits_per_symbol):
    b = np.asarray(bits)
    if b.shape[-1] % bits_per_symbol:
        raise ValueError("bit count must be a multiple of bits_per_symbol")
    weights = 1 << np.arange(bits_per_symbol - 1, -1, -1)
    return b.reshape(b.shape[:-1] + (-1, bits_per_symbol)) @ weights


def index_to_bits(index, bits_per_symbol):
    idx = np.asarray(index)
    shifts = np.arange(bits_per_symbol - 1, -1, -1)
    return ((idx[..., None] >> shifts) & 1).reshape(idx.shape[:-1] + (-1,)).astype(np.int8)


def map_symbols(bits, constellation):
    return constellation[bits_to_index(bits, int(np.log2(len(constellation))))]


def nearest_symbol(received, constellation):
    """Minimum-distance decisions, returned as constellation indices."""
    r = np.asarray(received)
    best = np.zeros(r.shape, dtype=np.int64)
    dist = np.full(r.shape, np.inf)
    for i, point in enumerate(constellation):
        d = np.abs(r - point) ** 2
        better = d < dist
        best[better] = i
        dist[better] = d[better]
    return best


_DQPSK_STEP = {0b00: np.pi / 4, 0b01: 3 * np.pi / 4, 0b11: -3 * np.pi / 4, 0b10: -np.pi / 4}


def pi4dqpsk_modulate(bits):
    """pi/4-DQPSK symbols including one leading reference symbol."""
    idx = bits_to_index(bits, 2)
    table = np.array([_DQPSK_STEP[k] for k in range(4)])
    return np.exp(1j * np.concatenate([[0.0], np.cumsum(table[idx])]))


def pi4dqpsk_demodulate(received):
    """Differential detection; no carrier phase reference is required."""
    r = np.asarray(received)
    d = r[1:] * np.conj(r[:-1])
    b0 = (d.imag < 0).astype(np.int8)
    b1 = (d.real < 0).astype(np.int8)
    return np.stack([b0, b1], axis=-1).reshape(-1)


# --- pulse shaping ----------------------------------------------------------

def root_raised_cosine(rolloff, sps, span):
    """Unit-energy RRC taps over ``span`` symbols (odd length)."""
    if not 0 < rolloff <= 1:
        raise ValueError("rolloff must lie in (0, 1]")
    sps, span = positive_int("sps", sps), positive_int("span", span)
    n = np.arange(-(span * sps) // 2, (span * sps) // 2 + 1)
    t = n / sps
    b = rolloff
    h = np.empty(t.size)
    zero = np.isclose(t, 0)
    sing = np.isclose(np.abs(t), 1 / (4 * b))
    h[zero] = 1 - b + 4 * b / np.pi
    h[sing] = b / np.sqrt(2) * ((1 + 2 / np.pi) * np.sin(np.pi / (4 * b))
                                + (1 - 2 / np.pi) * np.cos(np.pi / (4 * b)))
    g = ~(zero | sing)
    tg = t[g]
    h[g] = (np.sin(np.pi * tg * (1 - b)) + 4 * b * tg * np.cos(np.pi * tg * (1 + b))) / (
        np.pi * tg * (1 - (4 * b * tg) ** 2))
    return h / np.sqrt(np.sum(h**2))


def shape_linear(symbols, taps, sps):
    """Upsample and filter; unit-energy taps keep mean symbol energy at Es=1."""
    up = np.zeros(len(symbols) * sps, complex)
    up[::sps] = symbols
    return np.convolve(up, taps)


# --- continuous phase modulation --------------------------------------------

def frequency_pulse(kind, sps, *, length=None, bt=None):
    """Frequency pulse g sampled at mid-points, with sum(g)/sps = 1/2.

    kind: ``"rec"`` (rectangular), ``"rc"`` (raised cosine) or ``"gauss"``
    (rectangular bit through a Gaussian low-pass of normalised 3 dB
    bandwidth ``bt``). ``length`` is the duration in symbols.

    Time is in symbol periods. Truncation of the Gaussian pulse is compensated
    by renormalising its area, so a symbol always contributes a total phase of
    pi h.
    """
    sps = positive_int("sps", sps)
    if kind == "gauss":
        if bt is None:
            raise ValueError("bt is required for a Gaussian pulse")
        bt = float(positive("bt", bt))
        length = positive_int("length", length if length is not None else max(2, int(np.ceil(1 / bt)) + 1))
        t = (np.arange(length * sps) + 0.5) / sps - length / 2
        k = 2 * np.pi * bt / np.sqrt(np.log(2))
        qf = lambda x: 0.5 * erfc(x / np.sqrt(2))
        g = 0.5 * (qf(k * (t - 0.5)) - qf(k * (t + 0.5)))
    else:
        length = positive_int("length", length if length is not None else 1)
        t = (np.arange(length * sps) + 0.5) / sps
        if kind == "rec":
            g = np.full(t.size, 1 / (2 * length))
        elif kind == "rc":
            g = (1 - np.cos(2 * np.pi * t / length)) / (2 * length)
        else:
            raise ValueError("kind must be 'rec', 'rc' or 'gauss'")
    return g * (0.5 * sps / g.sum())


def cpm_phase(symbols, pulse, sps, h=0.5):
    """Excess phase in rad, 2 pi h sum a_i q(t - iT), for one symbol sequence.

    ``symbols`` are odd integers (+/-1, +/-3, ...). The phase is returned at
    sample instants t = (k+1)/sps, the ends of the integration steps.
    """
    a = np.asarray(symbols, float)
    if np.any(np.abs(a) % 2 != 1):
        raise ValueError("CPM symbols must be odd integers")
    up = np.zeros(a.shape[-1] * sps)
    up[::sps] = a
    freq = np.convolve(up, pulse)[: up.size]
    return 2 * np.pi * float(positive("h", h)) * np.cumsum(freq) / sps


def cpm_modulate(symbols, pulse, sps, h=0.5):
    """Unit-envelope CPM waveform."""
    return np.exp(1j * cpm_phase(symbols, pulse, sps, h))


def bits_to_bipolar(bits):
    """0 -> +1, 1 -> -1."""
    return 1 - 2 * np.asarray(bits, dtype=int)


def instantaneous_frequency(x, sample_rate_hz):
    """Discrete phase derivative in Hz, one sample shorter than ``x``."""
    x = np.asarray(x)
    return np.angle(x[1:] * np.conj(x[:-1])) * sample_rate_hz / (2 * np.pi)


def papr_db(x):
    p = np.abs(np.asarray(x)) ** 2
    return float(10 * np.log10(p.max() / p.mean()))


def rapp_amplifier(x, backoff_db, smoothness=2.0):
    """Memoryless Rapp AM/AM saturation model; output kept near input scale.

    ``backoff_db`` is saturated output power over mean input power.
    """
    x = np.asarray(x)
    sat = np.sqrt(np.mean(np.abs(x) ** 2) * 10 ** (backoff_db / 10))
    return x / (1 + (np.abs(x) / sat) ** (2 * smoothness)) ** (1 / (2 * smoothness))
