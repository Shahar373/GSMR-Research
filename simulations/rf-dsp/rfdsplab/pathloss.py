"""Large-scale propagation: path loss, diffraction, tunnels, penetration.

Models with a published validity range refuse inputs outside it unless the
caller passes ``enforce_range=False``. Extrapolation should be a decision, not
an accident.
"""

from __future__ import annotations

import numpy as np
from scipy.special import fresnel

from .units import C0, EPS0, Z0, finite, in_range, non_negative, positive, wavelength


# --- free space and distance power laws -----------------------------------

def fspl_db(dist_m, freq_hz):
    """Free-space basic transmission loss, 20 log10(4 pi d / lambda)."""
    d = positive("dist_m", dist_m)
    return 20.0 * np.log10(4.0 * np.pi * d / wavelength(freq_hz))


def fspl_p525_db(dist_km, freq_mhz):
    """The rounded engineering form in ITU-R P.525-5 eq. (6)."""
    return (32.4 + 20.0 * np.log10(positive("freq_mhz", freq_mhz))
            + 20.0 * np.log10(positive("dist_km", dist_km)))


def log_distance_db(dist_m, exponent, ref_loss_db, ref_dist_m=1.0):
    """PL(d) = PL(d0) + 10 n log10(d/d0). Defined only for d >= d0."""
    d = positive("dist_m", dist_m)
    d0 = float(positive("ref_dist_m", ref_dist_m))
    if np.any(d < d0):
        raise ValueError("dist_m must be >= ref_dist_m")
    return finite("ref_loss_db", ref_loss_db) + 10.0 * positive("exponent", exponent) * np.log10(d / d0)


def correlated_shadowing_db(n, spacing_m, sigma_db, decorr_m, rng):
    """Log-normal shadowing with exponential spatial correlation.

    First-order autoregression whose autocorrelation is exp(-|dx|/decorr_m)
    (Gudmundson form), evaluated on a uniform track.
    """
    sigma = float(non_negative("sigma_db", sigma_db))
    rho = float(np.exp(-positive("spacing_m", spacing_m) / positive("decorr_m", decorr_m)))
    w = rng.standard_normal(int(n))
    out = np.empty(int(n))
    out[0] = w[0]
    g = np.sqrt(1.0 - rho**2)
    for i in range(1, int(n)):
        out[i] = rho * out[i - 1] + g * w[i]
    return sigma * out


# --- two-ray ground reflection ---------------------------------------------

def fresnel_reflection(grazing_rad, freq_hz, eps_r, sigma_s_m, polarization):
    """Plane-wave reflection coefficient of a smooth half-space.

    ``polarization`` is ``"h"`` or ``"v"``. The angle is measured from the
    surface, and the time convention is exp(+j w t).
    """
    psi = finite("grazing_rad", grazing_rad)
    eps = positive("eps_r", eps_r) - 1j * non_negative("sigma_s_m", sigma_s_m) / (
        2 * np.pi * positive("freq_hz", freq_hz) * EPS0)
    s = np.sin(psi)
    root = np.sqrt(eps - np.cos(psi) ** 2)
    if polarization == "h":
        return (s - root) / (s + root)
    if polarization == "v":
        return (eps * s - root) / (eps * s + root)
    raise ValueError("polarization must be 'h' or 'v'")


def two_ray_db(dist_m, freq_hz, h_tx_m, h_rx_m, *, eps_r=15.0, sigma_s_m=0.005,
               polarization="v", gamma=None):
    """Exact two-ray loss between isotropic antennas over flat smooth ground.

    ``gamma`` overrides the computed reflection coefficient; ``gamma=-1`` gives
    the textbook perfectly reflecting case, ``gamma=0`` free space.
    """
    d = positive("dist_m", dist_m)
    ht, hr = positive("h_tx_m", h_tx_m), positive("h_rx_m", h_rx_m)
    lam = wavelength(freq_hz)
    direct = np.hypot(d, ht - hr)
    bounce = np.hypot(d, ht + hr)
    if gamma is None:
        gamma = fresnel_reflection(np.arctan2(ht + hr, d), freq_hz, eps_r, sigma_s_m, polarization)
    k = 2 * np.pi / lam
    field = 1.0 / direct + gamma * np.exp(-1j * k * (bounce - direct)) / bounce
    return -20.0 * np.log10(lam / (4 * np.pi) * np.abs(field))


