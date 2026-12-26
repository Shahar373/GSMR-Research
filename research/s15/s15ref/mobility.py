"""Doppler shift and what follows from it. Angles are between the velocity and the direction towards the source."""

from __future__ import annotations

import math

from .checks import C0, finite, non_negative, positive
from .numerics import bessel_j0, bisect


def wavelength_m(freq_hz: float) -> float:
    return C0 / positive("freq_hz", freq_hz)


def kmh_to_ms(speed_kmh: float) -> float:
    return non_negative("speed_kmh", speed_kmh) * 1000 / 3600


def doppler_hz(speed_ms: float, freq_hz: float, angle_rad: float = 0.0) -> float:
    """First-order shift v cos(angle) / wavelength; positive while approaching."""
    return non_negative("speed_ms", speed_ms) * math.cos(finite("angle_rad", angle_rad)) / wavelength_m(freq_hz)


def doppler_exact_hz(speed_ms: float, freq_hz: float, angle_rad: float = 0.0) -> float:
    """Special relativity, moving receiver, angle in the frame of the source: f (gamma (1 + beta cos a) - 1)."""
    b = non_negative("speed_ms", speed_ms) / C0
    if b >= 1:
        raise ValueError("speed_ms must be below the speed of light")
    g_minus_1 = b * b / (math.sqrt(1 - b * b) * (1 + math.sqrt(1 - b * b)))  # gamma - 1 without cancellation
    return positive("freq_hz", freq_hz) * (g_minus_1 + (1 + g_minus_1) * b * math.cos(finite("angle_rad", angle_rad)))


def passage(speed_ms: float, freq_hz: float, lateral_m: float, along_m: float) -> tuple[float, float]:
    """Shift and its rate next to a mast, from r(t) = sqrt(s^2 + d^2) and f = -(dr/dt) / wavelength."""
    v, lam, d = non_negative("speed_ms", speed_ms), wavelength_m(freq_hz), positive("lateral_m", lateral_m)
    r = math.hypot(finite("along_m", along_m), d)
    return v / lam * along_m / r, -(v * v) / lam * d * d / r**3


def coherence_time_s(doppler_max_hz: float, correlation: float = 0.5) -> float:
    """First lag at which the correlation J0(2 pi fd t) of isotropic scattering falls to ``correlation``."""
    if not 0 < correlation < 1:
        raise ValueError("correlation must lie in (0, 1)")
    if non_negative("doppler_max_hz", doppler_max_hz) == 0:
        return math.inf
    return bisect(lambda x: bessel_j0(x) - correlation, 0.0, 2.4) / (2 * math.pi * doppler_max_hz)
