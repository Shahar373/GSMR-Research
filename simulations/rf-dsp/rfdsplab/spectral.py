"""Power spectral density, occupied bandwidth and adjacent-channel power."""

from __future__ import annotations

import numpy as np
from scipy.signal import welch

from .units import positive


def welch_psd(x, sample_rate_hz, nperseg=4096):
    """Two-sided, frequency-ordered Welch PSD (Blackman-Harris) in power/Hz.

    The window's side lobes are near -92 dB, so spectra can be read down to
    roughly -80 dB; a Hann window would mask GMSK side lobes.
    """
    x = np.asarray(x)
    f, p = welch(x, fs=float(positive("sample_rate_hz", sample_rate_hz)), window="blackmanharris",
                 nperseg=min(nperseg, len(x)), return_onesided=False, detrend=False)
    return np.fft.fftshift(f), np.fft.fftshift(p)


def msk_psd(ft):
    """Normalised MSK PSD versus f T_b, unit area."""
    x = np.asarray(ft, float)
    den = 1 - 16 * x**2
    near = np.isclose(den, 0, atol=1e-9)
    val = np.empty_like(x)
    val[~near] = np.cos(2 * np.pi * x[~near]) / den[~near]
    val[near] = np.pi / 4
    return 16 / np.pi**2 * val**2


def rect_linear_psd(f_ts):
    """PSD of unshaped (rectangular-pulse) linear modulation versus f T_s."""
    return np.sinc(np.asarray(f_ts, float)) ** 2


def cpm_psd_exact(pulse, sps, h=0.5, n_fft=4096):
    """Exact PSD of binary CPM with equiprobable independent data.

    Uses R(t, t+tau) = prod_i cos(2 pi h [q(t+tau-iT) - q(t-iT)]) averaged over
    one symbol of t, then a transform in tau. For lags beyond the pulse length
    the average decays geometrically with ratio cos(pi h) per symbol, which is
    zero at h=1/2; other indices are handled by extending the lag window.
    Returns (f T, PSD) with unit area.
    """
    g = np.asarray(pulse, float)
    length = g.size // sps
    q = np.concatenate([[0.0], np.cumsum(g) / sps])

    def phase_resp(n):
        return q[np.clip(n, 0, g.size)]

    ratio = abs(np.cos(np.pi * h))
    if ratio > 0.95:
        raise ValueError("modulation index too close to an integer (spectral lines)")
    extra = 0 if ratio < 1e-9 else int(np.ceil(np.log(1e-9) / np.log(ratio)))
    max_lag = (length + 1 + extra) * sps
    lags = np.arange(max_lag + 1)
    t = np.arange(sps)
    r = np.zeros(max_lag + 1)
    for n_lag in lags:
        prod = np.ones(sps)
        for i in range(-length, n_lag // sps + 2):
            prod *= np.cos(2 * np.pi * h * (phase_resp(t + n_lag - i * sps) - phase_resp(t - i * sps)))
        r[n_lag] = prod.mean()
    n_fft = max(n_fft, 2 * (max_lag + 1))
    f = np.fft.fftshift(np.fft.fftfreq(n_fft, 1 / sps))
    full = np.zeros(n_fft)
    full[: max_lag + 1] = r
    full[-max_lag:] = r[1:][::-1]
    return f, np.fft.fftshift(np.fft.fft(full).real) / sps


def occupied_bandwidth(freq, psd, fraction=0.99):
    """Width leaving (1-fraction)/2 of the power beyond each edge (RR No. 1.153)."""
    if not 0 < fraction < 1:
        raise ValueError("fraction must lie in (0, 1)")
    p = np.maximum(np.asarray(psd, float), 0)
    f = np.asarray(freq, float)
    df = f[1] - f[0]
    cum = np.concatenate([[0.0], np.cumsum(p)])
    cum /= cum[-1]
    edges = np.concatenate([f - df / 2, [f[-1] + df / 2]])
    beta = (1 - fraction) / 2
    return float(np.interp(1 - beta, cum, edges) - np.interp(beta, cum, edges))


def band_power_fraction(freq, psd, centre, width):
    """Fraction of total power in an ideal rectangular band."""
    p = np.maximum(np.asarray(psd, float), 0)
    f = np.asarray(freq, float)
    df = f[1] - f[0]
    cum = np.concatenate([[0.0], np.cumsum(p)])
    cum /= cum[-1]
    edges = np.concatenate([f - df / 2, [f[-1] + df / 2]])
    return float(np.interp(centre + width / 2, edges, cum) - np.interp(centre - width / 2, edges, cum))


def adjacent_power_ratio_db(freq, psd, spacing, width):
    """Power leaking into a neighbour's band relative to the wanted band, dB."""
    adj = band_power_fraction(freq, psd, spacing, width)
    main = band_power_fraction(freq, psd, 0.0, width)
    return float(10 * np.log10(max(adj, 1e-30) / main))
