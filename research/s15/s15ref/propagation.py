"""Mean path loss, diffraction, guided waves and coverage."""

from __future__ import annotations

import cmath
import math

from .checks import DB, EPS0, MU0_C0, finite, non_negative, positive
from .mobility import wavelength_m
from .numerics import bisect, fresnel_cs, integrate, q_function


def fspl_db(dist_m: float, freq_hz: float) -> float:
    """Power spread over a sphere, collected by the aperture wavelength^2 / 4 pi of an isotropic antenna."""
    density = 1 / (4 * math.pi * positive("dist_m", dist_m) ** 2)
    return -10 * math.log10(density * wavelength_m(freq_hz) ** 2 / (4 * math.pi))


def ground_permittivity(freq_hz: float, eps_r: float, sigma_s_m: float) -> complex:
    """Relative permittivity for the time factor exp(+j w t)."""
    return complex(positive("eps_r", eps_r), -non_negative("sigma_s_m", sigma_s_m) / (2 * math.pi * positive("freq_hz", freq_hz) * EPS0))


def reflection(grazing_rad: float, eps: complex, polarization: str) -> complex:
    """Reflection of a plane wave from wave impedances normal to the surface.

    The layer below acts as a load Z2 on a line Z1. For E parallel to the surface Z = 1 / kz, otherwise Z = kz / eps. The
    sign belongs to the electric field for "h" and to the magnetic field for "v", as is usual in two-ray models.
    """
    s = math.sin(grazing_rad)
    kz1, kz2 = complex(s), cmath.sqrt(eps - math.cos(grazing_rad) ** 2)
    if polarization == "h":
        z1, z2 = 1 / kz1, 1 / kz2
        return (z2 - z1) / (z2 + z1)
    if polarization == "v":
        z1, z2 = kz1, kz2 / eps
        return -(z2 - z1) / (z2 + z1)
    raise ValueError("polarization must be 'h' or 'v'")


def two_ray_db(dist_m: float, freq_hz: float, h_tx_m: float, h_rx_m: float, *, eps_r: float = 15.0, sigma_s_m: float = 0.005,
               polarization: str = "v", gamma: complex | None = None) -> float:
    d, ht, hr = positive("dist_m", dist_m), positive("h_tx_m", h_tx_m), positive("h_rx_m", h_rx_m)
    k = 2 * math.pi / wavelength_m(freq_hz)
    direct, bounced = math.hypot(d, ht - hr), math.hypot(d, ht + hr)
    if gamma is None:
        gamma = reflection(math.atan((ht + hr) / d), ground_permittivity(freq_hz, eps_r, sigma_s_m), polarization)
    # The path difference is 4 ht hr / (sum of both paths), which avoids subtracting two nearly equal lengths.
    delta = 4 * ht * hr / (direct + bounced)
    return -20 * math.log10(abs(1 / direct + gamma * cmath.exp(-1j * k * delta) / bounced) / (2 * k))


def hata_db(dist_km: float, freq_mhz: float, h_base_m: float, h_mobile_m: float, environment: str = "urban") -> float:
    """Hata's fit for a small or medium city. It is empirical, so only its transcription can be checked, not derived."""
    lf, lh = math.log10(freq_mhz), math.log10(h_base_m)
    a = (1.1 * lf - 0.7) * h_mobile_m - (1.56 * lf - 0.8)
    loss = 69.55 + 26.16 * lf - 13.82 * lh - a + (44.9 - 6.55 * lh) * math.log10(dist_km)
    extra = {"urban": 0.0, "suburban": 2 * math.log10(freq_mhz / 28) ** 2 + 5.4, "open": 4.78 * lf * lf - 18.33 * lf + 40.94}
    return loss - extra[environment]


def rma_los_db(dist_m: float, freq_hz: float, h_base_m: float, h_mobile_m: float, building_m: float = 5.0) -> float:
    """3GPP rural macro, line of sight. A transcription of a published fit, as Hata's; it uses c = 3e8 m/s by definition."""
    def near(d2):
        d3 = math.hypot(d2, h_base_m - h_mobile_m)
        return (20 * math.log10(40 * math.pi * d3 * freq_hz / 1e9 / 3) + min(0.03 * building_m**1.72, 10) * math.log10(d3)
                - min(0.044 * building_m**1.72, 14.77) + 0.002 * math.log10(building_m) * d3)

    brk = 2 * math.pi * h_base_m * h_mobile_m * freq_hz / 3e8
    if dist_m <= brk:
        return near(dist_m)
    dh = h_base_m - h_mobile_m
    return near(brk) + 40 * math.log10(math.hypot(dist_m, dh) / math.hypot(brk, dh))


