"""Fading distributions, Doppler processes and diversity."""

import numpy as np
import pytest
from scipy.integrate import quad
from scipy.stats import kstest, rice

from rfdsplab import diversity as dv
from rfdsplab import fading as fd
from rfdsplab.montecarlo import rng_for


@pytest.mark.parametrize("pdf", [lambda r: fd.rayleigh_pdf(r, 2.0), lambda r: fd.rician_pdf(r, 5.0, 2.0),
                                 lambda r: fd.rician_pdf(r, 100.0, 2.0),
                                 lambda r: fd.nakagami_pdf(r, 0.5, 2.0), lambda r: fd.nakagami_pdf(r, 3.0, 2.0)])
def test_pdfs_have_unit_area_and_stated_power(pdf):
    assert quad(pdf, 0, 15, limit=200, points=[1.4])[0] == pytest.approx(1, abs=1e-7)
    assert quad(lambda r: r**2 * pdf(r), 0, 15, limit=200, points=[1.4])[0] == pytest.approx(2.0, abs=1e-6)


def test_distribution_limits():
    r = np.linspace(0.01, 4, 200)
    assert np.allclose(fd.rician_pdf(r, 0.0), fd.rayleigh_pdf(r))
    assert np.allclose(fd.nakagami_pdf(r, 1.0), fd.rayleigh_pdf(r))
    assert np.allclose(fd.nakagami_cdf(r, 1.0), fd.rayleigh_cdf(r))
    assert fd.rician_k_to_nakagami_m(0) == 1
    assert np.isfinite(fd.rician_pdf(1.0, 1e5))  # no Bessel overflow


def test_rician_pdf_against_scipy():
    k, r = 4.0, np.linspace(0.05, 3, 50)
    scale = np.sqrt(1 / (2 * (k + 1)))
    assert np.allclose(fd.rician_pdf(r, k), rice.pdf(r, np.sqrt(2 * k), scale=scale), rtol=1e-9)


def test_sampled_envelopes_follow_their_distributions():
    """Kolmogorov-Smirnov at the 0.1 % level with fixed seeds."""
    n = 50_000
    assert kstest(np.abs(fd.rayleigh_samples(n, rng_for(1))), fd.rayleigh_cdf).pvalue > 1e-3
    k = 6.0
    s = np.sqrt(1 / (2 * (k + 1)))
    assert kstest(np.abs(fd.rician_samples(n, k, rng_for(2))), rice(np.sqrt(2 * k), scale=s).cdf).pvalue > 1e-3
    for m in (0.5, 2.5):
        assert kstest(fd.nakagami_samples(n, m, rng_for(3, m)), lambda r: fd.nakagami_cdf(r, m)).pvalue > 1e-3


def test_ks_test_has_power_to_reject():
    """Guards the check above: a K=2 envelope must not pass as Rayleigh."""
    assert kstest(np.abs(fd.rician_samples(50_000, 2.0, rng_for(4))), fd.rayleigh_cdf).pvalue < 1e-10


@pytest.mark.parametrize("k_db", [3, 10])
def test_k_estimator(k_db):
    k = 10 ** (k_db / 10)
    est = fd.estimate_rician_k(np.abs(fd.rician_samples(200_000, k, rng_for(5, k_db))))
    assert 10 * np.log10(est) == pytest.approx(k_db, abs=0.15)


def test_doppler_spectrum_and_correlation_are_a_transform_pair():
    f_d, tau = 80.0, 0.004
    # Substitute f = fd sin(u) to remove the band-edge singularity.
    val = quad(lambda x: np.cos(2 * np.pi * f_d * np.sin(x) * tau) / np.pi, -np.pi / 2, np.pi / 2)[0]
    assert fd.jakes_autocorrelation(tau, f_d) == pytest.approx(val, abs=1e-9)
    assert np.all(fd.jakes_psd(np.array([-81.0, 81.0]), f_d) == 0)


def test_spectral_process_correlation_and_band_limit():
    fs, f_d, n = 2000.0, 60.0, 16384
    x = fd.rayleigh_process(n, fs, f_d, rng_for(6), shape=(64,))
    assert np.mean(np.abs(x) ** 2) == pytest.approx(1, abs=0.03)
    for lag in (3, 8, 16, 30):
        r = np.mean(x[:, :-lag] * np.conj(x[:, lag:]))
        assert r.real == pytest.approx(fd.jakes_autocorrelation(lag / fs, f_d), abs=0.03)
        assert abs(r.imag) < 0.03
    spec = np.mean(np.abs(np.fft.fft(x)) ** 2, axis=0)
    outside = np.abs(np.fft.fftfreq(n, 1 / fs)) > f_d + fs / n
    assert spec[outside].max() < 1e-20 * spec.max()


