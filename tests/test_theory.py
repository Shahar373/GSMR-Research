"""Checks of the derived numbers quoted in docs/02-rf-physical-layer."""
import math

import numpy as np
import pytest

from gsmr_lab import channel, coding, constants as k, gmsk, rf_math as r


def test_timing_hierarchy():
    assert k.SLOT * 1000 == pytest.approx(15 / 26)
    assert k.FRAME * 1000 == pytest.approx(60 / 13)
    assert float(k.MULTIFRAME_26) == 0.12
    assert float(k.SUPERFRAME) == 6.12
    assert float(k.HYPERFRAME) == pytest.approx(3 * 3600 + 28 * 60 + 53.76)
    assert k.FN_MAX == 2715647


@pytest.mark.parametrize("name", k.BURSTS)
def test_every_burst_fills_one_slot(name):
    assert sum(k.BURSTS[name].values()) == k.SYMBOLS_PER_SLOT


def test_frequency_plan():
    # UIC band 876-880/921-925: ARFCN 955..973 with a carrier 200 kHz inside each edge
    assert r.arfcn_to_uplink_hz(955) == pytest.approx(876.2e6)
    assert r.arfcn_to_uplink_hz(973) == pytest.approx(879.8e6)
    assert 973 - 955 + 1 == 19
    assert r.arfcn_to_downlink_hz(973) == pytest.approx(924.8e6)
    # ER-GSM starts at ARFCN 940; 974 would sit exactly on the 880 MHz band edge
    assert r.arfcn_to_uplink_hz(940) == pytest.approx(873.2e6)
    assert r.arfcn_to_uplink_hz(974) == pytest.approx(880.0e6)
    assert r.arfcn_to_uplink_hz(124) == pytest.approx(914.8e6)


def test_ecc_raster_matches_arfcn_raster():
    assert r.ecc_downlink_hz(19) == pytest.approx(r.arfcn_to_downlink_hz(973))
    assert r.ecc_downlink_hz(-7) == pytest.approx(919.6e6)


def test_doppler_and_timing_advance():
    fd = r.doppler_hz(500, 925e6)
    assert fd == pytest.approx(428.5, abs=0.1)
    # Doppler is several times the 0.1 ppm accuracy allowed to the MS oscillator
    assert fd / (0.1e-6 * 925e6) == pytest.approx(4.63, abs=0.01)
    assert r.ta_step_m() == pytest.approx(553.5, abs=0.1)
    assert k.TA_MAX * r.ta_step_m() == pytest.approx(34_868, abs=2)
    assert r.ta_step_time_s(500) == pytest.approx(3.98, abs=0.01)


def test_bessel():
    assert r.bessel_j0(0) == 1
    assert r.bessel_j0(2.404825557695773) == pytest.approx(0, abs=1e-9)


def test_noise_and_field_strength():
    assert r.noise_floor_dbm(270_833, 8) + 8 == pytest.approx(-104, abs=0.5)
    for level, field in ((-98, 38.5), (-95, 41.5), (-92, 44.5)):  # EIRENE-SRS 3.2.2-3.2.3
        assert r.dbm_to_dbuv_per_m(level, 922.5e6) == pytest.approx(field, abs=0.05)


def test_hata_reproduces_tr_101362_loss_slope():
    # TR-101362 clause 3.4.1 table: quasi-open 95.7 + 31.8 log d for hb = 100 m, hm = 1.5 m
    loss = r.hata_quasi_open_db(900, 100, 1.5, 1.0)
    assert loss == pytest.approx(95.7, abs=0.3)
    assert r.hata_quasi_open_db(900, 100, 1.5, 10.0) - loss == pytest.approx(31.8, abs=0.05)
    # Annex A.2: 143 dB gives about 30.7 km
    assert r.range_km(143, r.hata_quasi_open_db, 900, 100, 1.5) == pytest.approx(30.7, abs=0.7)


def test_shadow_margin():
    assert r.shadow_margin_db(1, 0.95) == pytest.approx(1.645, abs=1e-3)
    assert r.shadow_margin_db(7, 0.75) == pytest.approx(4.7, abs=0.05)  # rounded to 5 dB in TR-101362


def test_radio_link_counter():
    assert r.radio_link_failure_time_s(4) == pytest.approx(1.92)
    assert r.radio_link_failure_time_s(64) == pytest.approx(30.72)
    assert r.radio_link_failure_time_s(8, lambda i: i % 3 == 0, limit=1000) == math.inf  # 2 lost per 1 decoded balances


