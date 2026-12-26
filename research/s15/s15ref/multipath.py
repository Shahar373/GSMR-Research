"""Delay statistics, coherence bandwidth and receivers for a known symbol-spaced channel with BPSK."""

from __future__ import annotations

import cmath
import itertools
import math
from fractions import Fraction

from .numerics import integrate, q_function, solve_linear


def delay_moments_s(delays_s: list[float], powers: list[float]) -> tuple[float, float]:
    """Mean and rms spread. The variance comes from the pair differences, so nothing cancels for long common delays."""
    total = math.fsum(powers)
    p = [v / total for v in powers]
    mean = math.fsum(a * t for a, t in zip(p, delays_s))
    pairs = [p[i] * p[j] * (delays_s[i] - delays_s[j]) ** 2 for i in range(len(p)) for j in range(i)]
    return mean, math.sqrt(math.fsum(pairs))


def frequency_correlation(delays_s: list[float], powers: list[float], separation_hz: float) -> float:
    z = [a * cmath.exp(-2j * math.pi * separation_hz * t) for a, t in zip(powers, delays_s)]
    return math.hypot(math.fsum(v.real for v in z), math.fsum(v.imag for v in z)) / math.fsum(powers)


def coherence_bandwidth_hz(delays_s: list[float], powers: list[float], level: float) -> float:
    """First frequency separation at which the correlation magnitude falls to ``level``; infinite if none is found.

    |C| changes by at most 2 pi times the rms spread per hertz, so a step of (|C| - level) / slope can never pass a crossing.
    """
    slope = 2 * math.pi * delay_moments_s(delays_s, powers)[1]
    if slope == 0:
        return math.inf
    gap = lambda f: frequency_correlation(delays_s, powers, f) - level
    f, limit = 0.0, 100 / slope
    while f < limit:
        g = gap(f)
        if g < 1e-12:
            return f
        f += g / slope
    return math.inf


# --- linear equaliser ---------------------------------------------------------

def _design(channel, n_taps, noise_var):
    """Rows of the convolution matrix and W = C (C^T C + v I)^-1, for real channels."""
    size = len(channel) + n_taps - 1
    rows = [[channel[d - k] if 0 <= d - k < len(channel) else 0 for k in range(n_taps)] for d in range(size)]
    gram = [[sum(rows[d][i] * rows[d][j] for d in range(size)) + (noise_var if i == j else 0) for j in range(n_taps)] for i in range(n_taps)]
    return rows, [solve_linear(gram, row) for row in rows]


def equaliser_fit(channel, n_taps: int, noise_var):
    """1 - MMSE for every decision delay. Exact rational numbers if the arguments are ``Fraction``."""
    rows, taps = _design(channel, n_taps, noise_var)
    return [sum(a * b for a, b in zip(r, w)) for r, w in zip(rows, taps)]


def exact_fit(channel: list[str], n_taps: int, noise_var: float) -> list[Fraction]:
    """As above for decimal channel taps that are normalised to unit energy, without any rounding.

    Dividing the channel by its norm N is the same as multiplying the noise variance by N^2, which stays rational.
    """
    h = [Fraction(v) for v in channel]
    return equaliser_fit(h, n_taps, Fraction(noise_var) * sum(v * v for v in h))


def stable_argmax(values, rel_tol: float = 1e-12) -> int:
    """First index whose value equals the maximum within a tolerance. Rounding noise cannot change the answer."""
    top = max(values)
    return next(i for i, v in enumerate(values) if v >= top - abs(top) * rel_tol)


def linear_equaliser(channel: list[float], n_taps: int, noise_var: float, delay: int | None = None):
    """Taps, delay and MMSE, with the tie rule of ``stable_argmax``."""
    rows, taps = _design(channel, n_taps, noise_var)
    fit = [math.fsum(a * b for a, b in zip(r, w)) for r, w in zip(rows, taps)]
    delay = stable_argmax(fit) if delay is None else delay
    return taps[delay], delay, 1 - fit[delay]


