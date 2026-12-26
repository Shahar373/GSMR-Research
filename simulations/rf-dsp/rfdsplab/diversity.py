"""Diversity combining on branch gains of shape (branches, samples)."""

from __future__ import annotations

from math import factorial

import numpy as np

from .units import non_negative, positive_int


def combined_power(gains, method):
    """Instantaneous SNR relative to one unit-mean branch with equal noise."""
    a = np.abs(np.atleast_2d(gains))
    if method == "selection":
        return (a**2).max(axis=0)
    if method == "equal_gain":
        return a.sum(axis=0) ** 2 / a.shape[0]
    if method == "maximal_ratio":
        return (a**2).sum(axis=0)
    raise ValueError("method must be 'selection', 'equal_gain' or 'maximal_ratio'")


def selection_outage(x, branches):
    """P(SNR < x * mean) for selection of i.i.d. Rayleigh branches."""
    return (-np.expm1(-non_negative("x", x))) ** positive_int("branches", branches)


def mrc_outage(x, branches):
    """P(SNR < x * mean branch SNR) for MRC of i.i.d. Rayleigh branches."""
    x = non_negative("x", x)
    n = positive_int("branches", branches)
    return 1 - np.exp(-x) * sum(x**k / factorial(k) for k in range(n))


def correlated_rayleigh(samples, correlation, rng, branches=2):
    """Rayleigh branches with equal complex correlation between every pair."""
    if not 0 <= correlation <= 1:
        raise ValueError("correlation must lie in [0, 1]")
    c = lambda *s: (rng.standard_normal(s) + 1j * rng.standard_normal(s)) / np.sqrt(2)
    return np.sqrt(correlation) * c(1, samples) + np.sqrt(1 - correlation) * c(branches, samples)
