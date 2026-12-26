"""Doppler geometry, coherence time, cell change and link budgets."""

import numpy as np
import pytest
from scipy.integrate import dblquad
from scipy.stats import norm

from rfdsplab import linkbudget as lb
from rfdsplab import mobility as mob
from rfdsplab.montecarlo import rng_for
from rfdsplab.units import C0

SPEEDS = [0, 30, 80, 120, 160, 200, 250, 300, 350, 400]


@pytest.mark.parametrize("v", SPEEDS)
def test_max_doppler(v):
    assert mob.max_doppler_hz(v, 1e9) == pytest.approx(v / 3.6 * 1e9 / C0)


def test_doppler_hand_value_and_sign():
    assert mob.max_doppler_hz(300, 1e9) == pytest.approx(277.97, abs=0.01)
    assert mob.doppler_shift_hz(300, 1e9, 0) > 0 > mob.doppler_shift_hz(300, 1e9, np.pi)
    assert abs(mob.doppler_shift_hz(300, 1e9, np.pi / 2)) < 1e-9
    assert mob.relativistic_correction_hz(400, 1e9) < 1e-4


def test_3gpp_high_speed_profile_values():
    """TS 36.104 Annex B.3 lists the maximum shifts that its own carrier and speed imply."""
    # Both pairs give 4.13 GHz, twice a 2.07 GHz carrier: consistent with a base station that
    # sees the two-way shift of a mobile locked to its Doppler-shifted downlink.
    f1, f3 = 1340 * C0 / (350 / 3.6), 1150 * C0 / (300 / 3.6)
    assert f1 == pytest.approx(f3, rel=0.003)


def test_flyby_is_the_derivative_of_range():
    v, f, d = 250, 1e9, 20.0
    s = np.linspace(300, -300, 60001)  # distance to go
    shift, rate = mob.flyby(v, f, d, s)
    dt = abs(s[1] - s[0]) / (v / 3.6)
    range_rate = np.gradient(np.hypot(s, d), dt)
    assert np.allclose(shift[1:-1], -f / C0 * range_rate[1:-1], atol=1e-2)
    assert np.allclose(rate[1:-1], np.gradient(shift, dt)[1:-1], rtol=1e-3, atol=0.1)
    assert np.abs(rate).max() == pytest.approx(mob.max_doppler_rate(v, f, d), rel=1e-6)


def test_coherence_time_rules():
    # J0 falls to 0.5 at x = 1.5211 (between tabulated J0(1.5)=0.5118 and J0(1.6)=0.4554).
    fd = mob.max_doppler_hz(200, 1e9)
    rules = {"correlation50": 0.24210, "clarke": 0.17905, "geometric": 0.42314, "inverse": 1.0}
    for rule, c in rules.items():
        assert mob.coherence_time_s(200, 1e9, rule) * fd == pytest.approx(c, abs=2e-5)
    assert mob.coherence_time_s(0, 1e9) == np.inf
    assert mob.coherence_time_s(100, 1e9) == pytest.approx(2 * mob.coherence_time_s(200, 1e9))
    with pytest.raises(ValueError):
        mob.coherence_time_s(100, 1e9, "guess")


def test_overlap_and_two_way_offset():
    assert mob.required_overlap_m(360, 2, 1, 0.5) == pytest.approx(350)
    assert mob.required_overlap_m(360, 2, 1, 0.5, attempts=2) == pytest.approx(500)
    assert mob.two_way_frequency_uncertainty_hz(300, 1e9, 0.1) == pytest.approx(2 * 277.97 + 100, abs=0.02)


def test_cell_change_without_shadowing_is_deterministic():
    kw = dict(spacing_m=5000, exponent=3.0, shadow_sigma_db=0.0, decorr_m=50, filter_s=0.05, dwell_s=0.1, step_s=0.1)
    first, count = mob.simulate_cell_change(200, hysteresis_db=3, rng=rng_for(1), trials=3, **kw)
    # 30 log10(x/(D-x)) = 3 dB
    x = 5000 * 10**0.1 / (1 + 10**0.1)
    assert np.all(count == 1) and np.allclose(first, first[0]) and first[0] == pytest.approx(x, abs=12)
    late, _ = mob.simulate_cell_change(200, hysteresis_db=6, rng=rng_for(1), trials=1, **kw)
    assert late[0] > first[0]


def test_hysteresis_suppresses_repeated_changes():
    kw = dict(spacing_m=5000, exponent=3.0, shadow_sigma_db=4.0, decorr_m=50, filter_s=1.0, dwell_s=0.5,
              step_s=0.1, trials=40)
    few = mob.simulate_cell_change(200, hysteresis_db=6, rng=rng_for(2), **kw)[1].mean()
    many = mob.simulate_cell_change(200, hysteresis_db=0, rng=rng_for(2), **kw)[1].mean()
    assert many > 2 * few


# --- link budget --------------------------------------------------------------------------

BASE = dict(tx_power_dbm=40, tx_gain_dbi=15, rx_gain_dbi=2, path_loss_db=120, bandwidth_hz=1e5, noise_figure_db=6,
            required_snr_db=10, tx_feeder_loss_db=3, rx_feeder_loss_db=2, penetration_loss_db=4, fading_margin_db=5,
            shadowing_margin_db=6, interference_margin_db=1)


def test_budget_hand_calculation_and_item_sum():
    b = lb.LinkBudget(**BASE)
    assert b.eirp_dbm == 52 and b.rx_power_dbm == -72
    assert b.noise_dbm == pytest.approx(-117.975, abs=1e-3)
    assert b.residual_db == pytest.approx(-72 + 117.975 - 10 - 12, abs=1e-3)
    assert sum(v for _, v in b.items()) == pytest.approx(b.residual_db)
    at_limit = lb.LinkBudget(**{**BASE, "path_loss_db": b.max_path_loss_db})
    assert at_limit.residual_db == pytest.approx(0, abs=1e-9)


@pytest.mark.parametrize("change", [dict(path_loss_db=-1), dict(bandwidth_hz=0), dict(fading_margin_db=-2),
                                    dict(tx_power_dbm=np.nan)])
def test_budget_rejects(change):
    with pytest.raises(ValueError):
        lb.LinkBudget(**{**BASE, **change})


def test_shadowing_margin():
    assert lb.shadowing_margin_db(0.95, 6) == pytest.approx(9.869, abs=1e-3)
    assert lb.edge_probability(lb.shadowing_margin_db(0.9, 8), 8) == pytest.approx(0.9)
    with pytest.raises(ValueError):
        lb.shadowing_margin_db(1.0, 6)


@pytest.mark.parametrize("margin,sigma,n", [(0, 8, 4), (6, 6, 3), (12, 4, 2), (-5, 8, 3.5)])
def test_disc_coverage_against_integration(margin, sigma, n):
    val = dblquad(lambda r, _: 2 * r * norm.cdf((margin - 10 * n * np.log10(r)) / sigma), 0, 1, 1e-9, 1)[0]
    assert lb.disc_coverage(margin, sigma, n) == pytest.approx(val, abs=1e-6)


def test_track_coverage_against_monte_carlo():
    rng, n = rng_for(3), 400_000
    x = rng.uniform(0.02, 1, n)
    hit = np.mean(5 - 30 * np.log10(x) + 6 * rng.standard_normal(n) > 0)
    p = lb.track_coverage(5, 6, 3)
    assert abs(hit - p) < 4 * np.sqrt(p * (1 - p) / n)
    assert lb.edge_probability(5, 6) < lb.disc_coverage(5, 6, 3) < p
