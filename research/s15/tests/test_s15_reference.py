"""The references themselves: units, angles, limits, and a second derivation wherever one exists."""

import itertools
import math
from fractions import Fraction

import pytest

from s15ref import checks, fading as fa, mobility as mo, modulation as md, multipath as mp, noise as no, propagation as pr
from s15ref import numerics as nu

approx = pytest.approx


def lin(db):
    return 10 ** (db / 10)


# --- numerics -------------------------------------------------------------------

def test_special_functions_against_published_values_and_identities():
    assert nu.bessel_j0(2.404825557695773) == approx(0, abs=1e-14)  # first zero
    assert nu.bessel_j0(1) == approx(0.7651976865579666, rel=1e-14)
    assert nu.bessel_i0e(1) * math.e == approx(1.2660658777520084, rel=1e-13)
    assert nu.q_function(0) == 0.5
    c, s = nu.fresnel_cs(1.0)
    assert (c, s) == (approx(0.7798934003768228, rel=1e-12), approx(0.4382591473903548, rel=1e-12))
    assert nu.integrate(math.exp, 0, 1, 2, 10) == approx(math.e - 1, rel=1e-14)


@pytest.mark.parametrize("k, n, p", [(0, 10, 0.1), (3, 10, 0.3), (9, 10, 0.3), (10, 10, 0.3), (2, 40, 0.9), (39, 40, 0.9)])
def test_binomial_distribution_against_exact_fractions(k, n, p):
    q = Fraction(p)
    exact = sum(math.comb(n, j) * q**j * (1 - q) ** (n - j) for j in range(k + 1))
    assert nu.binomial_cdf(k, n, p) == approx(float(exact), rel=1e-11)


def test_binomial_distribution_far_in_the_tails():
    assert nu.binomial_cdf(8544, 10_000, 1e-60) == 1
    assert nu.binomial_cdf(10, 10_000, 0.999) == 0
    assert nu.binomial_cdf(5, 10, 0) == 1 and nu.binomial_cdf(5, 10, 1) == 0


# --- mobility ---------------------------------------------------------------------

@pytest.mark.parametrize("speed_kmh, freq_hz, metres, hertz", [  # f v / c worked out with whole numbers
    (0, 925e6, Fraction(299_792_458, 925_000_000), 0),
    (1, 925e6, Fraction(299_792_458, 925_000_000), Fraction(925_000_000 * 5, 18 * 299_792_458)),
    (36, 876e6, Fraction(299_792_458, 876_000_000), Fraction(876_000_000 * 10, 299_792_458)),
    (500, 925e6, Fraction(299_792_458, 925_000_000), Fraction(925_000_000 * 1250, 9 * 299_792_458)),
])
def test_wavelength_and_maximum_shift_in_si_units(speed_kmh, freq_hz, metres, hertz):
    assert mo.wavelength_m(freq_hz) == approx(float(metres), rel=1e-15)
    assert mo.doppler_hz(mo.kmh_to_ms(speed_kmh), freq_hz) == approx(float(hertz), rel=1e-14)


def test_angle_convention():
    v, f = mo.kmh_to_ms(250), 925e6
    top = mo.doppler_hz(v, f)
    assert mo.doppler_hz(v, f, math.pi) == approx(-top)  # receding
    assert mo.doppler_hz(v, f, math.pi / 2) == approx(0, abs=1e-12)
    assert mo.doppler_hz(v, f, math.radians(60)) == approx(top / 2)
    assert mo.doppler_hz(v, f, -0.7) == mo.doppler_hz(v, f, 0.7)
    assert max(abs(mo.doppler_hz(v, f, math.radians(a))) for a in range(-360, 361)) == top


def test_passage_agrees_with_the_derivative_of_the_distance():
    v, f, d = 100.0, 925e6, 12.0
    cycles = lambda t, s0: -math.hypot(s0 - v * t, d) / mo.wavelength_m(f)
    for s0 in (-300.0, -5.0, 0.0, 20.0, 1000.0):
        h = 1e-4
        shift, rate = mo.passage(v, f, d, s0)
        assert shift == approx((cycles(h, s0) - cycles(-h, s0)) / (2 * h), abs=1e-3)
        assert rate == approx((cycles(h, s0) - 2 * cycles(0, s0) + cycles(-h, s0)) / h**2, rel=1e-2, abs=0.5)


