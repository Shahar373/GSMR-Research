"""Every worked number printed in docs/rf-dsp is recomputed here.

If a model changes, this file fails and names the document to correct.
"""

import json
import re
from pathlib import Path

import numpy as np
import pytest
from scipy.stats import rice

from rfdsplab import ber_theory as th
from rfdsplab import channel as ch
from rfdsplab import diversity as dv
from rfdsplab import fading as fd
from rfdsplab import linkbudget as lb
from rfdsplab import mobility as mob
from rfdsplab import modulation as md
from rfdsplab import pathloss as pl
from rfdsplab import receiver as rx
from rfdsplab import spectral as sp
from rfdsplab.ber_theory import cpm_min_distance

REPO = Path(__file__).resolve().parents[2]
F = 1e9


def tunnel(f, **kw):
    t = pl.tunnel_attenuation_db_per_m(f, 9, 6, eps_r=5.24, sigma_s_m=0.0462, roughness_m=0.05,
                                       tilt_rad=np.radians(0.3), **kw)
    return [100 * t[k] for k in ("basic", "roughness", "tilt", "total")]


def fade_depth(k_db):
    k = 10 ** (k_db / 10)
    d = rice(np.sqrt(2 * k), scale=np.sqrt(1 / (2 * (k + 1))))
    return 20 * np.log10(d.ppf(0.5) / d.ppf(0.01)), 100 * d.cdf(10**-0.5)


def solve_db(ber_func, target=1e-3):
    g = np.linspace(0, 30, 30001)
    return g[np.argmax(ber_func(10 ** (g / 10)) < target)]


