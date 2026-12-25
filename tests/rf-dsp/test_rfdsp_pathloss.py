"""Propagation models against references, limits and scaling laws."""

import numpy as np
import pytest

from rfdsplab import montecarlo as mc
from rfdsplab import pathloss as pl
from rfdsplab.units import C0


# --- free space -------------------------------------------------------------

def test_fspl_matches_p525_rounded_form():
    # 32.4 is the rounded value of 20 log10(4 pi 1e9 / c) = 32.448.
    assert pl.fspl_db(1000, 1e6) == pytest.approx(32.4478, abs=1e-3)
    d = np.array([0.1, 1, 20])
    assert np.allclose(pl.fspl_db(d * 1e3, 9e8), pl.fspl_p525_db(d, 900), atol=0.05)


def test_fspl_slope():
    assert pl.fspl_db(2000, 1e9) - pl.fspl_db(1000, 1e9) == pytest.approx(20 * np.log10(2))


def test_log_distance_reduces_to_free_space():
    ref = pl.fspl_db(10, 1e9)
    d = np.geomspace(10, 1e4, 9)
    assert np.allclose(pl.log_distance_db(d, 2.0, ref, 10), pl.fspl_db(d, 1e9))
    with pytest.raises(ValueError):
        pl.log_distance_db(5, 2.0, ref, 10)


# --- dimensional consistency: scale all lengths by s and frequency by 1/s ----

@pytest.mark.parametrize("s", [0.01, 3.0, 250.0])
def test_lossless_models_depend_only_on_lengths_in_wavelengths(s):
    f = 1e9
    assert pl.fspl_db(700 * s, f / s) == pytest.approx(pl.fspl_db(700, f))
    assert pl.two_ray_db(700 * s, f / s, 30 * s, 4 * s, sigma_s_m=0) == pytest.approx(
        pl.two_ray_db(700, f, 30, 4, sigma_s_m=0), abs=1e-6)
    assert pl.fresnel_radius_m(900 * s, 400 * s, f / s) == pytest.approx(s * pl.fresnel_radius_m(900, 400, f))
    assert pl.knife_edge_nu(5 * s, 900 * s, 400 * s, f / s) == pytest.approx(pl.knife_edge_nu(5, 900, 400, f))
    assert pl.two_ray_break_m(f / s, 30 * s, 4 * s) == pytest.approx(s * pl.two_ray_break_m(f, 30, 4))
    kw = dict(eps_r=5.0, sigma_s_m=0.0)
    a = pl.tunnel_attenuation_db_per_m(f / s, 9 * s, 6 * s, roughness_m=0.05 * s, tilt_rad=0.005, **kw)
    b = pl.tunnel_attenuation_db_per_m(f, 9, 6, roughness_m=0.05, tilt_rad=0.005, **kw)
    for part in ("basic", "roughness", "tilt", "total"):
        assert a[part] * s == pytest.approx(b[part], rel=1e-9)  # dB per metre times metres


# --- two-ray ------------------------------------------------------------------

def test_two_ray_limits():
    d = np.array([50.0, 500, 5000])
    direct = np.hypot(d, 26)
    assert np.allclose(pl.two_ray_db(d, 1e9, 30, 4, gamma=0), pl.fspl_db(direct, 1e9))
    far = 100 * pl.two_ray_break_m(1e9, 30, 4)
    assert pl.two_ray_db(far, 1e9, 30, 4, gamma=-1) == pytest.approx(pl.two_ray_asymptote_db(far, 30, 4), abs=0.01)
    for pol in ("h", "v"):  # any smooth ground reflects like -1 at grazing incidence
        assert pl.two_ray_db(far, 1e9, 30, 4, polarization=pol) == pytest.approx(
            pl.two_ray_asymptote_db(far, 30, 4), abs=0.3)


