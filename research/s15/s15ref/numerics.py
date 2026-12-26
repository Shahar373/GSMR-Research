"""Quadrature, special functions and root search, each written from its definition."""

from __future__ import annotations

import math
from functools import lru_cache


@lru_cache(maxsize=None)
def gauss_legendre(n: int) -> tuple[tuple[float, float], ...]:
    """Nodes and weights on [-1, 1] from Newton's iteration on the Legendre recurrence."""
    out = []
    for i in range(n):
        x = math.cos(math.pi * (i + 0.75) / (n + 0.5))
        for _ in range(100):
            p0, p1 = 1.0, x
            for k in range(2, n + 1):
                p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
            slope = n * (x * p1 - p0) / (x * x - 1)
            step = p1 / slope
            x -= step
            if abs(step) < 1e-15:
                break
        out.append((x, 2 / ((1 - x * x) * slope * slope)))
    return tuple(out)


def integrate(f, a: float, b: float, panels: int = 16, order: int = 20):
    """Composite Gauss-Legendre rule. Works for real and complex integrands."""
    h = (b - a) / panels
    values = [w * f(a + h * (p + (x + 1) / 2)) for p in range(panels) for x, w in gauss_legendre(order)]
    if isinstance(values[0], complex):
        return complex(math.fsum(v.real for v in values), math.fsum(v.imag for v in values)) * h / 2
    return math.fsum(values) * h / 2


def bisect(f, lo: float, hi: float) -> float:
    """Root of a function with one sign change, to the resolution of a float."""
    flo = f(lo)
    if flo == 0:
        return lo
    if flo * f(hi) > 0:
        raise ValueError("no sign change in the interval")
    for _ in range(200):
        mid = (lo + hi) / 2
        if mid in (lo, hi):
            break
        if flo * f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def q_function(x: float) -> float:
    return 0.5 * math.erfc(x / math.sqrt(2))


def bessel_j0(x: float) -> float:
    """J0 from its integral. The trapezoid rule converges faster than any power for a periodic integrand."""
    n = 32 + int(abs(x))
    return math.fsum(math.cos(x * math.sin(math.pi * (k + 0.5) / n)) for k in range(n)) / n


def bessel_i0e(x: float) -> float:
    """exp(-|x|) I0(x) from its integral, without overflow."""
    n = 48 + int(8 * math.sqrt(abs(x)))
    return math.fsum(math.exp(abs(x) * (math.cos(2 * math.pi * (k + 0.5) / n) - 1)) for k in range(n)) / n


def fresnel_cs(v: float) -> tuple[float, float]:
    """C(v) and S(v), the integrals of cos and sin of pi t^2 / 2 from zero."""
    panels = 2 + int(v * v)
    z = integrate(lambda t: complex(math.cos(math.pi * t * t / 2), math.sin(math.pi * t * t / 2)), 0.0, abs(v), panels)
    sign = math.copysign(1.0, v)
    return sign * z.real, sign * z.imag


def gamma_tail(k: int, x: float) -> float:
    """P(Gamma(k) > x) for integer k: the probability of fewer than k events of a Poisson process with mean x."""
    if x <= 0:
        return 1.0
    return min(1.0, math.fsum(math.exp(-x + j * math.log(x) - math.lgamma(j + 1)) for j in range(k)))


def binomial_cdf(k: int, n: int, p: float) -> float:
    """P(at most k successes). Sums the tail on the side of k away from the mean, where the terms only decrease."""
    if k < 0:
        return 0.0
    if k >= n or p <= 0:
        return 1.0
    if p >= 1:
        return 0.0
    if k > n * p:
        return 1.0 - binomial_cdf(n - k - 1, n, 1 - p)
    term = math.exp(math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1) + k * math.log(p) + (n - k) * math.log1p(-p))
    total, ratio = [term], (1 - p) / p
    for j in range(k, 0, -1):
        term *= j / (n - j + 1) * ratio
        total.append(term)
        if term < 1e-18 * total[0]:
            break
    return min(1.0, math.fsum(total))


def solve_linear(a, b):
    """Gaussian elimination with pivoting. Exact when the entries are ``fractions.Fraction``."""
    n = len(b)
    m = [list(row) + [v] for row, v in zip(a, b)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        if m[p][c] == 0:
            raise ZeroDivisionError("singular matrix")
        m[c], m[p] = m[p], m[c]
        for r in range(c + 1, n):
            f = m[r][c] / m[c][c]
            if f:
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    x = [0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][c] * x[c] for c in range(r + 1, n))) / m[r][r]
    return x
