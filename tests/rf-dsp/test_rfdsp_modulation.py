"""Constellations, pulse shaping, CPM structure and spectra."""

import numpy as np
import pytest

from rfdsplab import modulation as md
from rfdsplab import spectral as sp
from rfdsplab.ber_theory import cpm_error_events, cpm_min_distance
from rfdsplab.montecarlo import rng_for


@pytest.mark.parametrize("points", [md.psk_constellation(2), md.psk_constellation(4), md.psk_constellation(8),
                                    md.qam_constellation(16), md.qam_constellation(64)])
def test_constellations_have_unit_energy_and_gray_labels(points):
    assert np.mean(np.abs(points) ** 2) == pytest.approx(1)
    d = np.abs(points[:, None] - points[None, :]) + np.eye(len(points)) * 9
    for i, j in np.argwhere(np.isclose(d, d.min())):
        assert bin(int(i) ^ int(j)).count("1") == 1


def test_bit_mapping_round_trip():
    bits = md.random_bits(1200, rng_for(1))
    for pts in (md.psk_constellation(8), md.qam_constellation(16)):
        k = int(np.log2(len(pts)))
        assert np.array_equal(md.index_to_bits(md.nearest_symbol(md.map_symbols(bits, pts), pts), k), bits)
    assert np.array_equal(md.pi4dqpsk_demodulate(md.pi4dqpsk_modulate(bits) * np.exp(1.234j)), bits)


def test_pi4dqpsk_never_crosses_the_origin():
    x = md.pi4dqpsk_modulate(md.random_bits(4000, rng_for(2)))
    step = np.angle(x[1:] * np.conj(x[:-1]))
    assert np.allclose(np.abs(np.abs(step) / (np.pi / 4) - 2), 1)  # only 45 or 135 degrees


