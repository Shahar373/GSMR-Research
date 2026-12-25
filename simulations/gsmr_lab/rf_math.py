"""Closed-form relations used in docs/02-rf-physical-layer."""
import math

import numpy as np

from . import constants as k


# --- frequency plan -------------------------------------------------------
def arfcn_to_uplink_hz(n):
    """R-GSM/ER-GSM 900 numbering (TS-100910, TS-10293201)."""
    if 0 <= n <= 124:
        return 890e6 + 0.2e6 * n
    if 940 <= n <= 1023:
        return 890e6 + 0.2e6 * (n - 1024)
    raise ValueError(f"ARFCN {n} is outside the 900 MHz ranges modelled here")


def arfcn_to_downlink_hz(n):
    return arfcn_to_uplink_hz(n) + k.DUPLEX


def ecc_downlink_hz(n):
    """GSM-R carrier raster of ECC-DEC-20-02 Annex 1, -7 <= n <= 19."""
    if not -7 <= n <= 19:
        raise ValueError(n)
    return 921e6 + n * 0.2e6


# --- mobility -------------------------------------------------------------
def kmh(v):
    return v / 3.6


def doppler_hz(speed_kmh, freq_hz):
    return kmh(speed_kmh) / k.C * freq_hz


def coherence_time_s(fd):
    """Common engineering form 9/(16*pi*fd): the envelope correlation J0^2 is 0.5 there, the complex one 0.71."""
    return 9 / (16 * math.pi * fd)


def bessel_j0(x, steps=2000):
    """J0 by the midpoint rule on its integral definition (no SciPy needed)."""
    return sum(math.cos(x * math.sin(math.pi * (i + 0.5) / steps)) for i in range(steps)) / steps


def ta_step_m():
    """One-way distance represented by one symbol of timing advance."""
    return k.C * float(k.SYMBOL_PERIOD) / 2


def ta_step_time_s(speed_kmh):
    return ta_step_m() / kmh(speed_kmh)


# --- noise and link budget ------------------------------------------------
def noise_floor_dbm(bandwidth_hz, noise_figure_db=0.0):
    return k.BOLTZMANN_DBM_HZ + 10 * math.log10(bandwidth_hz) + noise_figure_db


def dbm_to_dbuv_per_m(p_dbm, freq_hz):
    """Field strength for power received by a 0 dBi antenna."""
    return p_dbm + 20 * math.log10(freq_hz / 1e6) + 77.2


def q_function(x):
    return 0.5 * math.erfc(x / math.sqrt(2))


def shadow_margin_db(sigma_db, probability):
    """Margin so that P(level > threshold) = probability for log-normal shadowing."""
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if 1 - q_function(mid) < probability:
            lo = mid
        else:
            hi = mid
    return lo * sigma_db


def interval_shortfall(sigma_db, margin_db, decorrelation_m, rng, length_m=100, intervals=40_000):
    """Share of track intervals in which fewer than 95 % of the places reach the threshold.

    Synthetic log-normal shadowing, one value per metre, exponential correlation.
    """
    a = math.exp(-1 / decorrelation_m)
    x = rng.standard_normal(intervals) * sigma_db
    low = np.zeros(intervals, int)
    for _ in range(length_m):
        low += x < -margin_db
        x = a * x + math.sqrt(1 - a * a) * sigma_db * rng.standard_normal(intervals)
    return float(np.mean(low > 0.05 * length_m))


def hata_urban_db(f_mhz, hb, hm, d_km):
    """Hata, medium-small city correction (TR-101362 Annex B.1.1)."""
    lf = math.log10(f_mhz)
    a = (1.1 * lf - 0.7) * hm - (1.56 * lf - 0.8)
    return 69.55 + 26.16 * lf - 13.82 * math.log10(hb) - a + (44.9 - 6.55 * math.log10(hb)) * math.log10(d_km)


def hata_quasi_open_db(f_mhz, hb, hm, d_km):
    """Hata, rural quasi-open (TR-101362 Annex B.1.3)."""
    lf = math.log10(f_mhz)
    return hata_urban_db(f_mhz, hb, hm, d_km) - 4.78 * lf**2 + 18.33 * lf - 35.94


def range_km(max_loss_db, model, *args):
    """Invert a monotonic path-loss model by bisection."""
    lo, hi = 0.01, 200.0
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if model(*args, mid) < max_loss_db:
            lo = mid
        else:
            hi = mid
    return lo


# --- radio link timeout ---------------------------------------------------
def radio_link_failure_time_s(timeout_blocks, decoded=lambda i: False, limit=100_000):
    """Counter S of TS-100911 clause 5.2: -1 per lost, +2 per decoded SACCH block."""
    s = timeout_blocks
    for i in range(limit):
        s = min(timeout_blocks, s + 2) if decoded(i) else s - 1
        if s <= 0:
            return (i + 1) * float(4 * k.MULTIFRAME_26)
    return math.inf


# --- channel variation inside one burst -----------------------------------
def held_estimate_error_db(fd):
    """Mean error power when one mid-burst channel estimate is held for the burst.

    Clarke model: E|h(t)-h(0)|^2 = 2(1 - J0(2 pi fd t)), averaged over the data
    symbols of a normal burst (13 to 71 symbols either side of the centre).
    """
    ts = float(k.SYMBOL_PERIOD)
    e = [2 * (1 - bessel_j0(2 * math.pi * fd * (n + 0.5) * ts, 400)) for n in range(13, 71)]
    return 10 * math.log10(sum(e) / len(e))


# --- ETCS movement authority statistics (SUBSET-093-V4, UIC-O-2475-V4) ------
def ma_violations_per_hour(probability_in_time, ma_interval_s=20):
    """Expected late movement authorities per hour, one authority sent per interval."""
    return (1 - probability_in_time) * 3600 / ma_interval_s


def shortest_cell_m(speed_kmh, disturbance_s=1.5, recovery_s=7.0):
    """Cell length at which handover disturbances leave no clean recovery time (SUBSET-093-V4, 10.6)."""
    return kmh(speed_kmh) * (disturbance_s + recovery_s)
