"""Monte Carlo bookkeeping: seeding, stopping rules and confidence intervals."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from scipy.stats import beta, norm

from .units import positive_int


def rng_for(seed, *labels):
    """Independent generator for a (seed, label...) pair.

    Labels are hashed into the seed sequence, so adding an experiment or a
    sweep point does not change the random stream of any other one.
    """
    if isinstance(seed, bool) or int(seed) != seed or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    words = [int.from_bytes(str(x).encode(), "little") for x in labels]
    return np.random.default_rng(np.random.SeedSequence([int(seed), *words]))


def _check(errors, trials, confidence):
    trials = positive_int("trials", trials)
    if not 0 <= errors <= trials:
        raise ValueError("errors must lie in [0, trials]")
    if not 0 < confidence < 1:
        raise ValueError("confidence must lie in (0, 1)")
    return trials


def wilson_interval(errors, trials, confidence=0.95):
    n = _check(errors, trials, confidence)
    z = norm.ppf(0.5 + confidence / 2)
    p = errors / n
    den = 1 + z**2 / n
    mid = (p + z**2 / (2 * n)) / den
    half = z / den * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    lo = 0.0 if errors == 0 else max(0.0, mid - half)
    hi = 1.0 if errors == n else min(1.0, mid + half)
    return float(lo), float(hi)


def clopper_pearson_interval(errors, trials, confidence=0.95):
    """Exact (conservative) binomial interval."""
    n = _check(errors, trials, confidence)
    a = 1 - confidence
    lo = 0.0 if errors == 0 else beta.ppf(a / 2, errors, n - errors + 1)
    hi = 1.0 if errors == n else beta.ppf(1 - a / 2, errors + 1, n - errors)
    return float(lo), float(hi)


@dataclass(frozen=True)
class ErrorEstimate:
    errors: int
    trials: int
    rate: float
    ci_low: float
    ci_high: float
    confidence: float

    def contains(self, value) -> bool:
        return self.ci_low <= value <= self.ci_high

    def as_dict(self):
        return asdict(self)


def estimate(errors, trials, confidence=0.95):
    lo, hi = clopper_pearson_interval(int(errors), int(trials), confidence)
    return ErrorEstimate(int(errors), int(trials), errors / trials, lo, hi, confidence)


def run_error_count(batch, rng, *, min_errors=200, max_trials=2_000_000, confidence=0.95):
    """Repeat ``batch(rng) -> (errors, trials)`` until enough errors or trials.

    Stopping on an error count biases the point estimate slightly, by order
    1/min_errors; the returned interval ignores that bias. The interval also
    assumes independent trials, which bit errors in a sequence detector or a
    fading block are not: in those cases it is optimistic.
    """
    errors = trials = 0
    while errors < min_errors and trials < max_trials:
        e, n = batch(rng)
        errors += int(e)
        trials += int(n)
    return estimate(errors, trials, confidence)


def mean_interval(samples, confidence=0.95):
    """Normal-approximation interval for a mean; returns (mean, low, high)."""
    x = np.asarray(samples, float)
    if x.size < 2:
        raise ValueError("at least two samples are required")
    half = norm.ppf(0.5 + confidence / 2) * x.std(ddof=1) / np.sqrt(x.size)
    return float(x.mean()), float(x.mean() - half), float(x.mean() + half)
