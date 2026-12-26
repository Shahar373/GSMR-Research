"""Simulated error rates against theory, and theory against itself."""

import numpy as np
import pytest

from rfdsplab import ber_theory as th
from rfdsplab import channel as ch
from rfdsplab import detection as det
from rfdsplab import modulation as md
from rfdsplab.fading import rayleigh_samples, rician_samples
from rfdsplab.montecarlo import rng_for

lin = lambda db: 10 ** (np.asarray(db) / 10)


def z_score(errors, trials, p):
    return (errors - trials * p) / np.sqrt(trials * p * (1 - p))


# --- closed forms -------------------------------------------------------------------

def test_reference_operating_points():
    # Q(sqrt(2 x)) = 1e-5 at x = 9.588 dB is a standard tabulated value.
    assert th.bpsk_awgn(lin(9.588)) == pytest.approx(1e-5, rel=2e-3)
    assert th.dbpsk_awgn(lin(10.342)) == pytest.approx(1e-5, rel=2e-3)
    assert th.bpsk_rayleigh(lin(24)) == pytest.approx(1 / (4 * lin(24)), rel=5e-3)  # high-SNR law


def test_formulas_agree_where_they_must():
    g = lin([0, 4, 8, 12])
    assert np.allclose(th.mpsk_ser_awgn(g, 2), th.bpsk_awgn(g), rtol=1e-6)
    pe = th.bpsk_awgn(g)
    assert np.allclose(th.mpsk_ser_awgn(2 * g, 4), 1 - (1 - pe) ** 2, rtol=1e-6)
    assert np.allclose(th.mqam_ser_awgn(2 * g, 4), 1 - (1 - pe) ** 2, rtol=1e-9)
    assert np.allclose(th.mfsk_noncoherent_ber_awgn(g, 2), 0.5 * np.exp(-g / 2))
    assert np.allclose(th.bpsk_rician(g, 0.0), th.bpsk_rayleigh(g), rtol=1e-6)
    assert np.allclose(th.bpsk_nakagami(g, 1.0), th.bpsk_rayleigh(g), rtol=1e-6)
    assert np.allclose(th.bpsk_rician(g, 1e6), pe, rtol=1e-2)
    assert np.allclose(th.bpsk_rayleigh_mrc(g, 1), th.bpsk_rayleigh(g))
    # Two-branch MRC over Rayleigh is Nakagami m=2 with twice the mean.
    assert np.allclose(th.bpsk_rayleigh_mrc(g, 2), th.bpsk_nakagami(2 * g, 2.0), rtol=1e-6)


def test_dqpsk_against_direct_integration():
    """Average the conditional phase-error probability over a differential phase density."""
    from scipy.integrate import quad
    g = 2 * lin(6.0)  # Es/N0
    # P(phase error beyond psi), Pawula-Rice-Roberts form
    def tail(psi):
        f = lambda t: np.exp(-g * (1 - np.cos(psi) * np.cos(t))) / (1 - np.cos(psi) * np.cos(t))
        return np.sin(psi) / (4 * np.pi) * quad(f, -np.pi / 2, np.pi / 2)[0]
    # One bit: errors when the error angle lies in (pi/4, 5pi/4).
    direct = tail(np.pi / 4) + tail(3 * np.pi / 4)
    assert th.dqpsk_ber_awgn(lin(6.0)) == pytest.approx(direct, rel=1e-6)


def test_fading_floor_and_frame_error_rate():
    assert th.dbpsk_rayleigh(1e12, rho=0.99) == pytest.approx(0.005, rel=1e-6)
    assert th.dbpsk_rayleigh(10.0) == pytest.approx(1 / 22)
    assert th.frame_error_rate(1e-3, 100) == pytest.approx(1 - 0.999**100)
    assert th.frame_error_rate(1e-12, 1) == pytest.approx(1e-12)


def test_all_error_rates_decrease_with_snr():
    g = lin(np.linspace(-5, 15, 21))
    for f in (th.bpsk_awgn, th.dbpsk_awgn, th.qam16_ber_awgn, th.dqpsk_ber_awgn, th.bpsk_rayleigh,
              lambda x: th.bpsk_rician(x, 4.0), lambda x: th.mfsk_noncoherent_ber_awgn(x, 4)):
        assert np.all(np.diff(f(g)) < 0) and np.all(f(g) <= 0.5)


# --- Monte Carlo -----------------------------------------------------------------------

@pytest.mark.parametrize("name,points,ebn0,theory", [
    ("bpsk", md.psk_constellation(2), 5, th.bpsk_awgn), ("qpsk", md.psk_constellation(4), 5, th.bpsk_awgn),
    ("16qam", md.qam_constellation(16), 8, th.qam16_ber_awgn)])
