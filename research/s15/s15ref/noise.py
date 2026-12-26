"""Noise power, converters, spectrum floors and the uncertainty of counted errors."""

from __future__ import annotations

import math

from .checks import K_B, T0, non_negative, positive
from .numerics import binomial_cdf, bisect, gamma_tail


def noise_dbm(bandwidth_hz: float, noise_figure_db: float = 0.0, source_k: float = T0) -> float:
    """Source at ``source_k`` plus a receiver that adds (F - 1) k T0 B."""
    f = 10 ** (non_negative("noise_figure_db", noise_figure_db) / 10)
    return 10 * math.log10(K_B * positive("bandwidth_hz", bandwidth_hz) * (positive("source_k", source_k) + (f - 1) * T0) * 1000)


def sine_quantiser_db(bits: int) -> float:
    """Signal-to-error ratio of a full-scale sine in a mid-rise quantiser, averaged exactly over the phase.

    Within one level q the error integral over the phase has an elementary primitive, so no uniform-error model is needed.
    """
    half, step = 2 ** (bits - 1), 2.0 ** (1 - bits)
    primitive = lambda q, a: q * q * a + 2 * q * math.cos(a) + a / 2 - math.sin(2 * a) / 4
    parts = []
    for k in range(half):  # positive half; the error is odd
        lo, hi = math.asin(k * step), math.asin(min(1.0, (k + 1) * step))
        q = (k + 0.5) * step
        parts.append(primitive(q, hi) - primitive(q, lo))
    return 10 * math.log10(0.5 / (math.fsum(parts) / (math.pi / 2)))


def evm_phase_noise(sigma_rad: float, *, scaled: bool) -> float:
    """Error vector of a unit phasor with Gaussian phase error: against the fixed reference, or after the best scaling."""
    s2 = non_negative("sigma_rad", sigma_rad) ** 2
    return math.sqrt(math.expm1(s2)) if scaled else math.sqrt(-2 * math.expm1(-s2 / 2))


# --- averaged periodograms ------------------------------------------------------

def periodogram_quantile(looks: int, probability: float) -> float:
    """Quantile of the mean of ``looks`` independent noise periodogram bins, relative to the true mean."""
    return bisect(lambda u: 1 - gamma_tail(looks, looks * u) - probability, 1e-9, 60.0)


def quantile_floor_bias_db(looks: int, probability: float = 0.25) -> float:
    """Error of a noise floor that is read off as a quantile of the bins and not corrected."""
    return 10 * math.log10(periodogram_quantile(looks, probability))


def false_signal_share(looks: int, threshold_db: float, probability: float = 0.25) -> float:
    """Share of pure-noise bins that stand more than ``threshold_db`` above such a floor."""
    return gamma_tail(looks, looks * periodogram_quantile(looks, probability) * 10 ** (threshold_db / 10))


# --- counted errors ----------------------------------------------------------------

def clopper_pearson(errors: int, trials: int, confidence: float = 0.95) -> tuple[float, float]:
    """Limits at which the observed count sits exactly at the edge of either binomial tail."""
    if not 0 <= errors <= trials or trials < 1:
        raise ValueError("errors must lie in [0, trials]")
    tail = (1 - confidence) / 2
    lo = 0.0 if errors == 0 else bisect(lambda p: 1 - binomial_cdf(errors - 1, trials, p) - tail, 0.0, errors / trials)
    hi = 1.0 if errors == trials else bisect(lambda p: binomial_cdf(errors, trials, p) - tail, errors / trials, 1.0)
    return lo, hi


def binomial_z(errors: int, trials: int, expected: float, burst: float = 1.0) -> float:
    """Distance of a count from its expectation in standard deviations. ``burst`` is the mean number of errors that come together."""
    return (errors - trials * expected) / math.sqrt(trials * expected * (1 - expected) * burst)