def test_two_ray_extrema():
    f = 1e9
    br = pl.two_ray_break_m(f, 30, 4)
    d = np.linspace(0.8 * br, 1.3 * br, 20001)
    # At the break the ray sum peaks: field is twice the direct ray.
    gain = pl.fspl_db(np.hypot(d, 26), f) - pl.two_ray_db(d, f, 30, 4, gamma=-1)
    assert gain.max() == pytest.approx(20 * np.log10(2), abs=0.01)
    assert d[gain.argmax()] == pytest.approx(br, rel=0.01)


def test_fresnel_reflection_physics():
    assert pl.fresnel_reflection(1e-6, 1e9, 15, 0.005, "h") == pytest.approx(-1, abs=1e-4)
    assert pl.fresnel_reflection(1e-6, 1e9, 15, 0.005, "v") == pytest.approx(-1, abs=1e-4)
    n = np.sqrt(9.0)  # normal incidence from air
    assert abs(pl.fresnel_reflection(np.pi / 2, 1e9, 9, 0, "h")) == pytest.approx((n - 1) / (n + 1))
    brewster = np.pi / 2 - np.arctan(n)
    assert abs(pl.fresnel_reflection(brewster, 1e9, 9, 0, "v")) < 1e-9
    psi = np.linspace(0, np.pi / 2, 50)
    assert np.all(np.abs(pl.fresnel_reflection(psi, 1e9, 15, 0.05, "v")) <= 1 + 1e-12)
    with pytest.raises(ValueError):
        pl.fresnel_reflection(0.1, 1e9, 15, 0, "x")


# --- empirical macro models -----------------------------------------------------

def test_hata_hand_calculation():
    # 69.55 + 26.16 log 900 - 13.82 log 30 - 0.0159 (a(hm) at 1.5 m), at 1 km
    assert pl.okumura_hata_db(1, 900, 30, 1.5) == pytest.approx(126.40, abs=0.02)
    slope = pl.okumura_hata_db(10, 900, 30, 1.5) - pl.okumura_hata_db(1, 900, 30, 1.5)
    assert slope == pytest.approx(44.9 - 6.55 * np.log10(30))
    u, s, o = (pl.okumura_hata_db(5, 900, 50, 3, e) for e in ("urban", "suburban", "open"))
    assert u > s > o


@pytest.mark.parametrize("h_base,environment,at_1km,per_decade", [(100, "open", 90.7, 31.8), (50, "urban", 123.3, 33.7)])
def test_hata_matches_results_printed_by_3gpp(h_base, environment, at_1km, per_decade):
    """TR 43.030, table for GSM 900 in clause 3.4.1; the second slope is printed truncated (33.77)."""
    one, ten = (pl.okumura_hata_db(d, 900, h_base, 1.5, environment) for d in (1, 10))
    assert one == pytest.approx(at_1km, abs=0.05)
    assert ten - one == pytest.approx(per_decade, abs=0.08)


def test_hata_matches_the_itu_field_strength_form():
    """P.1546-6, eq. (49), converted to loss with eq. (40); its constants are rounded to 0.1 dB."""
    d, f, hb, hm = np.meshgrid([1, 5, 20], [150, 900, 1500], [30, 200], [1, 10])
    lf = np.log10(f)
    e = (69.82 - 6.16 * lf + 13.82 * np.log10(hb) + (1.1 * lf - 0.7) * hm - (1.56 * lf - 0.8)
         - (44.9 - 6.55 * np.log10(hb)) * np.log10(d))
    assert pl.okumura_hata_db(d, f, hb, hm) == pytest.approx(139.3 - e + 20 * lf, abs=0.1)


@pytest.mark.parametrize("args", [(0.5, 900, 30, 1.5), (25, 900, 30, 1.5), (5, 1800, 30, 1.5),
                                  (5, 900, 20, 1.5), (5, 900, 30, 0.5)])
def test_hata_refuses_extrapolation(args):
    with pytest.raises(ValueError):
        pl.okumura_hata_db(*args)
    assert np.isfinite(pl.okumura_hata_db(*args, enforce_range=False))


