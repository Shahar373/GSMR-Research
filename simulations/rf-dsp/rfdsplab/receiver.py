"""Receiver noise, linearity, quantisation and gain-control relations."""

from __future__ import annotations

import numpy as np

from .units import K_B, T0, finite, non_negative, positive, positive_int, power_sum_dbm, w_to_dbm


def noise_density_dbm_hz(temp_k=T0):
    return w_to_dbm(K_B * positive("temp_k", temp_k))


def noise_power_dbm(bandwidth_hz, noise_figure_db=0.0, temp_k=T0):
    """kTB plus noise figure. With temp_k != 290 the source is at temp_k and
    the receiver adds (F-1) k 290 B, following the definition of F."""
    b = positive("bandwidth_hz", bandwidth_hz)
    f = 10 ** (non_negative("noise_figure_db", noise_figure_db) / 10)
    return w_to_dbm(K_B * b * (positive("temp_k", temp_k) + (f - 1) * T0))


def cascade_noise_figure_db(gains_db, noise_figures_db):
    """Friis cascade. Stages in signal order; returns overall NF in dB."""
    g = 10 ** (finite("gains_db", gains_db) / 10)
    f = 10 ** (non_negative("noise_figures_db", noise_figures_db) / 10)
    if g.shape != f.shape or g.size == 0:
        raise ValueError("gains and noise figures must be equal-length and non-empty")
    ahead = np.concatenate([[1.0], np.cumprod(g)[:-1]])
    return float(10 * np.log10(f[0] + np.sum((f[1:] - 1) / ahead[1:])))


def cascade_iip3_dbm(gains_db, iip3_dbm):
    """Cascaded IIP3 with intermodulation products adding in amplitude (worst case)."""
    g = 10 ** (finite("gains_db", gains_db) / 10)
    ip = 10 ** (finite("iip3_dbm", iip3_dbm) / 10)
    ahead = np.concatenate([[1.0], np.cumprod(g)[:-1]])
    return float(-10 * np.log10(np.sum(ahead / ip)))


def sensitivity_dbm(bandwidth_hz, noise_figure_db, required_snr_db):
    return noise_power_dbm(bandwidth_hz, noise_figure_db) + required_snr_db


def ebn0_to_snr_db(ebn0_db, bit_rate_hz, bandwidth_hz):
    """SNR = Eb/N0 * Rb/B."""
    return finite("ebn0_db", ebn0_db) + 10 * np.log10(
        positive("bit_rate_hz", bit_rate_hz) / positive("bandwidth_hz", bandwidth_hz))


def ebn0_to_esn0_db(ebn0_db, bits_per_symbol):
    return finite("ebn0_db", ebn0_db) + 10 * np.log10(positive("bits_per_symbol", bits_per_symbol))


def sinr_db(signal_dbm, noise_dbm, co_channel_dbm=(), adjacent_dbm=(), adjacent_rejection_db=0.0):
    """Signal over the power sum of noise and interference.

    Treating interference as noise is accurate for many comparable interferers
    and pessimistic for one constant-envelope interferer.
    """
    parts = [float(noise_dbm)] + [float(v) for v in co_channel_dbm]
    parts += [float(v) - adjacent_rejection_db for v in adjacent_dbm]
    return float(signal_dbm) - power_sum_dbm(parts)


def desensitization_db(noise_dbm, interference_dbm):
    """Rise of the effective noise floor caused by an interferer."""
    return power_sum_dbm([noise_dbm, interference_dbm]) - noise_dbm


def spurious_free_dynamic_range_db(iip3_dbm, noise_dbm):
    """Two-tone SFDR, (2/3)(IIP3 - noise floor)."""
    return 2.0 / 3.0 * (iip3_dbm - noise_dbm)


# --- impairments ------------------------------------------------------------

def sine_sqnr_db(bits):
    """Full-scale sine through an ideal uniform quantiser: 6.02 N + 1.76."""
    return 20 * np.log10(2.0) * positive_int("bits", bits) + 10 * np.log10(1.5)


def jitter_snr_db(freq_hz, rms_jitter_s):
    """Aperture-jitter limit for a sampled sine, -20 log10(2 pi f sigma)."""
    return -20 * np.log10(2 * np.pi * positive("freq_hz", freq_hz) * positive("rms_jitter_s", rms_jitter_s))


def oversampling_gain_db(sample_rate_hz, bandwidth_hz):
    r = positive("sample_rate_hz", sample_rate_hz) / positive("bandwidth_hz", bandwidth_hz)
    if np.any(r < 1):
        raise ValueError("sample rate must be at least the (complex) bandwidth")
    return 10 * np.log10(r)


def cfo_integration_loss_db(offset_hz, integration_s):
    """Coherent-integration loss, -20 log10 |sinc(df T)|."""
    with np.errstate(divide="ignore"):
        return -20 * np.log10(np.abs(np.sinc(finite("offset_hz", offset_hz) * non_negative("integration_s", integration_s))))


def evm_from_phase_noise(sigma_rad):
    """EVM of a unit phasor under Gaussian phase error, sqrt(2(1-exp(-s^2/2)))."""
    s = non_negative("sigma_rad", sigma_rad)
    return np.sqrt(2 * (1 - np.exp(-(s**2) / 2)))


def clock_drift_symbols(ppm, n_symbols):
    return abs(ppm) * 1e-6 * n_symbols


def evm(received, reference):
    """Root-mean-square error vector magnitude after best complex scaling."""
    r, s = np.asarray(received), np.asarray(reference)
    g = np.vdot(s, r) / np.vdot(s, s)
    return float(np.sqrt(np.mean(np.abs(r / g - s) ** 2) / np.mean(np.abs(s) ** 2)))


# --- automatic gain control -------------------------------------------------

def agc_loop(x, step, *, target=1.0, max_gain_db=80.0):
    """First-order logarithmic AGC.

    g_dB[n+1] = g_dB[n] + step (T_dB - |g[n] x[n]|_dB). In the log domain the
    loop is linear and its time constant is -1/ln(1-step) samples whatever the
    input level, which is why logarithmic loops are preferred for fading.
    Returns (output, gain_db).
    """
    if not 0 < step < 1:
        raise ValueError("step must lie in (0, 1)")
    x = np.asarray(x)
    level = 20 * np.log10(np.maximum(np.abs(x), 1e-12))
    want = 20 * np.log10(float(positive("target", target)))
    gain = np.empty(x.size)
    g = 0.0
    for n in range(x.size):
        gain[n] = g
        g = min(max(g + step * (want - level[n] - g), -max_gain_db), max_gain_db)
    return x * 10 ** (gain / 20), gain