def test_first_order_doppler_is_enough_on_a_railway():
    v, f = mo.kmh_to_ms(500), 925e6
    for angle in (0, 1, math.pi / 2, math.pi):
        extra = mo.doppler_exact_hz(v, f, angle) - mo.doppler_hz(v, f, angle)
        assert extra == approx(f * (v / checks.C0) ** 2 / 2, rel=1e-5)
        assert extra < 1.1e-4
    with pytest.raises(ValueError):
        mo.doppler_exact_hz(checks.C0, f)


def test_coherence_time_meets_its_definition():
    fd = mo.doppler_hz(mo.kmh_to_ms(350), 925e6)
    for level in (0.9, 0.5, 0.1):
        assert fa.correlation(fd, mo.coherence_time_s(fd, level)) == approx(level, abs=1e-12)
    assert mo.coherence_time_s(0) == math.inf


# --- propagation --------------------------------------------------------------------

def test_free_space_loss_from_the_field_of_one_watt():
    d, f = 3000.0, 925e6
    field_squared = 30 * 1.0 / d**2 * (checks.MU0_C0 / (120 * math.pi))  # V^2/m^2, from S = P / 4 pi d^2 = E^2 / Z0
    received = field_squared / checks.MU0_C0 * mo.wavelength_m(f) ** 2 / (4 * math.pi)
    assert pr.fspl_db(d, f) == approx(-10 * math.log10(received), rel=1e-12)
    assert pr.fspl_db(2 * d, f) - pr.fspl_db(d, f) == approx(20 * math.log10(2))


def test_two_ray_limits():
    assert pr.two_ray_db(1000, 925e6, 30, 4, gamma=0) == approx(pr.fspl_db(math.hypot(1000, 26), 925e6), rel=1e-12)
    assert pr.two_ray_db(1e6, 925e6, 30, 4, gamma=-1) == approx(20 * math.log10(1e12 / 120), abs=1e-3)  # d^4 law
    eps = pr.ground_permittivity(925e6, 15, 0)
    brewster = math.atan(1 / math.sqrt(eps.real))
    assert abs(pr.reflection(brewster, eps, "v")) < 1e-14
    assert pr.reflection(1e-9, eps, "h") == approx(-1, abs=1e-6) and pr.reflection(1e-9, eps, "v") == approx(-1, abs=1e-6)
    assert pr.reflection(math.pi / 2, eps, "h") == approx(-pr.reflection(math.pi / 2, eps, "v"))  # one case, two sign conventions


def test_fresnel_radius_is_an_exact_ellipse():
    for zone in (1, 2, 5):
        h = pr.fresnel_radius_m(800, 3000, 925e6, zone)
        assert math.hypot(800, h) + math.hypot(3000, h) - 3800 == approx(zone * mo.wavelength_m(925e6) / 2, rel=1e-6)


def test_knife_edge_limits():
    assert pr.knife_edge_db(0) == approx(20 * math.log10(2), rel=1e-12)
    assert pr.knife_edge_db(-60) == approx(0, abs=0.06)
    assert pr.knife_edge_db(20) == approx(20 * math.log10(math.sqrt(2) * math.pi * 20), abs=1e-2)  # asymptote


def test_slope_error_against_brute_force_covariance():
    x = [100.0 + 40 * k for k in range(12)]
    u = [10 * math.log10(v) for v in x]
    mean = math.fsum(u) / len(u)
    w = [(a - mean) / math.fsum((b - mean) ** 2 for b in u) for a in u]
    var = sum(w[i] * w[j] * 64 * math.exp(-abs(x[i] - x[j]) / 90) for i, j in itertools.product(range(12), repeat=2))
    true, naive = pr.slope_std_correlated(x, 8.0, 90.0)
    assert true == approx(math.sqrt(var), rel=1e-10)
    assert naive == approx(8 * math.sqrt(math.fsum(v * v for v in w)), rel=1e-10)