def test_rma_break_is_continuous_and_changes_slope():
    f, hb, hu = 1e9, 35.0, 1.5
    bp = 2 * np.pi * hb * hu * f / 3e8
    assert pl.rma_los_db(bp * 0.999999, f) == pytest.approx(float(pl.rma_los_db(bp * 1.000001, f)), abs=1e-4)
    assert pl.rma_los_db(10_000, f) - pl.rma_los_db(5_000, f) == pytest.approx(40 * np.log10(2), abs=0.01)
    # Before the break the model stays within a few decibels of free space.
    d = np.geomspace(100, bp, 30)
    assert np.all(np.abs(pl.rma_los_db(d, f) - pl.fspl_db(np.hypot(d, hb - hu), f)) < 3)


@pytest.mark.parametrize("kw", [dict(dist_2d_m=5, freq_hz=1e9), dict(dist_2d_m=100, freq_hz=4e8),
                                dict(dist_2d_m=11_000, freq_hz=1e9), dict(dist_2d_m=100, freq_hz=1e9, h_bs_m=5)])
def test_rma_refuses_extrapolation(kw):
    with pytest.raises(ValueError):
        pl.rma_los_db(**kw)


# --- diffraction ------------------------------------------------------------------

def test_knife_edge_reference_points():
    assert pl.knife_edge_loss_db(0.0) == pytest.approx(20 * np.log10(2), abs=1e-9)  # half the field
    assert pl.knife_edge_loss_db(-50.0) == pytest.approx(0.0, abs=0.1)
    # Deep shadow asymptote: field 1/(pi nu sqrt 2).
    assert pl.knife_edge_loss_db(20.0) == pytest.approx(20 * np.log10(np.pi * 20 * np.sqrt(2)), abs=0.01)
    nu = np.linspace(-0.7, 10, 400)
    assert np.max(np.abs(pl.knife_edge_loss_db(nu) - pl.knife_edge_loss_approx_db(nu))) < 0.15


def test_nu_and_fresnel_zone_agree():
    """An edge touching the n-th zone boundary has nu = sqrt(2 n)."""
    for n in (1, 2, 5):
        h = pl.fresnel_radius_m(1500, 700, 9e8, zone=n)
        assert pl.knife_edge_nu(h, 1500, 700, 9e8) == pytest.approx(np.sqrt(2 * n))


def test_fresnel_radius_matches_p530_engineering_form():
    d1, d2, f = 3.0, 7.0, 2.0  # km, km, GHz; P.530 eq.: 17.3 sqrt(d1 d2/(f d))
    assert pl.fresnel_radius_m(3000, 7000, 2e9) == pytest.approx(17.3 * np.sqrt(d1 * d2 / (f * 10)), rel=2e-3)


# --- tunnel ------------------------------------------------------------------------

@pytest.mark.parametrize("pol", ["h", "v"])
def test_tunnel_closed_form_converges_to_characteristic_equation(pol):
    # P.2040-4 rounds K to 4.34; the exact constant is 10/ln(10) = 4.3429.
    k = 10 / np.log(10) / 4.34
    err = []
    for v in (2.5e8, 5e8, 1e9, 2e9):
        a = k * pl.tunnel_attenuation_db_per_m(v, 9, 6, eps_r=5.24, sigma_s_m=0.0, polarization=pol)["basic"]
        err.append(abs(a / pl.tunnel_mode_exact_db_per_m(v, 9, 6, eps_r=5.24, polarization=pol) - 1))
    assert np.all(np.diff(err) < 0) and err[0] < 0.2 and err[-1] < 5e-4


def test_tunnel_frequency_and_polarization_trends():
    a = lambda f, **k: pl.tunnel_attenuation_db_per_m(f, 9, 6, eps_r=5.0, sigma_s_m=0.0, **k)["total"]
    assert a(1e9) / a(2e9) == pytest.approx(4, rel=0.01)  # 1/f^2 for smooth walls
    assert a(1e9, polarization="h") < a(1e9, polarization="v")  # E along the wider side
    big = pl.tunnel_attenuation_db_per_m(1e9, 18, 12, eps_r=5.0, sigma_s_m=0.0)["total"]
    assert a(1e9) / big == pytest.approx(8, rel=0.01)  # 1/size^3