def bpsk_error_rate(combined: list[float], delay: int, sigma: float) -> float:
    """Exact error rate for +/-1 symbols through a FIR response with real Gaussian noise of deviation ``sigma``.

    The interference is a sum of independent two-point variables. Inverting its characteristic function (Gil-Pelaez) gives
    P = 1/2 - (1/pi) int_0^inf sin(c0 t)/t prod cos(ck t) exp(-sigma^2 t^2 / 2) dt.
    """
    c0, rest = combined[delay], [c for k, c in enumerate(combined) if k != delay]
    f = lambda t: math.sin(c0 * t) / t * math.prod(math.cos(c * t) for c in rest) * math.exp(-((sigma * t) ** 2) / 2)
    upper = 9 / sigma
    return 0.5 - integrate(f, 0.0, upper, 8 + int(upper * sum(map(abs, combined)))) / math.pi


def convolve(a, b):
    return [math.fsum(a[i] * b[n - i] for i in range(max(0, n - len(b) + 1), min(len(a), n + 1))) for n in range(len(a) + len(b) - 1)]


def equalised_error_rate(channel: list[float], n_taps: int, ebn0: float, delay: int | None = None, design_noise: float | None = None) -> float:
    """BPSK after the linear equaliser. Noise has the variance N0 = 1/ebn0, half of it in the real part that decides."""
    w, d, _ = linear_equaliser(channel, n_taps, 1 / ebn0 if design_noise is None else design_noise, delay)
    return bpsk_error_rate(convolve(channel, w), d, math.sqrt(0.5 / ebn0 * math.fsum(v * v for v in w)))


def sequence_error_bounds(channel: list[float], ebn0: float, span: int = 10) -> tuple[float, float]:
    """Lower and upper bound on the bit error rate of maximum-likelihood detection of BPSK.

    An error pattern e of +1, 0, -1 with w non-zero symbols has the distance d^2 = |h * e|^2, the pairwise error rate
    Q(sqrt(2 d^2 Eb/N0)) and the probability 2^-w that the data allow it; both signs count. Runs of len(h) - 1 zeros end a
    pattern. The lower bound keeps the most likely pattern only, once and with one error.
    """
    upper, nearest, gap = [], (math.inf, 0), len(channel) - 1
    for n in range(1, span + 1):
        for tail in itertools.product((-1, 0, 1), repeat=n - 1):
            e = (1,) + tail
            if e[-1] == 0 or (n > 1 and any(not any(e[i : i + gap]) for i in range(n - gap + 1))):
                continue
            d2, w = math.fsum(v * v for v in convolve(channel, e)), sum(map(abs, e))
            nearest = min(nearest, (d2, w))
            upper.append(2 * w * 2.0**-w * q_function(math.sqrt(2 * d2 * ebn0)))
    d2, w = nearest
    return 2 * 2.0**-w * q_function(math.sqrt(2 * d2 * ebn0)), math.fsum(upper)


def pilot_error(pilots: int, taps: int, noise_var: float) -> tuple[float, float]:
    """Mean and deviation of the least-squares error over every +/-1 pilot word of full rank, by enumeration.

    The laboratory averages the same quantity over random words.
    """
    values = []
    for word in range(2 ** (pilots - 1)):  # a change of all signs changes nothing
        p = [1 - 2 * (word >> k & 1) for k in range(pilots)]
        gram = [[sum(p[n - i] * p[n - j] for n in range(taps - 1, pilots)) for j in range(taps)] for i in range(taps)]
        try:
            inverse = [solve_linear(gram, [float(i == j) for i in range(taps)])[j] for j in range(taps)]
        except ZeroDivisionError:
            continue
        if max(map(abs, inverse)) < 1e9:
            values.append(noise_var * math.fsum(inverse))
    mean = math.fsum(values) / len(values)
    return mean, math.sqrt(math.fsum((v - mean) ** 2 for v in values) / len(values))
