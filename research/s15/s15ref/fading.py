"""Fading statistics and error rates averaged over fading, by integration over the density and not by closed forms."""

from __future__ import annotations

import math

from .checks import finite, non_negative, positive
from .numerics import bessel_i0e, bessel_j0, gamma_tail, integrate, q_function


def average_over_power(f, density, upper: float) -> float:
    """Mean of f(u) for a power u with the given density. The substitution u = x^2 removes the square root at zero."""
    return integrate(lambda x: 2 * x * density(x * x) * f(x * x), 0.0, math.sqrt(upper), 40)


def bpsk_rice(mean_ebn0: float, k_factor: float = 0.0) -> float:
    """Coherent BPSK; ``k_factor`` = 0 is Rayleigh fading. Both arguments are linear ratios."""
    g, k = non_negative("mean_ebn0", mean_ebn0), non_negative("k_factor", k_factor)
    # Conditional error rate Q(sqrt(2 g u)); beyond u = 40 / g it no longer contributes.
    density = lambda u: (1 + k) * math.exp(-((math.sqrt((1 + k) * u) - math.sqrt(k)) ** 2)) * bessel_i0e(2 * math.sqrt(k * (1 + k) * u))
    upper = min(40 / g if g else math.inf, (math.sqrt(k) + 7) ** 2 / (1 + k))
    return average_over_power(lambda u: q_function(math.sqrt(2 * g * u)), density, upper) if g else 0.5


def bpsk_mrc(branch_ebn0: float, branches: int) -> float:
    """BPSK after maximal-ratio combining: the summed power of L Rayleigh branches is Gamma distributed."""
    g = non_negative("branch_ebn0", branch_ebn0)
    if g == 0:
        return 0.5
    density = lambda u: math.exp((branches - 1) * math.log(u) - u - math.lgamma(branches))
    return average_over_power(lambda u: q_function(math.sqrt(2 * g * u)), density, min(40 / g, 60.0))


def mrc_outage(x: float, branches: int) -> float:
    return 1 - gamma_tail(branches, non_negative("x", x))


def dbpsk_floor(doppler_max_hz: float, symbol_rate_hz: float) -> float:
    """Noise-free differential BPSK. Given the first gain h0, the second is rho h0 plus noise of variance 1 - rho^2.

    The decision fails when that noise beats rho |h0|, so the rate is the Rayleigh average of Q at the mean ratio
    rho^2 / (1 - rho^2). The integral has the closed form (1 - rho) / 2; both are compared in the tests.
    """
    rho = bessel_j0(2 * math.pi * non_negative("doppler_max_hz", doppler_max_hz) / positive("symbol_rate_hz", symbol_rate_hz))
    return (1 - rho) / 2


def crossing_rate_hz(rho: float, doppler_max_hz: float) -> float:
    """Crossings of rho times the rms level by a continuous Rayleigh envelope, in one direction, per second (Rice)."""
    # The slope of the envelope is Gaussian with variance (pi fd)^2 for unit power, and independent of the level.
    spread = math.pi * non_negative("doppler_max_hz", doppler_max_hz)
    mean_positive_slope = spread / math.sqrt(2 * math.pi)
    return 2 * non_negative("rho", rho) * math.exp(-rho * rho) * mean_positive_slope


def fade_duration_s(rho: float, doppler_max_hz: float) -> float:
    return -math.expm1(-rho * rho) / crossing_rate_hz(positive("rho", rho), positive("doppler_max_hz", doppler_max_hz))


def both_below(rho: float, correlation: float) -> float:
    """P(two samples of a Rayleigh envelope both lie below rho times rms) for the complex correlation between them.

    Given a common geometric index k both powers are Gamma(k + 1), so the probability is a weighted sum of squares.
    """
    c2 = correlation * correlation
    if c2 >= 1:
        return -math.expm1(-rho * rho)
    x = rho * rho / (1 - c2)
    total, below, weight, k = [], 1.0, 1 - c2, 0
    while weight * below * below > 1e-18 or k < x:
        below = max(0.0, below - math.exp(-x + k * math.log(x) - math.lgamma(k + 1))) if x else 0.0
        total.append(weight * below * below)
        weight *= c2
        k += 1
    return math.fsum(total)


def crossing_rate_sampled_hz(rho: float, doppler_max_hz: float, sample_rate_hz: float) -> float:
    """What a counter on samples sees: it misses every fade that begins and ends between two samples."""
    corr = bessel_j0(2 * math.pi * doppler_max_hz / sample_rate_hz)
    return sample_rate_hz * (-math.expm1(-rho * rho) - both_below(rho, corr))


def correlation(doppler_max_hz: float, lag_s: float) -> float:
    return bessel_j0(2 * math.pi * non_negative("doppler_max_hz", doppler_max_hz) * finite("lag_s", lag_s))


def rician_k_from_moments(mean_square: float, mean_fourth: float) -> float:
    """K from E r^2 and E r^4. With s = K / (K + 1) the moments give 2 - m4 / m2^2 = s^2."""
    s = math.sqrt(max(0.0, 2 - mean_fourth / mean_square**2))
    return s / (1 - s)


def finite_sum_outage(x: float, waves: int) -> float:
    """P(|h|^2 < x) for the sum h of ``waves`` equal waves with random phases and unit mean power, to first order in 1 / waves.

    E|h|^4 = 2 - 1/N instead of 2 gives the density exp(-u) (1 - L2(u) / 2N) with the Laguerre polynomial L2 = 1 - 2u + u^2/2.
    """
    u = non_negative("x", x)
    return -math.expm1(-u) - math.exp(-u) * (u - u * u / 2) / (2 * waves)
