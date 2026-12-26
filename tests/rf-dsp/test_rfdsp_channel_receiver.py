"""Channel impairments, multipath, receiver relations, estimation and equalisation."""

import numpy as np
import pytest

from rfdsplab import channel as ch
from rfdsplab import equalization as eq
from rfdsplab import modulation as md
from rfdsplab import receiver as rx
from rfdsplab.montecarlo import rng_for


# --- noise and oscillators ---------------------------------------------------------

def test_awgn_variance_and_symmetry():
    w = ch.awgn(np.zeros(500_000, complex), 7.0, rng_for(1))
    n0 = 10 ** -0.7
    assert np.mean(np.abs(w) ** 2) == pytest.approx(n0, rel=0.01)
    assert w.real.var() == pytest.approx(w.imag.var(), rel=0.01)
    assert abs(np.mean(w**2)) < 0.01 * n0  # circular
    w8 = ch.awgn(np.zeros(500_000, complex), 7.0, rng_for(1), samples_per_symbol_energy=8)
    assert np.allclose(w8, w * np.sqrt(8))


def test_frequency_offset_is_exact_and_reversible():
    x = np.ones(1000, complex)
    y = ch.frequency_offset(x, 12.5, 1000)
    assert np.allclose(md.instantaneous_frequency(y, 1000), 12.5)
    assert np.allclose(ch.frequency_offset(y, -12.5, 1000), x)


def test_offset_integration_loss_matches_a_phasor_sum():
    fs, n = 1e5, 1000
    for df in (20.0, 50.0, 75.0):
        y = ch.frequency_offset(np.ones(n), df, fs)
        assert -20 * np.log10(abs(y.mean())) == pytest.approx(rx.cfo_integration_loss_db(df, n / fs), abs=1e-3)
    assert rx.cfo_integration_loss_db(0, 1) == 0


def test_sample_clock_offset_shifts_a_tone():
    fs, f0, ppm = 1.0, 0.05, 200.0
    x = np.exp(2j * np.pi * f0 * np.arange(20_000))
    y = ch.sample_clock_offset(x, ppm)
    slope = np.angle(np.vdot(y[:-1], y[1:])) / (2 * np.pi)
    assert slope == pytest.approx(f0 / (1 + ppm * 1e-6), rel=1e-7)
    assert np.allclose(ch.sample_clock_offset(x, 0.0), x)
    assert rx.clock_drift_symbols(20, 50_000) == pytest.approx(1.0)


def test_wiener_phase_noise_growth():
    ph = np.stack([ch.wiener_phase_noise(1000, 2.0, 1e4, rng_for(2, k)) for k in range(800)])
    assert ph[:, -1].var() == pytest.approx(2 * np.pi * 2.0 * 0.1, rel=0.15)
    s = 0.1
    z = np.exp(1j * s * rng_for(3).standard_normal(200_000))
    assert np.sqrt(np.mean(np.abs(z - 1) ** 2)) == pytest.approx(rx.evm_from_phase_noise(s), rel=0.01)


# --- quantisation --------------------------------------------------------------------

@pytest.mark.parametrize("bits", [6, 10, 14])
def test_full_scale_sine_quantisation(bits):
    x = np.sin(2 * np.pi * 0.1234567 * np.arange(200_000) + 0.3)
    e = ch.quantize(x, bits, 1.0) - x
    assert 10 * np.log10(x.var() / e.var()) == pytest.approx(rx.sine_sqnr_db(bits), abs=0.35)


def test_quantiser_levels_and_clipping():
    q = ch.quantize(np.linspace(-3, 3, 1001), 3, 1.0)
    assert len(np.unique(q)) == 8 and q.max() == pytest.approx(0.875) and q.min() == pytest.approx(-0.875)


# --- multipath --------------------------------------------------------------------------

def test_delay_statistics_two_equal_taps():
    mean, rms = ch.delay_statistics([0, 2e-6], [1, 1])
    assert mean == pytest.approx(1e-6) and rms == pytest.approx(1e-6)
    # Correlation of two equal taps is |cos(pi df t)|.
    assert ch.coherence_bandwidth([0, 2e-6], [1, 1], 0.5) == pytest.approx(1 / (3 * 2e-6), rel=1e-6)
    assert ch.coherence_bandwidth([0], [1]) == np.inf


def test_exponential_profile_closed_form():
    """|C(f)| = 1/sqrt(1+(2 pi f rms)^2), so the 50 % width is sqrt(3)/(2 pi rms)."""
    t, p = ch.exponential_profile(1e-6, 5e-9, 14)
    assert ch.delay_statistics(t, p)[1] == pytest.approx(1e-6, rel=0.01)
    assert ch.coherence_bandwidth(t, p) * 1e-6 == pytest.approx(np.sqrt(3) / (2 * np.pi), rel=0.01)


def test_coherence_bandwidth_respects_the_lower_bound():
    """P.1407 / Fleury limit: B(c) >= arccos(c) / (2 pi rms)."""
    rng = rng_for(4)
    for _ in range(20):
        t, p = np.sort(rng.random(5)) * 5e-6, rng.random(5)
        _, rms = ch.delay_statistics(t, p)
        for c in (0.5, 0.9):
            assert ch.coherence_bandwidth(t, p, c) >= np.arccos(c) / (2 * np.pi * rms) * (1 - 1e-9)


def test_tapped_delay_line():
    x = rng_for(5).standard_normal(50) + 0j
    y = ch.tapped_delay_line(x, [0, 3e-3], [1.0, 0.5j], 1e3)
    ref = np.convolve(x, [1, 0, 0, 0.5j])[:50]
    assert np.allclose(y, ref)
    g = np.stack([np.linspace(0, 1, 50)])
    assert np.allclose(ch.tapped_delay_line(x, [0], g, 1e3), x * g[0])