def test_sum_of_sinusoids_correlation():
    t = np.arange(20) * 1e-3
    x = fd.zheng_xiao_process(t, 60.0, rng_for(7), trials=20_000)
    r = np.mean(x[:, :1] * np.conj(x), axis=0)
    assert np.max(np.abs(r - fd.jakes_autocorrelation(t, 60.0))) < 0.03


def test_zero_doppler_is_frozen():
    x = fd.rayleigh_process(100, 1e3, 0.0, rng_for(8), shape=(3,))
    assert np.all(x == x[:, :1])


def test_undersampled_doppler_is_refused():
    with pytest.raises(ValueError):
        fd.rayleigh_process(100, 100.0, 60.0, rng_for(9))


def test_crossing_rate_and_fade_duration():
    f_d, fs = 50.0, 10_000.0
    env = np.abs(fd.rayleigh_process(65536, fs, f_d, rng_for(10), shape=(40,)))
    for level_db in (-15, -10, 0):
        rho = 10 ** (level_db / 20)
        lcr, afd = fd.measure_crossings(env, rho, fs)
        assert lcr == pytest.approx(fd.level_crossing_rate(rho, f_d), rel=0.06)
        assert afd == pytest.approx(fd.average_fade_duration(rho, f_d), rel=0.06)
        assert fd.level_crossing_rate(rho, f_d) * fd.average_fade_duration(rho, f_d) == pytest.approx(
            fd.rayleigh_cdf(rho))  # rate x duration = probability


def test_rician_process_specular_fraction():
    x = fd.rician_process(4096, 1e3, 40.0, 9.0, rng_for(11), shape=(200,))
    assert np.mean(np.abs(x) ** 2) == pytest.approx(1, abs=0.02)
    assert fd.estimate_rician_k(np.abs(x)) == pytest.approx(9.0, rel=0.08)


def test_deep_fade_probability_is_inverse_to_margin():
    assert fd.rayleigh_outage(30) == pytest.approx(1e-3, rel=1e-3)


# --- diversity ---------------------------------------------------------------------

def test_combiner_ordering_and_mean_gains():
    g = fd.rayleigh_samples((3, 400_000), rng_for(12))
    s, e, m = (dv.combined_power(g, k) for k in ("selection", "equal_gain", "maximal_ratio"))
    assert np.all(m >= e - 1e-12) and np.all(m >= s - 1e-12)
    assert s.mean() == pytest.approx(1 + 1 / 2 + 1 / 3, rel=0.01)
    assert e.mean() == pytest.approx(1 + 2 * np.pi / 4, rel=0.01)
    assert m.mean() == pytest.approx(3, rel=0.01)


@pytest.mark.parametrize("branches", [1, 2, 4])
def test_outage_formulas(branches):
    g = fd.rayleigh_samples((branches, 400_000), rng_for(13, branches))
    x = 0.5
    for method, theory in (("selection", dv.selection_outage), ("maximal_ratio", dv.mrc_outage)):
        p = theory(x, branches)
        sim = np.mean(dv.combined_power(g, method) < x)
        assert abs(sim - p) < 4 * np.sqrt(p * (1 - p) / 400_000)


def test_correlated_branches():
    g = dv.correlated_rayleigh(200_000, 0.7, rng_for(14))
    assert np.mean(g[0] * np.conj(g[1])).real == pytest.approx(0.7, abs=0.01)
    assert np.array_equal(*dv.correlated_rayleigh(10, 1.0, rng_for(15)))


@pytest.mark.parametrize("call", [
    lambda: fd.nakagami_samples(10, 0.3, rng_for(1)), lambda: fd.nakagami_pdf(1.0, 0.2),
    lambda: fd.rayleigh_pdf(-1.0), lambda: dv.combined_power(np.ones((2, 2)), "best"),
    lambda: dv.correlated_rayleigh(10, 1.5, rng_for(1)), lambda: dv.selection_outage(1.0, 0)])
def test_invalid_inputs(call):
    with pytest.raises(ValueError):
        call()
