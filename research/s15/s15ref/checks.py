"""Constants and argument checks shared by the reference models."""

from __future__ import annotations

import math

C0 = 299_792_458.0  # m/s, exact by the definition of the metre
K_B = 1.380_649e-23  # J/K, exact by the definition of the kelvin
T0 = 290.0  # K, reference temperature of a noise figure
EPS0 = 8.854_187_818_8e-12  # F/m, CODATA 2022
MU0_C0 = 1 / (EPS0 * C0)  # ohm, wave impedance of free space
DB = 10 / math.log(10)  # decibels per neper of power


def finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def positive(name: str, value: float) -> float:
    if finite(name, value) <= 0:
        raise ValueError(f"{name} must be > 0")
    return float(value)


def non_negative(name: str, value: float) -> float:
    if finite(name, value) < 0:
        raise ValueError(f"{name} must be >= 0")
    return float(value)
