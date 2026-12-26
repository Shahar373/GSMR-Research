"""Proposed pure functions for the desktop laboratory. A prototype: nothing in the repository uses it yet.

Rules: no Qt, no NumPy, no files, no clock and no global state. Arguments are plain numbers in the units of their names, and
results are immutable. A wrong argument raises ``InputError`` with a stable code, which the interface translates.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from . import mobility, noise

MODEL_VERSION = "1"  # to be raised whenever a number can change


class InputError(ValueError):
    """``code`` is one of NOT_A_NUMBER and OUT_OF_RANGE; ``field`` names the argument."""

    def __init__(self, code: str, field: str):
        super().__init__(f"{code}: {field}")
        self.code, self.field = code, field


def _check(field: str, value, low: float, high: float = math.inf, *, open_low: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError("NOT_A_NUMBER", field)
    if value < low or value > high or (open_low and value == low):
        raise InputError("OUT_OF_RANGE", field)
    return float(value)


@dataclass(frozen=True, slots=True)
class Mobility:
    wavelength_m: float
    speed_ms: float
    doppler_max_hz: float  # largest magnitude over all angles
    doppler_hz: float  # at the given angle; positive while approaching
    coherence_time_s: float | None  # None at standstill, where the channel does not change
    model_version: str = MODEL_VERSION
    assumptions: tuple[str, ...] = ("FIRST_ORDER_DOPPLER", "VACUUM_WAVELENGTH", "ISOTROPIC_SCATTERING_50_PERCENT")


def mobility_estimate(speed_kmh: float, freq_hz: float, angle_deg: float = 0.0) -> Mobility:
    """The calculator below the charts. The angle lies between the direction of travel and the direction to the source."""
    v = mobility.kmh_to_ms(_check("speed_kmh", speed_kmh, 0, 1000))
    f = _check("freq_hz", freq_hz, 0, 300e9, open_low=True)
    angle = math.radians(_check("angle_deg", angle_deg, -360, 360))
    top = mobility.doppler_hz(v, f)
    return Mobility(mobility.wavelength_m(f), v, top, mobility.doppler_hz(v, f, angle), mobility.coherence_time_s(top) if top else None)


def bin_offset_hz(index: int, bins: int, span_hz: float) -> float:
    """Frequency of one bin of a centred FFT relative to the centre; bin ``bins // 2`` is the centre itself."""
    if not 0 <= index < bins:
        raise InputError("OUT_OF_RANGE", "index")
    return (index - bins // 2) * _check("span_hz", span_hz, 0, open_low=True) / bins


def noise_floor_db(quantile_db: float, looks: float, probability: float = 0.25) -> float:
    """Mean noise level from a quantile of the bins of a spectrum that averages ``looks`` independent periodograms."""
    if isinstance(looks, bool) or looks != int(looks) or looks < 1:
        raise InputError("OUT_OF_RANGE", "looks")
    return _check("quantile_db", quantile_db, -math.inf) - noise.quantile_floor_bias_db(int(looks), _check("probability", probability, 0.01, 0.99))


def choose_max(values: Sequence[float], rel_tol: float = 1e-12) -> int:
    """First index within a tolerance of the maximum, so that rounding noise does not decide between equal candidates."""
    if not values:
        raise InputError("OUT_OF_RANGE", "values")
    top = max(_check("values", float(v), -math.inf) for v in values)
    return next(i for i, v in enumerate(values) if v >= top - abs(top) * rel_tol)


def counts_agree(errors_a: int, trials_a: int, errors_b: int, trials_b: int, *, limit: float = 5.0, burst: float = 1.0) -> bool:
    """Whether two counted error rates can share one true rate. ``burst`` is the mean number of errors that come together."""
    for name, e, n in (("a", errors_a, trials_a), ("b", errors_b, trials_b)):
        if n < 1 or not 0 <= e <= n:
            raise InputError("OUT_OF_RANGE", name)
    p = (errors_a + errors_b) / (trials_a + trials_b)
    spread = math.sqrt(burst * p * (1 - p) * (1 / trials_a + 1 / trials_b))
    return abs(errors_a / trials_a - errors_b / trials_b) <= limit * spread