def two_ray_asymptote_db(dist_m, h_tx_m, h_rx_m):
    """Plane-earth limit 40 log10 d - 20 log10(ht hr), valid far past break."""
    return (40.0 * np.log10(positive("dist_m", dist_m))
            - 20.0 * np.log10(positive("h_tx_m", h_tx_m) * positive("h_rx_m", h_rx_m)))


def two_ray_break_m(freq_hz, h_tx_m, h_rx_m):
    """Last maximum of the two-ray pattern, d = 4 ht hr / lambda."""
    return 4.0 * positive("h_tx_m", h_tx_m) * positive("h_rx_m", h_rx_m) / wavelength(freq_hz)


# --- empirical macro-cell models -------------------------------------------

def okumura_hata_db(dist_km, freq_mhz, h_base_m, h_mobile_m, environment="urban",
                    *, large_city=False, enforce_range=True):
    """Hata's 1980 fit to Okumura's curves.

    Stated range: 150-1500 MHz, 1-20 km, base 30-200 m, mobile 1-10 m.
    """
    d, f = positive("dist_km", dist_km), positive("freq_mhz", freq_mhz)
    hb, hm = positive("h_base_m", h_base_m), positive("h_mobile_m", h_mobile_m)
    if enforce_range:
        in_range("dist_km", d, 1, 20)
        in_range("freq_mhz", f, 150, 1500)
        in_range("h_base_m", hb, 30, 200)
        in_range("h_mobile_m", hm, 1, 10)
    lf = np.log10(f)
    if large_city:
        a = np.where(f >= 300, 3.2 * np.log10(11.75 * hm) ** 2 - 4.97,
                     8.29 * np.log10(1.54 * hm) ** 2 - 1.1)
    else:
        a = (1.1 * lf - 0.7) * hm - (1.56 * lf - 0.8)
    urban = (69.55 + 26.16 * lf - 13.82 * np.log10(hb) - a
             + (44.9 - 6.55 * np.log10(hb)) * np.log10(d))
    if environment == "urban":
        return urban
    if environment == "suburban":
        return urban - 2.0 * np.log10(f / 28.0) ** 2 - 5.4
    if environment == "open":
        return urban - 4.78 * lf**2 + 18.33 * lf - 40.94
    raise ValueError("environment must be 'urban', 'suburban' or 'open'")


def rma_los_db(dist_2d_m, freq_hz, h_bs_m=35.0, h_ut_m=1.5, h_bldg_m=5.0, *,
               enforce_range=True):
    """3GPP TR 38.901 rural-macro line-of-sight loss (Table 7.4.1-1).

    Stated range: 0.5-30 GHz, 10 m-10 km, BS 10-150 m, UT 1-10 m, building
    height 5-50 m. The break distance uses c = 3.0e8 m/s as the report does.
    """
    d2 = positive("dist_2d_m", dist_2d_m)
    f = float(positive("freq_hz", freq_hz))
    hb, hu, h = (float(positive(n, v)) for n, v in
                 (("h_bs_m", h_bs_m), ("h_ut_m", h_ut_m), ("h_bldg_m", h_bldg_m)))
    if enforce_range:
        in_range("dist_2d_m", d2, 10, 10_000)
        in_range("freq_hz", f, 0.5e9, 30e9)
        in_range("h_bs_m", hb, 10, 150)
        in_range("h_ut_m", hu, 1, 10)
        in_range("h_bldg_m", h, 5, 50)
    d_bp = 2 * np.pi * hb * hu * f / 3.0e8
    dh = hb - hu

    def pl1(d2d):
        d3 = np.hypot(d2d, dh)
        return (20 * np.log10(40 * np.pi * d3 * f / 1e9 / 3)
                + min(0.03 * h**1.72, 10) * np.log10(d3)
                - min(0.044 * h**1.72, 14.77) + 0.002 * np.log10(h) * d3)

    d3, bp3 = np.hypot(d2, dh), np.hypot(d_bp, dh)
    return np.where(d2 <= d_bp, pl1(d2), pl1(d_bp) + 40 * np.log10(d3 / bp3))