CASES = {
    # 01 modulation
    "GMSK 0.3 bandwidth of 270.833 ksym/s, kHz": (lambda: 270.833 * sp.occupied_bandwidth(
        *sp.cpm_psd_exact(md.frequency_pulse("gauss", 32, bt=0.3), 32)), 246, 1),
    "GMSK 0.25 ideal factor d2/2": (lambda: cpm_min_distance(md.frequency_pulse("gauss", 32, bt=0.25), 32) / 2, 0.84, 0.005),
    "0.84 against 0.68, dB": (lambda: 10 * np.log10(1.6875 / 2 / 0.68), 0.9, 0.05),
    # 02 propagation
    "FSPL 5 km": (lambda: pl.fspl_db(5000, F), 106.4, 0.05),
    "FSPL 100 m at 930 MHz": (lambda: pl.fspl_db(100, 930e6), 71.8, 0.05),
    "FSPL 2 km at 930 MHz": (lambda: pl.fspl_db(2000, 930e6), 97.8, 0.05),
    "viaduct fit, literal": (lambda: pl.log_distance_db(2000, 3.665, 71.83, 1.0), 192.8, 0.05),
    "viaduct fit, 100 m reference": (lambda: pl.log_distance_db(2000, 3.665, 71.83, 100.0), 119.5, 0.05),
    "two-ray 10 km": (lambda: pl.two_ray_db(1e4, F, 30, 4), 118.6, 0.05),
    "two-ray asymptote 10 km": (lambda: pl.two_ray_asymptote_db(1e4, 30, 4), 118.4, 0.05),
    "two-ray break km": (lambda: pl.two_ray_break_m(F, 30, 4) / 1e3, 1.60, 0.005),
    "Hata urban": (lambda: pl.okumura_hata_db(5, 1000, 30, 4), 145.7, 0.05),
    "Hata suburban": (lambda: pl.okumura_hata_db(5, 1000, 30, 4, "suburban"), 135.5, 0.05),
    "Hata open": (lambda: pl.okumura_hata_db(5, 1000, 30, 4, "open"), 116.7, 0.05),
    "RMa 5 km": (lambda: pl.rma_los_db(5000, F, 30, 4), 116.8, 0.05),
    "knife edge": (lambda: pl.knife_edge_loss_db(pl.knife_edge_nu(10, 3500, 500, F)), 15.3, 0.05),
    "F1 mid 4 km": (lambda: pl.fresnel_radius_m(2000, 2000, F), 17.3, 0.05),
    "F1 at 400 MHz": (lambda: pl.fresnel_radius_m(2000, 2000, 4e8), 27.4, 0.05),
    "Rice K=0 dB depth": (lambda: fade_depth(0)[0], 17.6, 0.06),
    "Rice K=4 dB P(-10 dB) %": (lambda: fade_depth(4)[1], 3.5, 0.06),
    "Rice K=7 dB depth": (lambda: fade_depth(7)[0], 9.5, 0.05),
    "Rice K=10 dB P(-10 dB) %": (lambda: fade_depth(10)[1], 0.07, 0.005),
    "Rice K=1.52 dB depth": (lambda: fade_depth(1.52)[0], 16.8, 0.05),
    "tunnel 400 MHz total": (lambda: tunnel(4e8)[3], 1.51, 0.006),
    "tunnel 900 MHz smooth": (lambda: tunnel(9e8)[0], 0.27, 0.006),
    "tunnel 900 MHz total": (lambda: tunnel(9e8)[3], 0.63, 0.006),
    "tunnel 900 MHz vertical smooth": (lambda: tunnel(9e8, polarization="v")[0], 0.60, 0.006),
    "tunnel 2 GHz total": (lambda: tunnel(2e9)[3], 0.84, 0.006),
    "tunnel cut-off MHz": (lambda: pl.rectangular_cutoff_hz(9, 6) / 1e6, 16.7, 0.05),
    "polarization 20 deg": (lambda: pl.polarization_mismatch_db(np.radians(20)), 0.54, 0.005),
    "crossed, X = 10 dB": (lambda: pl.polarization_mismatch_db(np.pi / 2, 10), 10.4, 0.05),
    "film 3 ohm": (lambda: pl.thin_film_loss_db(3), 36.1, 0.05),
    "film 5 ohm": (lambda: pl.thin_film_loss_db(5), 31.7, 0.05),
    "film 10 ohm": (lambda: pl.thin_film_loss_db(10), 25.9, 0.05),
    "carriage plain": (lambda: pl.parallel_paths_loss_db([2, 50], [0.3, 0.7]), 7.2, 0.05),
    "carriage coated": (lambda: pl.parallel_paths_loss_db([27, 50], [0.3, 0.7]), 32.2, 0.05),
    "carriage 1 % slot": (lambda: pl.parallel_paths_loss_db([2, 27, 50], [0.01, 0.29, 0.7]), 21.6, 0.05),
    # 04 mobility
    "Hz per km/h per GHz": (lambda: mob.max_doppler_hz(1, F), 0.926, 0.001),
    "held estimate error dB": (lambda: 10 * np.log10(2 * (1 - fd.jakes_autocorrelation(0.25e-3, mob.max_doppler_hz(300, F)))), -10.3, 0.05),
    "rate 400 km/h 20 m": (lambda: mob.max_doppler_rate(400, F, 20), 2059, 1),
    "rate 400 km/h 5 m": (lambda: mob.max_doppler_rate(400, F, 5) / 1e3, 8.2, 0.05),
    "swing time 250 km/h": (lambda: 2 * 20 * np.tan(np.arcsin(0.9)) / (250 / 3.6), 1.19, 0.006),
    "floor 400 km/h 2.4 ksym/s %": (lambda: 50 * (1 - fd.jakes_autocorrelation(1 / 2400, mob.max_doppler_hz(400, F))), 11.1, 0.05),
    "floor 400 km/h 100 ksym/s": (lambda: (1 - fd.jakes_autocorrelation(1e-5, mob.max_doppler_hz(400, F))) / 2, 6.8e-5, 5e-7),
    "failure over 60 changes %": (lambda: 100 * th.frame_error_rate(1e-3, 60), 5.8, 0.05),
    # 05 receiver
    "noise 100 kHz, 6 dB": (lambda: rx.noise_power_dbm(1e5, 6), -117.98, 0.006),
    "cable first": (lambda: rx.cascade_noise_figure_db([-3, 20, -7, 30], [3, 1.5, 8, 5]), 4.97, 0.006),
    "amplifier first": (lambda: rx.cascade_noise_figure_db([20, -3, -7, 30], [1.5, 3, 8, 5]), 2.42, 0.006),
    "IIP3": (lambda: rx.cascade_iip3_dbm([-3, 20, -7, 30], [100, -5, 10, 5]), -9.9, 0.05),
    "SFDR": (lambda: rx.spurious_free_dynamic_range_db(-9.894, rx.noise_power_dbm(1e5, 4.970)), 72.7, 0.05),
    "SINR": (lambda: rx.sinr_db(-90, -112, [-100], [-80], 30), 9.3, 0.05),
    "FER 456 bits %": (lambda: 100 * th.frame_error_rate(1e-4, 456), 4.5, 0.05),
    "Rayleigh 1e-3": (lambda: solve_db(th.bpsk_rayleigh), 24.0, 0.05),
    "AWGN 1e-3": (lambda: solve_db(th.bpsk_awgn), 6.8, 0.05),
    "phase noise EVM %": (lambda: 100 * rx.evm_from_phase_noise(np.radians(5)), 8.7, 0.05),
    "jitter 100 MHz": (lambda: rx.jitter_snr_db(1e8, 1e-12), 64.0, 0.05),
    "MRC two 10 dB down %": (lambda: 100 * dv.mrc_outage(0.1, 2), 0.47, 0.005),
    "selection two 10 dB down %": (lambda: 100 * dv.selection_outage(0.1, 2), 0.91, 0.005),
    "disc average no margin %": (lambda: 100 * lb.disc_coverage(0, 6, 3), 77.3, 0.05),
    "track average no margin %": (lambda: 100 * lb.track_coverage(0, 6, 3), 85.6, 0.05),
    "disc average 95 % edge": (lambda: 100 * lb.disc_coverage(9.869, 6, 3), 98.6, 0.05),
    "track average 95 % edge": (lambda: 100 * lb.track_coverage(9.869, 6, 3), 99.2, 0.05),
    "CFO loss 0.25": (lambda: rx.cfo_integration_loss_db(0.25, 1), 0.9, 0.05),
    "exponential B50": (lambda: ch.coherence_bandwidth(*ch.exponential_profile(1.0, 0.005, 14)), 0.276, 0.002),
}