@pytest.mark.parametrize("rolloff", [0.2, 0.25, 0.35, 1.0])
def test_rrc_pair_is_nyquist(rolloff):
    sps = 8
    h = md.root_raised_cosine(rolloff, sps, 24)
    rc = np.convolve(h, h)
    mid = len(rc) // 2
    assert rc[mid] == pytest.approx(1)
    others = np.delete(rc[mid % sps:: sps], mid // sps)
    assert np.max(np.abs(others)) < 3e-3  # limited by truncation


# --- CPM ------------------------------------------------------------------------------

PULSES = {"msk": ("rec", {}), "rc2": ("rc", {"length": 2}), "g30": ("gauss", {"bt": 0.3}), "g50": ("gauss", {"bt": 0.5})}


def pulse(name, sps=16):
    kind, kw = PULSES[name]
    return md.frequency_pulse(kind, sps, **kw)


@pytest.mark.parametrize("name", PULSES)
def test_pulse_area_gives_h_pi_per_symbol(name):
    sps = 16
    g = pulse(name, sps)
    assert g.sum() / sps == pytest.approx(0.5)
    phase = md.cpm_phase(np.ones(30), g, sps, 0.5)
    assert phase[25 * sps - 1] - phase[24 * sps - 1] == pytest.approx(np.pi / 2)


@pytest.mark.parametrize("name", PULSES)
def test_constant_envelope_and_phase_continuity(name):
    sps = 32
    a = md.bits_to_bipolar(md.random_bits(500, rng_for(3)))
    x = md.cpm_modulate(a, pulse(name, sps), sps)
    assert md.papr_db(x) == pytest.approx(0, abs=1e-9)
    # |d phase| per sample is bounded by the peak deviation h/(2T).
    assert np.max(np.abs(np.angle(x[1:] * np.conj(x[:-1])))) <= np.pi / 2 / sps * 1.0001


def test_msk_frequency_is_plus_minus_quarter_rate():
    sps = 20
    a = md.bits_to_bipolar(md.random_bits(200, rng_for(4)))
    f = md.instantaneous_frequency(md.cpm_modulate(a, pulse("msk", sps), sps), sps)
    assert np.allclose(np.abs(f), 0.25)


def test_msk_equals_offset_qpsk_with_half_sine_pulses():
    """Independent construction: at even instants the phase is a multiple of pi/2."""
    sps = 8
    a = md.bits_to_bipolar(md.random_bits(64, rng_for(5)))
    x = md.cpm_modulate(a, pulse("msk", sps), sps)
    t = (np.arange(x.size) + 1) / sps
    i, q = x.real, x.imag
    for k in range(1, 30):  # I carries +-cos over [2k-1, 2k+1], Q carries +-sin over [2k, 2k+2]
        s = (t > 2 * k - 1) & (t < 2 * k + 1)
        ratio = i[s] / np.cos(np.pi * t[s] / 2)
        assert np.allclose(ratio, ratio[0]) and abs(ratio[0]) == pytest.approx(1)
        s = (t > 2 * k) & (t < 2 * k + 2)
        ratio = q[s] / np.sin(np.pi * t[s] / 2)
        assert np.allclose(ratio, ratio[0]) and abs(ratio[0]) == pytest.approx(1)


def test_gaussian_pulse_tends_to_msk_and_has_stated_bandwidth():
    sps = 64
    wide = md.frequency_pulse("gauss", sps, bt=20.0, length=3)
    msk = np.concatenate([np.zeros(sps), md.frequency_pulse("rec", sps), np.zeros(sps)])
    assert np.mean(np.abs(wide - msk)) < 0.01
    # Dividing out the rectangular bit leaves a filter that is 3 dB down at B.
    bt, g = 0.3, md.frequency_pulse("gauss", sps, bt=0.3, length=9)
    t = (np.arange(g.size) + 0.5) / sps - 4.5
    resp = abs(np.sum(g * np.exp(-2j * np.pi * bt * t))) / g.sum() / np.sinc(bt)
    assert 20 * np.log10(resp) == pytest.approx(-3.0103, abs=0.01)


# --- spectra -----------------------------------------------------------------------------

def test_exact_cpm_spectrum_equals_msk_closed_form():
    f, p = sp.cpm_psd_exact(pulse("msk", 32), 32)
    keep = np.abs(f) < 2
    assert np.trapezoid(p, f) == pytest.approx(1, abs=1e-3)
    assert np.max(np.abs(p[keep] - sp.msk_psd(f[keep]))) < 2e-3


def test_estimated_spectrum_matches_exact_gmsk():
    sps = 8
    g = pulse("g30", sps)
    x = md.cpm_modulate(md.bits_to_bipolar(md.random_bits(60_000, rng_for(6))), g, sps)
    f, p = sp.welch_psd(x, sps, 2048)
    fe, pe = sp.cpm_psd_exact(g, sps)
    main = np.abs(f) < 0.6
    err = 10 * np.log10(p[main] / np.interp(f[main], fe, pe))
    assert np.sqrt(np.mean(err**2)) < 0.35


@pytest.mark.parametrize("bt,fraction,murota,sm328", [
    (0.25, 0.90, 0.57, 0.56), (0.25, 0.99, 0.86, 0.86), (0.5, 0.90, 0.69, 0.69), (0.5, 0.99, 1.04, 1.03),
    (0.3, 0.99, None, 0.91), (0.15, 0.99, None, 0.70), (0.2, 0.99, 0.79, None)])
def test_occupied_bandwidth_against_published_tables(bt, fraction, murota, sm328):
    """Murota & Hirade (1981) Table I and ITU-R SM.328-12 Table 10."""
    f, p = sp.cpm_psd_exact(md.frequency_pulse("gauss", 32, bt=bt, length=6), 32)
    b = sp.occupied_bandwidth(f, p, fraction)
    for ref in (murota, sm328):
        if ref is not None:
            assert b == pytest.approx(ref, abs=0.016)


def test_msk_occupied_bandwidth_supports_murota_not_sm328():
    """Records a disagreement between sources (see discrepancies document)."""
    f = np.linspace(-400, 400, 800_001)
    b = sp.occupied_bandwidth(f, sp.msk_psd(f), 0.99)
    assert b == pytest.approx(1.182, abs=0.002)
    assert abs(b - 1.20) < abs(b - 1.28)


def test_occupied_bandwidth_of_a_flat_band():
    f = np.linspace(-1, 1, 2001)
    assert sp.occupied_bandwidth(f, np.ones(2001), 0.9) == pytest.approx(0.9 * 2.001)
    assert sp.band_power_fraction(f, np.ones(2001), 0, 1) == pytest.approx(1 / 2.001)


def test_spectral_order_of_schemes():
    acpr = {n: sp.adjacent_power_ratio_db(*sp.cpm_psd_exact(pulse(n), 16), 1.5, 1.0) for n in PULSES}
    assert acpr["g30"] < acpr["g50"] < acpr["msk"]


def test_amplifier_regrowth_spares_constant_envelope():
    x = md.cpm_modulate(np.ones(50), pulse("g30"), 16)
    y = md.rapp_amplifier(x, 0.0)
    assert np.allclose(y / x, (y / x)[0])


# --- distance --------------------------------------------------------------------------------

def test_cpm_distance_references():
    assert cpm_min_distance(pulse("msk", 64), 64) == pytest.approx(2.0, abs=1e-9)  # as good as antipodal
    # Murota & Hirade Fig. 6 reading: loss at BT = 0.25 does not exceed 0.7 dB beyond rounding.
    d = cpm_min_distance(md.frequency_pulse("gauss", 32, bt=0.25), 32)
    assert -10 * np.log10(d / 2) == pytest.approx(0.7, abs=0.06)
    ds = [cpm_min_distance(md.frequency_pulse("gauss", 16, bt=b), 16, max_span=4) for b in (0.2, 0.3, 0.5)]
    assert ds == sorted(ds)
    assert all(d2 > 0 for d2, _ in cpm_error_events(pulse("g30"), 16))


@pytest.mark.parametrize("call", [
    lambda: md.psk_constellation(6), lambda: md.qam_constellation(8), lambda: md.bits_to_index([1, 0, 1], 2),
    lambda: md.root_raised_cosine(0, 4, 8), lambda: md.frequency_pulse("gauss", 8),
    lambda: md.frequency_pulse("tri", 8), lambda: md.cpm_phase([0, 1], np.ones(8) / 2, 8),
    lambda: sp.occupied_bandwidth(np.arange(3), np.ones(3), 1.0),
    lambda: sp.cpm_psd_exact(np.full(8, 0.5), 8, h=1.0)])
def test_invalid_inputs(call):
    with pytest.raises(ValueError):
        call()


def occupied_bandwidth_of_sampled_msk(samples_per_symbol, symbols=2**16, segment=4096):
    """Occupied bandwidth times T at 90, 95, 99 and 99.8 %, from a plain periodogram without library code."""
    data = np.random.default_rng(328).choice([-1, 1], symbols)
    start = np.concatenate([[0], np.cumsum(data)[:-1]])
    phase = np.pi / 2 * (start[:, None] + data[:, None] * np.arange(samples_per_symbol) / samples_per_symbol).ravel()
    x = np.exp(1j * phase)
    power = (np.abs(np.fft.fft(x[: x.size // segment * segment].reshape(-1, segment) * np.hanning(segment))) ** 2).mean(0)
    f = np.abs(np.fft.fftfreq(segment, 1 / samples_per_symbol))
    order = np.argsort(f)
    return 2 * np.interp([0.9, 0.95, 0.99, 0.998], np.cumsum(power[order]) / power.sum(), f[order])


def test_sm328_msk_row_is_reproduced_by_undersampling():
    """Four samples per symbol give the MSK row of SM.328-12, Table 10; dense sampling gives the closed form."""
    assert occupied_bandwidth_of_sampled_msk(4) == pytest.approx([0.80, 0.94, 1.28, 2.81], abs=0.03)
    assert occupied_bandwidth_of_sampled_msk(64) == pytest.approx([0.777, 0.911, 1.182, 2.067], abs=0.03)