# --- diffraction and clearance ---------------------------------------------

def fresnel_radius_m(d1_m, d2_m, freq_hz, zone=1):
    """Radius of the n-th Fresnel ellipsoid, sqrt(n lambda d1 d2 / (d1+d2))."""
    d1, d2 = positive("d1_m", d1_m), positive("d2_m", d2_m)
    return np.sqrt(positive("zone", zone) * wavelength(freq_hz) * d1 * d2 / (d1 + d2))


def knife_edge_nu(h_m, d1_m, d2_m, freq_hz):
    """Fresnel-Kirchhoff parameter, ITU-R P.526-16 eq. (26). h<0 is clearance."""
    d1, d2 = positive("d1_m", d1_m), positive("d2_m", d2_m)
    return finite("h_m", h_m) * np.sqrt(2.0 / wavelength(freq_hz) * (1.0 / d1 + 1.0 / d2))


def knife_edge_loss_db(nu):
    """Exact single knife-edge loss, ITU-R P.526-16 eq. (30)."""
    s, c = fresnel(finite("nu", nu))
    return -20.0 * np.log10(0.5 * np.sqrt((1 - c - s) ** 2 + (c - s) ** 2))


def knife_edge_loss_approx_db(nu):
    """Approximation in ITU-R P.526-16 eq. (31); zero for nu <= -0.78."""
    v = finite("nu", nu)
    loss = 6.9 + 20.0 * np.log10(np.sqrt((v - 0.1) ** 2 + 1) + v - 0.1)
    return np.where(v > -0.78, loss, 0.0)


# --- tunnels as oversized lossy dielectric waveguides -----------------------

_SHAPE_K = {"rectangular": (4.34, 4.34), "circular": (5.09, 5.09),
            "elliptical": (4.45, 4.40), "arched": (5.13, 5.09)}


def _wall_eps(freq_hz, eps_r, sigma_s_m):
    return positive("eps_r", eps_r) - 1j * non_negative("sigma_s_m", sigma_s_m) / (
        2 * np.pi * positive("freq_hz", freq_hz) * EPS0)


def tunnel_attenuation_db_per_m(freq_hz, width_m, height_m, *, eps_r=5.0, sigma_s_m=0.01,
                                polarization="h", roughness_m=0.0, tilt_rad=0.0,
                                shape="rectangular"):
    """Fundamental-mode attenuation, ITU-R P.2040-4 eqs. (45)-(50).

    Returns a dict with ``basic``, ``roughness``, ``tilt`` and ``total`` in
    dB/m. Roughness and tilt terms are given by the Recommendation for the
    rectangular section only. ``valid`` flags lambda below a tenth of the
    limits in eq. (47), this package's reading of "much less than".
    """
    a, b = float(positive("width_m", width_m)), float(positive("height_m", height_m))
    if shape not in _SHAPE_K:
        raise ValueError(f"shape must be one of {sorted(_SHAPE_K)}")
    if polarization not in ("h", "v"):
        raise ValueError("polarization must be 'h' or 'v'")
    rough = non_negative("roughness_m", roughness_m)
    tilt = non_negative("tilt_rad", tilt_rad)
    if shape != "rectangular" and (np.any(rough > 0) or np.any(tilt > 0)):
        raise ValueError("roughness and tilt are defined for the rectangular section only")
    k = _SHAPE_K[shape][0 if polarization == "h" else 1]
    lam = wavelength(freq_hz)
    eps = _wall_eps(freq_hz, eps_r, sigma_s_m)
    root = np.sqrt(eps - 1)
    if polarization == "h":
        cubic = np.real(eps / (a**3 * root) + 1 / (b**3 * root))
        quartic = np.imag(np.abs(eps) ** 2 / (a**4 * (eps - 1)) + 1 / (b**4 * (eps - 1)))
    else:
        cubic = np.real(1 / (a**3 * root) + eps / (b**3 * root))
        quartic = np.imag(1 / (a**4 * (eps - 1)) + np.abs(eps) ** 2 / (b**4 * (eps - 1)))
    basic = k * lam**2 * (cubic - lam / (2 * np.pi) * quartic)
    r = k * np.pi**2 * lam * ((rough / a**2) ** 2 + (rough / b**2) ** 2)
    t = k * np.pi**2 * tilt**2 / lam
    er = float(np.real(eps_r))
    limit = min(np.pi * a * np.sqrt(er - 1) / er, np.pi * b * np.sqrt(er - 1)) if er > 1 else 0.0
    return {"basic": basic, "roughness": r, "tilt": t, "total": basic + r + t,
            "valid": lam < 0.1 * limit}