def test_gmsk_signal_properties():
    rng = np.random.default_rng(0)
    s = gmsk.modulate(rng.choice([-1.0, 1.0], 500))
    assert np.allclose(np.abs(s), 1)  # constant envelope
    g = gmsk.frequency_pulse()
    assert g.sum() / 16 == pytest.approx(0.5)
    # constant +1 input advances the phase by 90 degrees per symbol (h = 1/2)
    tone = np.unwrap(np.angle(gmsk.modulate(np.ones(40))))
    assert (tone[20 * 16] - tone[19 * 16]) == pytest.approx(math.pi / 2, abs=1e-6)
    # an all-zeros burst precodes to alpha = +1 (after the first symbol): the FCCH tone
    assert (gmsk.differential_precode(np.zeros(10, int))[1:] == 1).all()


def test_gmsk_spectrum_is_inside_the_transmit_mask():
    f, p = gmsk.psd(symbols=100_000)
    ref = gmsk.power_in_band(f, p, 0, 30e3)
    for offset, mask in ((100e3, 0.5), (200e3, -30), (250e3, -33), (400e3, -60)):  # TS-100910 4.2.1
        assert 10 * math.log10(gmsk.power_in_band(f, p, offset, 30e3) / ref) < mask
    assert 235e3 < gmsk.occupied_bandwidth_hz(f, p) < 255e3


def test_minimum_distance():
    assert gmsk.min_distance_squared(bt=10) == pytest.approx(2.0, abs=0.01)  # MSK limit
    assert gmsk.min_distance_squared() == pytest.approx(1.787, abs=0.01)


def test_codes_have_the_specified_dimensions():
    rng = np.random.default_rng(3)
    for enc, n in ((coding.encode_control_block, 184), (coding.encode_tch_fs, 260), (coding.encode_f96, 240), (coding.encode_f48, 120)):
        assert len(enc([int(x) for x in rng.integers(0, 2, n)])) == 456
    assert len(coding.FIRE) == 41


def test_parity_remainder_is_all_ones():
    d = [int(x) for x in np.random.default_rng(5).integers(0, 2, 184)]
    assert coding.poly_mod(d + coding.systematic_parity(d, coding.FIRE), coding.FIRE) == [1] * 40


def test_free_distance():
    assert coding.free_distance(coding.G_HALF) == 7
    assert coding.free_distance(coding.G_THIRD) == 12


@pytest.mark.parametrize("rule", [coding.interleave_block_rect, coding.interleave_block_diag, coding.interleave_data_diag])
def test_interleavers_are_one_to_one(rule):
    assert len({rule(i) for i in range(456)}) == 456


def test_data_interleaver_profile():
    c = coding.bits_per_burst(coding.interleave_data_diag)
    assert len(c) == 22 and c == [6, 12, 18] + [24] * 16 + [18, 12, 6]


def test_sch_frame_number_round_trip():
    # T3 takes the SCH values 1, 11, 21, 31, 41 of the 51-multiframe
    for fn in range(0, k.FN_MAX + 1, 9973):
        t1, t2, t3 = fn // (26 * 51), fn % 26, fn % 51
        assert coding.ta_sync_frame_number(t1, t2, t3) == fn


def test_fading_statistics():
    rng = np.random.default_rng(1)
    fd, fs = 200.0, 32_000.0
    env = np.abs(np.concatenate([channel.rayleigh(fd, fs, 40_000, rng) for _ in range(10)]))
    assert np.mean(env**2) == pytest.approx(1, rel=0.05)
    assert channel.level_crossing_rate(env, fs, 0.3) == pytest.approx(channel.clarke_lcr(fd, 0.3), rel=0.12)


def test_data_block_spans_102_to_106_ms_on_air():
    # traffic frames of the 26-multiframe; frame 12 is SACCH and frame 25 is idle for a full-rate channel
    traffic = [26 * m + f for m in range(4) for f in range(26) if f not in (12, 25)]
    frames = {traffic[b + 21] - traffic[b] for b in range(0, 24, 4)}
    spans = sorted(float(k.FRAME) * 1e3 * n for n in frames)
    assert [round(x) for x in spans] == [102, 106]


def test_etcs_movement_authority_limits():
    # requirement: 99.995 % (SUBSET-093-V4 10.6.1.7); acceptance: 99.9 % (UIC-O-2475-V4 6.4.4.2)
    required, accepted = r.ma_violations_per_hour(0.99995), r.ma_violations_per_hour(0.999)
    assert required == pytest.approx(0.009) and required <= 1e-2
    assert accepted == pytest.approx(0.18) and accepted / 1e-2 == pytest.approx(18)
    assert 54 / (15 * 3600) == pytest.approx(1 - 0.999)  # 54 violations in 15 h of one-second samples
    assert r.shortest_cell_m(350) == pytest.approx(826, abs=1)
