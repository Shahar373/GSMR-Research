"""Doppler geometry, coherence time and conceptual cell-change timing."""

from __future__ import annotations

import numpy as np
from scipy.optimize import brentq
from scipy.special import j0

from .units import C0, finite, kmh_to_ms, non_negative, positive


def max_doppler_hz(speed_kmh, freq_hz):
    """v f / c, the shift for motion straight along the propagation path."""
    return non_negative("speed", kmh_to_ms(speed_kmh)) * positive("freq_hz", freq_hz) / C0


def doppler_shift_hz(speed_kmh, freq_hz, angle_rad):
    """First-order shift; angle is between velocity and the direction to the source."""
    return max_doppler_hz(speed_kmh, freq_hz) * np.cos(finite("angle_rad", angle_rad))


def relativistic_correction_hz(speed_kmh, freq_hz):
    """Second-order term f v^2 / (2 c^2); shows why it is ignored on railways."""
    return freq_hz * (kmh_to_ms(speed_kmh) / C0) ** 2 / 2


def flyby(speed_kmh, freq_hz, lateral_m, along_m):
    """Doppler shift and its rate while passing a mast.

    ``along_m`` is distance still to travel to the point of closest approach
    (negative after passing). Returns (shift_hz, rate_hz_per_s).
    """
    v = kmh_to_ms(speed_kmh)
    a = finite("along_m", along_m)
    d = float(positive("lateral_m", lateral_m))
    r = np.hypot(a, d)
    fd = max_doppler_hz(speed_kmh, freq_hz)
    return fd * a / r, -fd * v * d**2 / r**3


def max_doppler_rate(speed_kmh, freq_hz, lateral_m):
    """Peak |df/dt| = v^2 f / (c d), reached at closest approach."""
    return max_doppler_hz(speed_kmh, freq_hz) * kmh_to_ms(speed_kmh) / positive("lateral_m", lateral_m)


_X50 = brentq(lambda x: j0(x) - 0.5, 0.1, 2.4)  # J0(x) = 0.5


def coherence_time_s(speed_kmh, freq_hz, rule="correlation50"):
    """Coherence time for isotropic scatter; ``inf`` at zero speed.

    rule: ``"correlation50"`` solves J0(2 pi fd T)=0.5 (0.2420/fd);
    ``"clarke"`` is 9/(16 pi fd); ``"geometric"`` is 0.423/fd, the geometric
    mean of 1/fd and the Clarke value; ``"inverse"`` is 1/fd. The spread, a
    factor of nearly six, is definitional and not physical.
    """
    fd = np.asarray(max_doppler_hz(speed_kmh, freq_hz), float)
    const = {"correlation50": _X50 / (2 * np.pi), "clarke": 9 / (16 * np.pi),
             "geometric": np.sqrt(9 / (16 * np.pi)), "inverse": 1.0}
    if rule not in const:
        raise ValueError(f"rule must be one of {sorted(const)}")
    with np.errstate(divide="ignore"):
        return (const[rule] / fd)[()]


def wavelengths_per_second(speed_kmh, freq_hz):
    return max_doppler_hz(speed_kmh, freq_hz)


def two_way_frequency_uncertainty_hz(speed_kmh, freq_hz, clock_ppm=0.0):
    """Worst-case offset at the fixed end when the mobile locks its own
    reference to the Doppler-shifted downlink and transmits from it."""
    return 2 * max_doppler_hz(speed_kmh, freq_hz) + freq_hz * float(non_negative("clock_ppm", clock_ppm)) * 1e-6


def required_overlap_m(speed_kmh, measure_s, decide_s, execute_s, attempts=1):
    """Track length consumed by a cell change; ``attempts`` repeats the last two."""
    t = float(non_negative("measure_s", measure_s)) + attempts * (
        float(non_negative("decide_s", decide_s)) + float(non_negative("execute_s", execute_s)))
    return kmh_to_ms(speed_kmh) * t


def simulate_cell_change(speed_kmh, *, spacing_m, exponent, shadow_sigma_db, decorr_m,
                         hysteresis_db, filter_s, dwell_s, step_s, rng, trials=200):
    """Conceptual two-site cell change on a straight fictional track.

    Both sites use the same power and a log-distance law; shadowing on the two
    links is independent. The averaged level difference must exceed the
    hysteresis for ``dwell_s`` before the serving site changes. Returns
    (position of first change per trial with nan if none, change count).
    """
    from .pathloss import correlated_shadowing_db

    v = float(kmh_to_ms(speed_kmh))
    if v <= 0:
        raise ValueError("speed must be > 0")
    x = np.arange(0.05 * spacing_m, 0.95 * spacing_m, v * step_s)
    alpha = 1 - np.exp(-step_s / filter_s)
    need = max(1, int(round(dwell_s / step_s)))
    base = 10 * exponent * np.log10(x / (spacing_m - x))  # B minus A, dB
    first, counts = np.full(trials, np.nan), np.zeros(trials, int)
    for k in range(trials):
        diff = base + (correlated_shadowing_db(x.size, v * step_s, shadow_sigma_db, decorr_m, rng)
                       - correlated_shadowing_db(x.size, v * step_s, shadow_sigma_db, decorr_m, rng))
        avg, serving_b, run = diff[0], False, 0
        for i in range(x.size):
            avg += alpha * (diff[i] - avg)
            better = avg < -hysteresis_db if serving_b else avg > hysteresis_db
            run = run + 1 if better else 0
            if run >= need:
                serving_b, run = not serving_b, 0
                counts[k] += 1
                if np.isnan(first[k]):
                    first[k] = x[i]
    return first, counts