def test_coverage_limits():
    assert pr.shadowing_margin_db(0.5, 8) == approx(0, abs=1e-10)
    assert pr.track_coverage(80, 8, 3.5) == approx(1) and pr.disc_coverage(80, 8, 3.5) == approx(1)
    assert pr.track_coverage(5, 8, 3.5) > 1 - nu.q_function(5 / 8)  # the edge is the worst place


# --- fading ---------------------------------------------------------------------------

@pytest.mark.parametrize("g", [0.0, 1.0, 10.0, 1000.0])
def test_rayleigh_error_rates_have_the_known_closed_forms(g):
    mu = math.sqrt(g / (1 + g))
    assert fa.bpsk_rice(g) == approx((1 - mu) / 2, rel=1e-9)
    p = (1 - mu) / 2
    assert fa.bpsk_mrc(g, 2) == approx(p**2 * (1 + 2 * (1 - p)), rel=1e-7)


def test_rice_fading_tends_to_a_steady_channel():
    assert fa.bpsk_rice(4.0, 3000.0) == approx(md.bpsk(4.0), rel=1e-2)


def test_differential_floor_is_half_the_loss_of_correlation():
    for fd, rate in ((100, 2400), (427, 2400), (5, 1e5)):
        assert fa.dbpsk_floor(fd, rate) == approx((1 - fa.correlation(fd, 1 / rate)) / 2, rel=1e-9)


def test_crossings_balance_probability():
    for rho in (0.05, 0.3, 1.0):
        assert fa.crossing_rate_hz(rho, 80) * fa.fade_duration_s(rho, 80) == approx(-math.expm1(-rho * rho), rel=1e-12)


def test_joint_envelope_probability_limits():
    p = -math.expm1(-0.09)
    assert fa.both_below(0.3, 0) == approx(p * p, rel=1e-9)
    assert fa.both_below(0.3, 0.999999) == approx(p, rel=1e-2)


def test_sampled_crossing_rate_tends_to_the_continuous_one_from_below():
    exact = fa.crossing_rate_hz(0.1, 100)
    rates = [fa.crossing_rate_sampled_hz(0.1, 100, fs) for fs in (2e3, 1e4, 1e5)]
    assert rates == sorted(rates) and rates[-1] < exact and rates[-1] == approx(exact, rel=1e-2)


def test_rician_k_from_moments():
    for k in (0.0, 1.0, 10.0):
        assert fa.rician_k_from_moments(1.0, (2 + 4 * k + k * k) / (1 + k) ** 2) == approx(k, abs=1e-6)


# --- multipath and equaliser ---------------------------------------------------------

def test_delay_moments_of_two_equal_paths():
    assert mp.delay_moments_s([5e-6, 7e-6], [1, 1]) == (approx(6e-6), approx(1e-6))
    assert mp.delay_moments_s([1.0, 1.0 + 1e-7], [1, 1])[1] == approx(5e-8, rel=1e-6)  # no cancellation


def test_coherence_bandwidth_of_two_equal_paths():
    tau = 2e-6  # |C| = |cos(pi f tau)|
    for level in (0.9, 0.5):
        assert mp.coherence_bandwidth_hz([0, tau], [1, 1], level) == approx(math.acos(level) / (math.pi * tau), rel=1e-9)
    assert mp.coherence_bandwidth_hz([0, tau], [1, 0.1], 0.5) == math.inf  # never falls that far
    assert mp.coherence_bandwidth_hz([3e-6], [1], 0.5) == math.inf


def test_error_rate_through_interference_against_enumeration():
    c, sigma = [0.2, -0.5, 1.0, 0.3, 0.1], 0.4
    others = c[:2] + c[3:]
    exact = math.fsum(nu.q_function((c[2] + math.fsum(s * v for s, v in zip(signs, others))) / sigma)
                      for signs in itertools.product((-1, 1), repeat=4)) / 16
    assert mp.bpsk_error_rate(c, 2, sigma) == approx(exact, rel=1e-9)
    assert mp.bpsk_error_rate([1.0], 0, math.sqrt(0.5 / 4)) == approx(md.bpsk(4), rel=1e-9)


def test_equaliser_without_interference_is_the_matched_receiver():
    assert mp.equalised_error_rate([1.0], 5, lin(6)) == approx(md.bpsk(lin(6)), rel=1e-9)