def tunnel_mode_exact_db_per_m(freq_hz, width_m, height_m, *, eps_r=5.0, sigma_s_m=0.0,
                               polarization="h", modes=(1, 1)):
    """Smooth-wall EH(m,n) attenuation from the characteristic equations.

    Newton solution of the separable (Marcatili-type) boundary conditions given
    by Zhou et al., PIER 142 (2013) eqs. (46)-(48), without the grazing-angle
    expansion behind the closed form. Odd mode numbers only.
    """
    m, n = modes
    if m % 2 == 0 or n % 2 == 0 or m < 1 or n < 1:
        raise ValueError("modes must be odd positive integers")
    f = float(positive("freq_hz", freq_hz))
    half_a, half_b = float(width_m) / 2, float(height_m) / 2
    k = 2 * np.pi * f / C0
    # Zhou uses the exp(+j w t) convention with outward decay exp(-j kz z).
    eps = _wall_eps(f, eps_r, sigma_s_m)
    tm, te = 1j * k * np.sqrt(eps - 1) / eps, 1j * k * np.sqrt(eps - 1)

    def solve(half, order, rhs):
        x = order * np.pi / 2 * (1 - 1 / (rhs * half + 1e-30))  # large-|rhs| start
        for _ in range(100):
            g = x * np.sin(x) - rhs * half * np.cos(x)
            dg = np.sin(x) + x * np.cos(x) + rhs * half * np.sin(x)
            step = g / dg
            x -= step
            if abs(step) < 1e-14:
                return x / half
        raise RuntimeError("tunnel mode solver did not converge")

    kx = solve(half_a, m, tm if polarization == "h" else te)
    ky = solve(half_b, n, te if polarization == "h" else tm)
    kz = np.sqrt(k**2 - kx**2 - ky**2 + 0j)
    return float(20 * np.log10(np.e) * abs(kz.imag))


def rectangular_cutoff_hz(width_m, height_m, m=1, n=0):
    """Cut-off of an ideal conducting rectangular guide, for orientation only."""
    a, b = positive("width_m", width_m), positive("height_m", height_m)
    return C0 / 2 * np.sqrt((m / a) ** 2 + (n / b) ** 2)


# --- penetration and polarization ------------------------------------------

def thin_film_loss_db(sheet_resistance_ohm):
    """Normal-incidence loss of an electrically thin resistive film in air.

    Derived from a shunt resistance across the free-space line:
    L = 20 log10(1 + Z0 / (2 Rs)). Independent of frequency while the film
    stays much thinner than its skin depth; ignores apertures and glass.
    """
    return 20.0 * np.log10(1.0 + Z0 / (2.0 * positive("sheet_resistance_ohm", sheet_resistance_ohm)))


def parallel_paths_loss_db(losses_db, area_fractions):
    """Power-average several parallel transmission paths (panel, window, gap)."""
    loss = finite("losses_db", losses_db)
    frac = non_negative("area_fractions", area_fractions)
    if loss.shape != frac.shape or not np.isclose(frac.sum(), 1.0):
        raise ValueError("area_fractions must match losses_db and sum to 1")
    return float(-10 * np.log10(np.sum(frac * 10 ** (-loss / 10))))


def polarization_mismatch_db(angle_rad, xpd_db=np.inf):
    """Mean loss between linear antennas rotated by ``angle_rad``.

    With finite cross-polar discrimination the depolarised power, 1/(1+X),
    is received through sin^2 and the co-polar part through cos^2.
    """
    x = np.inf if np.isinf(xpd_db) else 10 ** (xpd_db / 10)
    co = 1.0 if np.isinf(x) else x / (1 + x)
    a = finite("angle_rad", angle_rad)
    p = co * np.cos(a) ** 2 + (1 - co) * np.sin(a) ** 2
    with np.errstate(divide="ignore"):
        return -10 * np.log10(p)