def knife_edge_db(nu: float) -> float:
    """Kirchhoff integral over the open half plane, relative to the whole plane: (1 + j)/2 times the integral from nu."""
    c, s = fresnel_cs(finite("nu", nu))
    return -20 * math.log10(abs((1 + 1j) / 2 * complex(0.5 - c, -(0.5 - s))))


def fresnel_radius_m(d1_m: float, d2_m: float, freq_hz: float, zone: int = 1) -> float:
    """Height at which the detour, without the parabolic approximation, equals zone / 2 wavelengths."""
    d1, d2, lam = positive("d1_m", d1_m), positive("d2_m", d2_m), wavelength_m(freq_hz)
    detour = lambda h: h * h / (math.hypot(d1, h) + d1) + h * h / (math.hypot(d2, h) + d2)
    return bisect(lambda h: detour(h) - zone * lam / 2, 0.0, 10 * math.sqrt(zone * lam * (d1 + d2)))


def film_loss_db(sheet_resistance_ohm: float) -> float:
    """Shunt resistance across a matched line: a voltage divider of Rs || Z0 against a source of impedance Z0."""
    rs = positive("sheet_resistance_ohm", sheet_resistance_ohm)
    load = rs * MU0_C0 / (rs + MU0_C0)
    return -20 * math.log10(2 * load / (load + MU0_C0))


def tunnel_smooth_db_per_m(freq_hz: float, width_m: float, height_m: float, *, eps_r: float, sigma_s_m: float = 0.0,
                           polarization: str = "h") -> float:
    """Loss of the fundamental mode between smooth walls from the reflection loss of its two plane waves.

    A mode of an a x b section travels at the grazing angle lambda / 2a towards one wall pair and lambda / 2b towards the
    other. Each metre brings lambda / 2a^2 (and lambda / 2b^2) reflections, and each reflection keeps |R|^2 of the power.
    """
    lam, total = wavelength_m(freq_hz), 0.0
    eps = ground_permittivity(freq_hz, eps_r, sigma_s_m)
    for size, wall in ((positive("width_m", width_m), "v" if polarization == "h" else "h"),
                       (positive("height_m", height_m), "h" if polarization == "h" else "v")):
        grazing = math.asin(lam / (2 * size))
        total += -DB * math.log(abs(reflection(grazing, eps, wall)) ** 2) * math.tan(grazing) / size
    return total


def slope_std_correlated(x_m: list[float], sigma_db: float, decorrelation_m: float) -> tuple[float, float]:
    """Standard deviation of a path-loss exponent from least squares: for correlated and for independent shadowing.

    The estimate is a weighted sum of the samples, so its variance is a quadratic form in the exponential covariance. For
    evenly spaced samples this form is a recursion.
    """
    u = [10 * math.log10(x) for x in x_m]
    mean = math.fsum(u) / len(u)
    power = math.fsum((v - mean) ** 2 for v in u)
    w = [(v - mean) / power for v in u]
    rho = math.exp(-(x_m[1] - x_m[0]) / decorrelation_m)
    carry, terms = 0.0, []
    for v in w:
        terms.append(v * v + 2 * v * carry)
        carry = rho * (carry + v)
    return sigma_db * math.sqrt(math.fsum(terms)), sigma_db / math.sqrt(power)


def shadowing_margin_db(probability: float, sigma_db: float) -> float:
    return bisect(lambda z: 1 - q_function(z) - probability, -9.0, 9.0) * sigma_db


def track_coverage(margin_db: float, sigma_db: float, exponent: float, near: float = 0.02) -> float:
    """Mean of the local probability along a line from ``near`` to 1, integrated over the logarithm of the distance."""
    local = lambda u: math.exp(u) * (1 - q_function((margin_db - 10 * exponent * u / math.log(10)) / sigma_db))
    return integrate(local, math.log(near), 0.0, 24) / (1 - near)


def disc_coverage(margin_db: float, sigma_db: float, exponent: float) -> float:
    local = lambda u: 2 * math.exp(2 * u) * (1 - q_function((margin_db - 10 * exponent * u / math.log(10)) / sigma_db))
    return integrate(local, -20.0, 0.0, 80)