def test_linear_modulation_in_awgn(name, points, ebn0, theory):
    k, n = int(np.log2(len(points))), 600_000
    rng = rng_for(20, name)
    bits = md.random_bits(n, rng)
    r = ch.awgn(md.map_symbols(bits, points), ebn0 + 10 * np.log10(k), rng)
    errors = np.count_nonzero(md.index_to_bits(md.nearest_symbol(r, points), k) != bits)
    assert abs(z_score(errors, n, theory(lin(ebn0)))) < 3.5


def test_pi4dqpsk_in_awgn():
    rng, n = rng_for(21), 600_000
    bits = md.random_bits(n, rng)
    r = ch.awgn(md.pi4dqpsk_modulate(bits), 7 + 10 * np.log10(2), rng)
    errors = np.count_nonzero(md.pi4dqpsk_demodulate(r) != bits)
    assert abs(z_score(errors, n, th.dqpsk_ber_awgn(lin(7)))) < 4.5  # adjacent decisions are correlated


@pytest.mark.parametrize("k_lin", [0.0, 5.0])
def test_bpsk_in_flat_fading(k_lin):
    rng, n, g = rng_for(22, k_lin), 400_000, 10.0
    h = rician_samples(n, k_lin, rng) if k_lin else rayleigh_samples(n, rng)
    s = 1.0 - 2 * md.random_bits(n, rng)
    r = ch.awgn(h * s, g, rng)
    errors = np.count_nonzero((r * np.conj(h)).real * s < 0)
    assert abs(z_score(errors, n, th.bpsk_rician(lin(g), k_lin))) < 3.5


@pytest.mark.parametrize("name,bt", [("msk", None), ("gmsk", 0.3), ("gmsk", 0.5)])
def test_cpm_detector(name, bt):
    sps, blocks, n = 4, 200, 510
    g = md.frequency_pulse("rec", sps) if bt is None else md.frequency_pulse("gauss", sps, bt=bt)
    rng = rng_for(23, name, bt)
    a = md.bits_to_bipolar(md.random_bits(blocks * n, rng)).reshape(blocks, n)
    x = np.stack([md.cpm_modulate(row, g, sps) for row in a])
    core = slice(5, n - 5)
    assert np.array_equal(det.cpm_mlse(x, g, sps)[:, core], a[:, core])
    ebn0 = 6.0
    out = det.cpm_mlse(ch.awgn(x, ebn0, rng, sps), g, sps)
    ber = np.mean(out[:, core] != a[:, core])
    bound = th.cpm_union_ber(lin(ebn0), g, sps)
    # At this level the union bound is tight from above; no detector beats antipodal signalling.
    assert th.bpsk_awgn(lin(ebn0)) * 0.9 < ber < bound * 1.12


def test_isi_detector_beats_symbol_decisions_and_is_error_free_without_noise():
    h = np.array([0.6, 1.0, 0.6]) / np.sqrt(1.72)
    rng = rng_for(24)
    s = 1.0 - 2 * rng.integers(0, 2, (100, 400))
    clean = np.stack([np.convolve(np.concatenate([[1, 1], row]), h)[2:402] for row in s])
    assert np.array_equal(det.bpsk_isi_mlse(clean, h), s)
    r = ch.awgn(clean, 8.0, rng)
    err = np.mean(det.bpsk_isi_mlse(r, h) != s)
    assert err < 0.2 * np.mean(np.sign(r[:, 1:].real) != s[:, :-1])
    # Brute-force check: Viterbi picks the best of all sequences on a short block.
    from itertools import product
    short = r[:5, :8]
    all_s = np.array(list(product([1.0, -1.0], repeat=8)))
    cand = np.stack([np.convolve(np.concatenate([[1, 1], row]), h)[2:10] for row in all_s])
    best = all_s[np.argmin(np.sum(np.abs(short[:, None] - cand[None]) ** 2, axis=2), axis=1)]
    assert np.array_equal(det.bpsk_isi_mlse(short, h), best)


@pytest.mark.parametrize("call", [
    lambda: th.bpsk_awgn(-1.0), lambda: th.mfsk_noncoherent_ser_awgn(1.0, 1), lambda: th.frame_error_rate(1e-3, 0),
    lambda: det.cpm_mlse(np.ones((1, 9)), np.full(4, 0.5), 4), lambda: det.cpm_mlse(np.ones((1, 8)), np.full(4, 0.5), 4, 2, 4)])
def test_invalid_inputs(call):
    with pytest.raises(ValueError):
        call()