def test_sequence_bounds_enclose_a_clean_channel():
    low, high = mp.sequence_error_bounds([1.0], lin(6), 6)
    assert low == approx(md.bpsk(lin(6)), rel=1e-9) and high >= low


def test_pilot_error_of_orthogonal_pilots():
    assert mp.pilot_error(1, 1, 0.1) == (approx(0.1), approx(0, abs=1e-12))


# --- modulation and receiver -----------------------------------------------------------

def test_noise_free_and_noise_only_limits():
    for f in (md.bpsk, md.dqpsk, md.qam16, lambda g: md.fsk_noncoherent(g, 2), lambda g: md.fsk_noncoherent(g, 8)):
        assert f(0.0) == approx(0.5, rel=1e-6)
        assert f(1e3) < 1e-20
    for g in (1.0, 5.0):
        assert md.fsk_noncoherent(g, 2) == approx(math.exp(-g / 2) / 2, rel=1e-9)


def test_msk_against_its_closed_form_spectrum():
    psd = lambda x: 16 / math.pi**2 * (math.cos(2 * math.pi * x) / (1 - 16 * x * x)) ** 2 if abs(abs(x) - 0.25) > 1e-7 else 1.0
    for share, width in zip((0.9, 0.99), md.occupied_bandwidth(None, [0.9, 0.99])):
        assert 2 * nu.integrate(psd, 0, width / 2, 40, 12) == approx(share, abs=1e-6)
    assert md.min_distance(None) == approx(2, rel=1e-10)  # as good as antipodal signals


def test_gaussian_filter_narrows_the_band_and_shortens_the_distance():
    widths = [md.occupied_bandwidth(bt, [0.99])[0] for bt in (0.2, 0.3, 0.5)] + [md.occupied_bandwidth(None, [0.99])[0]]
    assert widths == sorted(widths)
    distances = [md.min_distance(bt) for bt in (0.2, 0.3, 0.5, None)]
    assert distances == sorted(distances)


def test_quantiser_against_a_direct_sum():
    n, step = 200_001, 2.0 ** (1 - 4)
    x = [math.sin(2 * math.pi * (k + 0.5) / n) for k in range(n)]
    error = math.fsum(((min(7, max(-8, math.floor(v / step))) + 0.5) * step - v) ** 2 for v in x) / n
    assert no.sine_quantiser_db(4) == approx(10 * math.log10(0.5 / error), abs=1e-4)


def test_noise_floor():
    assert no.noise_dbm(1.0) == approx(-173.975, abs=1e-3)
    assert no.noise_dbm(200e3, 5) == approx(no.noise_dbm(1) + 10 * math.log10(200e3) + 5)


def test_phase_noise_definitions_part_at_second_order():
    s = 0.3
    fixed, scaled = no.evm_phase_noise(s, scaled=False), no.evm_phase_noise(s, scaled=True)
    assert fixed == approx(math.sqrt(2 - 2 * math.exp(-s * s / 2))) and scaled == approx(math.sqrt(math.exp(s * s) - 1))
    assert scaled / fixed - 1 == approx(3 / 8 * s * s, rel=0.1)


def test_interval_of_counted_errors():
    assert no.clopper_pearson(0, 100)[1] == approx(1 - 0.025 ** (1 / 100), rel=1e-9)
    lo, hi = no.clopper_pearson(5, 50)
    assert 1 - nu.binomial_cdf(4, 50, lo) == approx(0.025, rel=1e-8) and nu.binomial_cdf(5, 50, hi) == approx(0.025, rel=1e-8)


@pytest.mark.parametrize("call", [
    lambda: mo.wavelength_m(0), lambda: mo.kmh_to_ms(-1), lambda: mo.doppler_hz(1, math.nan), lambda: mo.doppler_hz(1, 1e9, math.inf),
    lambda: mo.coherence_time_s(1, 1.5), lambda: pr.fspl_db(0, 1e9), lambda: pr.reflection(0.1, 5 + 0j, "x"), lambda: mo.kmh_to_ms(True),
    lambda: no.clopper_pearson(3, 2), lambda: md.bpsk(-1),
])
def test_wrong_input_is_refused(call):
    with pytest.raises(ValueError):
        call()