# --- noise figure and linearity -------------------------------------------------------------

def test_noise_floor_reference():
    assert rx.noise_density_dbm_hz() == pytest.approx(-173.975, abs=1e-3)
    assert rx.noise_power_dbm(1e6, 5) == pytest.approx(-173.975 + 60 + 5, abs=1e-3)
    assert rx.sensitivity_dbm(1e5, 6, 10) == pytest.approx(-107.975, abs=1e-3)
    # A cold source reduces only the source part of the noise.
    cold = 10 ** (rx.noise_power_dbm(1e6, 3, 100.0) / 10)
    assert cold == pytest.approx(1e3 * 1.380649e-23 * 1e6 * (100 + 290 * (10**0.3 - 1)))


def test_friis_cascade():
    # Matched attenuator (NF = loss) ahead of a receiver adds decibel for decibel.
    assert rx.cascade_noise_figure_db([-3, 20], [3, 5]) == pytest.approx(8.0)
    # Hand calculation: LNA 20 dB / 1 dB, then 10 dB NF.
    assert rx.cascade_noise_figure_db([20, 0], [1, 10]) == pytest.approx(10 * np.log10(10**0.1 + 9 / 100))
    lna_first = rx.cascade_noise_figure_db([20, -3], [1, 3])
    assert lna_first < rx.cascade_noise_figure_db([-3, 20], [3, 1])


def test_intercept_and_dynamic_range():
    assert rx.cascade_iip3_dbm([10], [-5]) == pytest.approx(-5)
    assert rx.cascade_iip3_dbm([20, 0], [100, 10]) == pytest.approx(-10, abs=1e-6)
    assert rx.spurious_free_dynamic_range_db(-10, -115) == pytest.approx(70)


def test_ebn0_snr_and_sinr():
    assert rx.ebn0_to_snr_db(8, 2e5, 1e5) == pytest.approx(8 + 3.0103, abs=1e-4)
    assert rx.ebn0_to_esn0_db(5, 4) == pytest.approx(5 + 6.0206, abs=1e-4)
    assert rx.sinr_db(-90, -110) == pytest.approx(20)
    assert rx.sinr_db(-90, -200, [-99]) == pytest.approx(9)
    assert rx.sinr_db(-90, -200, (), [-81], adjacent_rejection_db=18) == pytest.approx(9)
    assert rx.desensitization_db(-110, -110) == pytest.approx(3.0103, abs=1e-4)
    assert rx.jitter_snr_db(1e8, 1e-12) == pytest.approx(64.04, abs=0.01)
    assert rx.oversampling_gain_db(4e6, 1e6) == pytest.approx(6.0206, abs=1e-4)


def test_agc_settles_at_the_same_rate_for_any_step_size():
    step, n = 0.01, 3000
    errs = []
    for level in (1e-3, 1e-1, 10.0):
        out, gain = rx.agc_loop(np.full(n, level), step)
        assert abs(out[-1]) == pytest.approx(1.0, rel=1e-3)
        want = -20 * np.log10(level)
        errs.append((want - gain[100]) / want)
    assert np.allclose(errs, (1 - step) ** 100)


# --- estimation and equalisation ----------------------------------------------------------------

def test_ls_estimate_is_exact_without_noise_and_unbiased_with_it():
    rng, h = rng_for(6), np.array([0.8, 0.5 - 0.2j, 0.1j])
    p = 1.0 - 2 * rng.integers(0, 2, 32)
    clean = np.convolve(p, h)[:32]
    assert np.allclose(eq.ls_channel_estimate(clean, p, 3), h)
    est = np.array([eq.ls_channel_estimate(ch.awgn(clean, 10.0, rng), p, 3) for _ in range(3000)])
    assert np.allclose(est.mean(axis=0), h, atol=0.01)
    assert np.mean(np.sum(np.abs(est - h) ** 2, axis=1)) == pytest.approx(eq.ls_estimate_mse(p, 3, 0.1), rel=0.06)


def test_linear_equaliser_mmse_prediction():
    rng, h, nv = rng_for(7), np.array([1.0, 0.5, -0.2]), 0.05
    w, delay, mmse = eq.linear_equalizer(h, 15, nv)
    s = md.psk_constellation(4)[rng.integers(0, 4, 200_000)]
    r = ch.awgn(np.convolve(s, h)[: s.size], -10 * np.log10(nv), rng)
    y = np.convolve(r, w)[: s.size]
    assert np.mean(np.abs(y[100 + delay:] - s[100:-delay or None]) ** 2) == pytest.approx(mmse, rel=0.02)
    _, _, zf = eq.linear_equalizer(h, 31, 0.0)
    assert zf < 1e-4  # invertible channel: residual error vanishes with length


@pytest.mark.parametrize("call", [
    lambda: ch.sample_clock_offset(np.ones(9), 2e5), lambda: ch.quantize(np.ones(3), 0, 1.0),
    lambda: ch.delay_statistics([0, 1], [1]), lambda: ch.delay_statistics([0, 1], [0, 0]),
    lambda: ch.coherence_bandwidth([0, 1e-6], [1, 1], 1.0), lambda: ch.tapped_delay_line(np.ones(4), [0, 1], [1.0], 1.0),
    lambda: ch.awgn(np.ones(3), np.nan, rng_for(1)), lambda: rx.cascade_noise_figure_db([1, 2], [3]),
    lambda: rx.noise_power_dbm(0), lambda: rx.oversampling_gain_db(1, 2), lambda: rx.agc_loop(np.ones(3), 1.5),
    lambda: eq.ls_channel_estimate(np.ones(4), np.ones(4), 3)])
def test_invalid_inputs(call):
    with pytest.raises(ValueError):
        call()
