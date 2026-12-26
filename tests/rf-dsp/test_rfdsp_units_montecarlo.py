"""Units, input checks, seeding and confidence intervals."""

import numpy as np
import pytest
from scipy.stats import binom

from rfdsplab import montecarlo as mc
from rfdsplab import units as u


def test_db_round_trip_and_reference_levels():
    x = np.array([1e-12, 1.0, 37.5])
    assert np.allclose(u.db_to_lin(u.lin_to_db(x)), x, rtol=1e-12)
    assert u.w_to_dbm(1.0) == pytest.approx(30.0)
    assert u.dbm_to_w(0.0) == pytest.approx(1e-3)
    assert u.power_sum_dbm([-100, -100]) == pytest.approx(-100 + 10 * np.log10(2))
    assert u.kmh_to_ms(360) == pytest.approx(100.0)


@pytest.mark.parametrize("bad", [0, -1, np.nan, np.inf])
def test_positive_rejects(bad):
    with pytest.raises(ValueError):
        u.positive("x", bad)


@pytest.mark.parametrize("bad", [0, -3, 2.5, True])
def test_positive_int_rejects(bad):
    with pytest.raises(ValueError):
        u.positive_int("n", bad)


def test_rng_streams_are_repeatable_and_label_specific():
    a = mc.rng_for(7, "awgn", 3).standard_normal(1000)
    assert np.array_equal(a, mc.rng_for(7, "awgn", 3).standard_normal(1000))
    for other in (mc.rng_for(8, "awgn", 3), mc.rng_for(7, "awgn", 4), mc.rng_for(7, "fading", 3)):
        assert abs(np.corrcoef(a, other.standard_normal(1000))[0, 1]) < 0.12  # about 3.8 sigma


@pytest.mark.parametrize("bad", [-1, 1.5, True])
def test_rng_rejects_bad_seed(bad):
    with pytest.raises(ValueError):
        mc.rng_for(bad)


def test_clopper_pearson_inverts_the_binomial_tails():
    """Defining property, checked against the binomial distribution itself."""
    k, n = 7, 200
    lo, hi = mc.clopper_pearson_interval(k, n)
    assert binom.sf(k - 1, n, lo) == pytest.approx(0.025, rel=1e-6)
    assert binom.cdf(k, n, hi) == pytest.approx(0.025, rel=1e-6)


def test_intervals_at_the_edges():
    lo, hi = mc.clopper_pearson_interval(0, 1000)
    assert lo == 0 and hi == pytest.approx(1 - 0.025 ** (1 / 1000), rel=1e-9)
    assert mc.clopper_pearson_interval(1000, 1000)[1] == 1
    lo_w, hi_w = mc.wilson_interval(0, 1000)
    assert lo_w == 0 and 0 < hi_w < 0.005


@pytest.mark.parametrize("p", [0.002, 0.05, 0.4])
def test_exact_coverage_of_intervals(p):
    """Coverage summed over the binomial law, so no sampling error enters."""
    n = 400
    k = np.arange(n + 1)
    prob = binom.pmf(k, n, p)
    cp = np.array([lo <= p <= hi for lo, hi in (mc.clopper_pearson_interval(int(i), n) for i in k)])
    wi = np.array([lo <= p <= hi for lo, hi in (mc.wilson_interval(int(i), n) for i in k)])
    assert prob[cp].sum() >= 0.95
    assert prob[wi].sum() > 0.90


def test_run_error_count_stops_on_errors_or_trials():
    rng = mc.rng_for(1, "stop")
    est = mc.run_error_count(lambda r: (int((r.random(1000) < 0.1).sum()), 1000), rng, min_errors=300)
    assert 300 <= est.errors < 500 and est.contains(0.1)
    none = mc.run_error_count(lambda r: (0, 1000), rng, min_errors=10, max_trials=5000)
    assert none.trials == 5000 and none.rate == 0 and none.ci_high > 0


@pytest.mark.parametrize("args", [(5, 0), (-1, 10), (11, 10)])
def test_invalid_counts(args):
    with pytest.raises(ValueError):
        mc.clopper_pearson_interval(*args)


def test_mean_interval():
    m, lo, hi = mc.mean_interval(mc.rng_for(2).normal(5, 2, 10_000))
    assert lo < 5 < hi and hi - lo == pytest.approx(2 * 1.96 * 2 / 100, rel=0.03)
    with pytest.raises(ValueError):
        mc.mean_interval([1.0])