@pytest.mark.parametrize("name", CASES)
def test_number(name):
    func, printed, tol = CASES[name]
    assert float(func()) == pytest.approx(printed, abs=tol)


def test_speed_table_matches_results():
    """The ten-speed table in document 04 is the one in the committed result."""
    text = (REPO / "docs/rf-dsp/04-high-speed-mobility.md").read_text()
    table = json.loads((REPO / "simulations/rf-dsp/results/e06_mobility.json").read_text())["results"]["speed_table"]
    assert [int(r["speed_kmh"]) for r in table] == [0, 30, 80, 120, 160, 200, 250, 300, 350, 400]
    for row in table[1:]:
        cells = next([c.strip() for c in line.strip("|").split("|")] for line in text.splitlines()
                     if re.match(rf"\| {row['speed_kmh']:.0f} \| [\d.]+ \| [\d.]+ \| [\d.]+ \| [\d.]+ \|", line))
        want = [row["speed_kmh"], *row["doppler_hz"].values(), row["two_way_uncertainty_hz"], row["coherence_time_50pct_ms"],
                row["fades_per_s_10db"], row["mean_fade_ms_10db"], row["correlation_across_frame"], row["phase_per_frame_deg"]]
        for printed, value in zip(cells, want, strict=True):
            digits = len(printed.partition(".")[2])
            assert float(printed) == pytest.approx(value, abs=0.501 * 10**-digits), (row["speed_kmh"], printed, value)
