"""Error rates in white noise, and continuous-phase modulation on a continuous time axis."""

from __future__ import annotations

import functools
import itertools
import math

from .checks import non_negative
from .numerics import bessel_i0e, bisect, gauss_legendre, integrate, q_function


# --- white noise; arguments are linear Eb/N0 ---------------------------------

def bpsk(ebn0: float) -> float:
    return q_function(math.sqrt(2 * non_negative("ebn0", ebn0)))


def phase_density(theta: float, esn0: float) -> float:
    """Density of the phase of a unit phasor in complex noise."""
    c = math.sqrt(esn0) * math.cos(theta)
    return math.exp(-esn0) / (2 * math.pi) + c / (2 * math.sqrt(math.pi)) * math.exp(-esn0 * math.sin(theta) ** 2) * math.erfc(-c)


def dqpsk(ebn0: float) -> float:
    """Gray DQPSK, differentially detected: the noisy phase of the first symbol is the reference of the second."""
    g = 2 * non_negative("ebn0", ebn0)
    return integrate(lambda t: phase_density(t, g) * q_function(math.sqrt(2 * g) * math.cos(math.pi / 4 - t)), -math.pi, math.pi, 40)


def fsk_noncoherent(ebn0: float, order: int) -> float:
    """Orthogonal M-FSK: the Rician envelope of the sent tone must exceed M - 1 Rayleigh envelopes."""
    g = math.log2(order) * non_negative("ebn0", ebn0)
    a = math.sqrt(2 * g)
    lost = lambda r: r * math.exp(-((r - a) ** 2) / 2) * bessel_i0e(r * a) * (1 - (-math.expm1(-r * r / 2)) ** (order - 1))
    return order / (2 * (order - 1)) * integrate(lost, 0.0, a + 9, 30)


def qam16(ebn0: float) -> float:
    """Gray 16-QAM from the decision regions of one axis with levels -3, -1, 1, 3 and 10 units of mean energy."""
    d = lambda n: q_function(n * math.sqrt(0.8 * non_negative("ebn0", ebn0)))
    sign_bit = (d(1) + d(3)) / 2
    size_bit = ((d(1) + d(3)) + (d(1) - d(5))) / 2
    return (sign_bit + size_bit) / 2


# --- continuous phase modulation with h = 1/2 --------------------------------

def phase_pulse(bt: float | None):
    """q(t) in symbol periods, from 0 to 1/2. ``None`` is MSK; otherwise a Gaussian filter, without truncation."""
    if bt is None:
        return lambda t: min(max(t + 0.5, 0.0), 1.0) / 2
    k = 2 * math.pi * bt / math.sqrt(math.log(2))
    ramp = lambda x: x * (1 - q_function(x)) + math.exp(-x * x / 2) / math.sqrt(2 * math.pi)  # integral of the normal distribution
    return lambda t: (ramp(k * (t + 0.5)) - ramp(k * (t - 0.5))) / (2 * k)


def _reach(bt):
    """Symbols on either side of the centre after which the pulse is complete to better than 1e-12."""
    return 0.5 if bt is None else 0.5 + 7.2 * math.sqrt(math.log(2)) / (2 * math.pi * bt)


@functools.lru_cache(maxsize=None)
def error_events(bt: float | None, span: int) -> tuple[tuple[float, int], ...]:
    """(squared distance over 2 Eb, number of wrong bits) of the pairs of signals that part and merge again.

    Antipodal signals have the distance 2. Patterns that differ only in sign are listed once.
    """
    q, reach, out = phase_pulse(bt), _reach(bt), []
    for n in range(2, span + 1):
        for e in itertools.product((-1, 0, 1), repeat=n):
            if e[0] != 1 or e[-1] == 0 or sum(e) % 2:  # the phases merge when the sum of 2 e is a multiple of 4
                continue
            f = lambda t: 1 - math.cos(2 * math.pi * sum(d * q(t - i) for i, d in enumerate(e)))
            out.append((integrate(f, -reach, n - 1 + reach, 4 * (n + math.ceil(2 * reach)), 10), sum(map(abs, e))))
    return tuple(sorted(out))


def min_distance(bt: float | None, span: int = 3) -> float:
    return error_events(bt, span)[0][0]


def sequence_union_bound(bt: float | None, ebn0: float, span: int = 4) -> float:
    """Upper bound on the bit error rate of ideal sequence detection; the data allow a pattern with probability 2^-w."""
    return math.fsum(2 * w * 0.5**w * q_function(math.sqrt(d2 * ebn0)) for d2, w in error_events(bt, span))


def autocorrelation(bt: float | None, lag: float) -> float:
    """Mean of s(t + lag) s*(t) over time and independent data: a product of one cosine for each symbol."""
    q, reach = phase_pulse(bt), _reach(bt)
    first, last = -math.ceil(reach) - 1, math.ceil(lag + reach) + 2
    f = lambda t: math.prod(math.cos(math.pi * (q(t + lag - i) - q(t - i))) for i in range(first, last))
    # For MSK the integrand has corners half a symbol from the grid and where t + lag passes such a point.
    cuts = sorted({-0.5, 0.5, (1 - lag) % 1 - 0.5})
    return math.fsum(integrate(f, a, b, 1 if bt is None else 2, 12) for a, b in zip(cuts, cuts[1:]) if b > a)


def occupied_bandwidth(bt: float | None, fractions: list[float]) -> list[float]:
    """Width of the band around the carrier that holds each share of the power, in symbol rates.

    The share within +/- B/2 is 2 int R(u) sin(pi B u) / (pi u) du. R vanishes beyond the pulse length plus one symbol, so
    the spectrum itself is never sampled.
    """
    end = 2 * _reach(bt) + 1
    panels, h = math.ceil(end), end / math.ceil(end)
    nodes = [((p + (x + 1) / 2) * h, w * h / 2) for p in range(panels) for x, w in gauss_legendre(24)]
    table = [(u, w * autocorrelation(bt, u)) for u, w in nodes]
    share = lambda b: 2 * math.fsum(w * math.sin(math.pi * b * u) / (math.pi * u) for u, w in table)
    return [bisect(lambda b: share(b) - f, 0.3, 4.0) for f in fractions]


def timing_evm(offset: float, rolloff: float, reach: int = 400) -> float:
    """Error vector of a raised-cosine link sampled ``offset`` symbols late: neighbours over the wanted sample."""
    def pulse(t):
        if t == 0:
            return 1.0
        edge = 1 - (2 * rolloff * t) ** 2
        sinc = math.sin(math.pi * t) / (math.pi * t)
        return sinc * (math.pi / 4 if abs(edge) < 1e-9 else math.cos(math.pi * rolloff * t) / edge)
    return math.sqrt(math.fsum(pulse(offset + k) ** 2 for k in range(-reach, reach + 1) if k)) / pulse(offset)