def test_tunnel_input_checks_and_validity_flag():
    with pytest.raises(ValueError):
        pl.tunnel_attenuation_db_per_m(1e9, 9, 6, shape="square")
    with pytest.raises(ValueError):
        pl.tunnel_attenuation_db_per_m(1e9, 9, 6, shape="circular", roughness_m=0.1)
    with pytest.raises(ValueError):
        pl.tunnel_mode_exact_db_per_m(1e9, 9, 6, modes=(2, 1))
    assert pl.tunnel_attenuation_db_per_m(2e9, 9, 6)["valid"]
    assert not pl.tunnel_attenuation_db_per_m(5e7, 9, 6)["valid"]


def test_waveguide_cutoff():
    assert pl.rectangular_cutoff_hz(9, 6) == pytest.approx(C0 / 18)
    assert pl.rectangular_cutoff_hz(9, 6, 1, 1) == pytest.approx(C0 / 2 * np.hypot(1 / 9, 1 / 6))


# --- penetration, polarization, shadowing -------------------------------------------

def test_thin_film_against_transfer_matrix():
    """Independent check: solve boundary conditions for a thin conducting slab."""
    f, t, rs = 1e9, 20e-9, 5.0
    k0, sigma = 2 * np.pi * f / C0, 1 / (rs * t)
    n = np.sqrt(1 - 1j * sigma / (2 * np.pi * f * 8.8541878188e-12))
    m = np.array([[np.cos(n * k0 * t), 1j * np.sin(n * k0 * t) / n], [1j * n * np.sin(n * k0 * t), np.cos(n * k0 * t)]])
    trans = 2 / (m[0, 0] + m[0, 1] + m[1, 0] + m[1, 1])
    assert pl.thin_film_loss_db(rs) == pytest.approx(-20 * np.log10(abs(trans)), abs=0.01)


def test_parallel_paths_are_ruled_by_the_leak():
    assert pl.parallel_paths_loss_db([7.0, 7.0], [0.4, 0.6]) == pytest.approx(7.0)
    assert pl.parallel_paths_loss_db([0.0, 200.0], [0.01, 0.99]) == pytest.approx(20.0, abs=1e-6)
    with pytest.raises(ValueError):
        pl.parallel_paths_loss_db([1, 2], [0.5, 0.6])


def test_polarization_mismatch():
    assert pl.polarization_mismatch_db(np.pi / 4) == pytest.approx(3.0103, abs=1e-4)
    assert pl.polarization_mismatch_db(np.pi / 2, xpd_db=10) == pytest.approx(10 * np.log10(11), abs=1e-9)


def test_shadowing_statistics():
    x = pl.correlated_shadowing_db(200_000, 5, 6.0, 50.0, mc.rng_for(3, "shadow"))
    # Effective sample size is about n (1-rho)/(1+rho) = 10^4.
    assert x.std() == pytest.approx(6.0, rel=0.04)
    assert abs(x.mean()) < 4 * 6 / np.sqrt(1e4)
    for lag in (2, 10, 20):
        assert np.corrcoef(x[:-lag], x[lag:])[0, 1] == pytest.approx(np.exp(-lag * 5 / 50), abs=0.04)


@pytest.mark.parametrize("call", [
    lambda: pl.fspl_db(0, 1e9), lambda: pl.fspl_db(10, -1), lambda: pl.fspl_db(np.nan, 1e9),
    lambda: pl.thin_film_loss_db(0), lambda: pl.fresnel_radius_m(0, 10, 1e9),
    lambda: pl.two_ray_db(100, 1e9, 0, 4), lambda: pl.okumura_hata_db(5, 900, 30, 1.5, "desert")])
def test_invalid_inputs(call):
    with pytest.raises(ValueError):
        call()
