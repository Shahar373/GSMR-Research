"""Constants, unit conversions and argument checks.

Conventions used throughout the package: SI units (Hz, m, s, W, K) unless the
name says otherwise; ``_db`` is a power ratio in decibels, ``_dbm`` a level
relative to 1 mW, ``_kmh`` a speed in km/h.
"""

from __future__ import annotations

import numpy as np

C0 = 299_792_458.0  # speed of light in vacuum, m/s (exact, SI)
K_B = 1.380_649e-23  # Boltzmann constant, J/K (exact, SI)
T0 = 290.0  # reference noise temperature, K (ITU-R P.372)
EPS0 = 8.854_187_8188e-12  # vacuum permittivity, F/m (CODATA 2022)
Z0 = 376.730_313_412  # impedance of free space, ohm (CODATA 2022)


def finite(name: str, value):
    """Return ``value`` as a float array, rejecting NaN and infinity."""
    arr = np.asarray(value, dtype=float)
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} must be finite")
    return arr


def positive(name: str, value):
    arr = finite(name, value)
    if np.any(arr <= 0):
        raise ValueError(f"{name} must be > 0")
    return arr


def non_negative(name: str, value):
    arr = finite(name, value)
    if np.any(arr < 0):
        raise ValueError(f"{name} must be >= 0")
    return arr


def in_range(name: str, value, low: float, high: float):
    arr = finite(name, value)
    if np.any(arr < low) or np.any(arr > high):
        raise ValueError(f"{name} must lie in [{low:g}, {high:g}]")
    return arr


def positive_int(name: str, value) -> int:
    if isinstance(value, bool) or int(value) != value or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return int(value)


def lin_to_db(ratio):
    """Power ratio to decibels."""
    return 10.0 * np.log10(positive("ratio", ratio))


def db_to_lin(db):
    """Decibels to power ratio."""
    return 10.0 ** (finite("db", db) / 10.0)


def w_to_dbm(power_w):
    return lin_to_db(power_w) + 30.0


def dbm_to_w(power_dbm):
    return db_to_lin(finite("power_dbm", power_dbm) - 30.0)


def kmh_to_ms(speed_kmh):
    return finite("speed_kmh", speed_kmh) / 3.6


def wavelength(freq_hz):
    return C0 / positive("freq_hz", freq_hz)


def power_sum_dbm(levels_dbm):
    """Total power of independent contributions given in dBm."""
    return float(w_to_dbm(np.sum(dbm_to_w(levels_dbm))))
