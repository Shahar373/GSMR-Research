"""Small-scale fading: distributions, Doppler processes and their statistics."""

from __future__ import annotations

import numpy as np
from scipy.special import gammainc, gammaln, i0e, j0

from .units import non_negative, positive, positive_int


# --- envelope distributions, all parameterised by mean power omega ----------

def rayleigh_pdf(r, omega=1.0):
    r = non_negative("r", r)
    om = positive("omega", omega)
    return 2 * r / om * np.exp(-(r**2) / om)


def rayleigh_cdf(r, omega=1.0):
    return 1 - np.exp(-(non_negative("r", r) ** 2) / positive("omega", omega))


def rician_pdf(r, k_lin, omega=1.0):
    """Rice PDF with K = specular power / scattered power."""
    r = non_negative("r", r)
    k = non_negative("k_lin", k_lin)
    om = positive("omega", omega)
    z = 2 * r * np.sqrt(k * (k + 1) / om)
    # i0e carries exp(-z); folding it into the exponent avoids overflow.
    return 2 * r * (k + 1) / om * np.exp(-k - (k + 1) * r**2 / om + z) * i0e(z)


def nakagami_pdf(r, m, omega=1.0):
    r = non_negative("r", r)
    m = positive("m", m)
    if np.any(m < 0.5):
        raise ValueError("m must be >= 0.5")
    om = positive("omega", omega)
    with np.errstate(divide="ignore", invalid="ignore"):
        logp = (np.log(2) + m * np.log(m / om) - gammaln(m) + (2 * m - 1) * np.log(r) - m * r**2 / om)
    if np.any(r == 0):
        logp = np.where(r == 0, (np.log(2) + m * np.log(m / om) - gammaln(m)) if m == 0.5 else -np.inf, logp)
    return np.exp(logp)


def nakagami_cdf(r, m, omega=1.0):
    return gammainc(positive("m", m), m * non_negative("r", r) ** 2 / positive("omega", omega))


def rician_k_to_nakagami_m(k_lin):
    """Moment-matching approximation m = (K+1)^2 / (2K+1)."""
    k = non_negative("k_lin", k_lin)
    return (k + 1) ** 2 / (2 * k + 1)


def rayleigh_samples(shape, rng):
    """Unit-mean-power complex Gaussian gains."""
    return (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)) / np.sqrt(2)


def rician_samples(shape, k_lin, rng):
    """Unit-mean-power Rician gains with uniformly random specular phase."""
    k = float(non_negative("k_lin", k_lin))
    los = np.exp(2j * np.pi * rng.random(shape))
    return np.sqrt(k / (k + 1)) * los + np.sqrt(1 / (k + 1)) * rayleigh_samples(shape, rng)


def nakagami_samples(shape, m, rng):
    """Nakagami-m envelopes (real, unit mean power) as the root of a Gamma."""
    if m < 0.5:
        raise ValueError("m must be >= 0.5")
    return np.sqrt(rng.gamma(m, 1.0 / m, shape))


def estimate_rician_k(envelope):
    """Second/fourth-moment K estimator; returns 0 when moments imply K <= 0."""
    p = np.asarray(envelope, dtype=float) ** 2
    m2, m4 = p.mean(), (p**2).mean()
    root = np.sqrt(max(2 * m2**2 - m4, 0.0))
    return float(root / (m2 - root)) if root < m2 else float("inf")


# --- Doppler processes ------------------------------------------------------

def jakes_autocorrelation(tau_s, max_doppler_hz):
    """Complex-gain autocorrelation J0(2 pi fd tau) for isotropic 2-D scatter."""
    return j0(2 * np.pi * non_negative("max_doppler_hz", max_doppler_hz) * np.asarray(tau_s, float))


def jakes_psd(freq_hz, max_doppler_hz):
    """Classical Doppler spectrum with unit area; zero outside +/- fd."""
    f = np.asarray(freq_hz, float)
    fd = float(positive("max_doppler_hz", max_doppler_hz))
    out = np.zeros_like(f)
    m = np.abs(f) < fd
    out[m] = 1 / (np.pi * fd * np.sqrt(1 - (f[m] / fd) ** 2))
    return out


def rayleigh_process(n, sample_rate_hz, max_doppler_hz, rng, shape=()):
    """Rayleigh process with classical spectrum, by frequency-domain shaping.

    Independent complex Gaussians are assigned to DFT bins with variances equal
    to the exact spectral mass of each bin (difference of arcsines), so the
    band-edge singularity is integrated rather than sampled. The output is
    periodic with period ``n``. Time is the last axis.
    """
    n = positive_int("n", n)
    fs = float(positive("sample_rate_hz", sample_rate_hz))
    fd = float(non_negative("max_doppler_hz", max_doppler_hz))
    shape = tuple(np.atleast_1d(shape).astype(int)) if np.size(shape) else ()
    if fd == 0:
        return np.repeat(rayleigh_samples(shape + (1,), rng), n, axis=-1)
    if fd >= fs / 2:
        raise ValueError("max_doppler_hz must be below half the sample rate")
    f = np.fft.fftfreq(n, 1 / fs)
    half = fs / n / 2
    mass = (np.arcsin(np.clip((f + half) / fd, -1, 1)) - np.arcsin(np.clip((f - half) / fd, -1, 1))) / np.pi
    return np.fft.ifft(rayleigh_samples(shape + (n,), rng) * np.sqrt(mass), axis=-1) * n


def zheng_xiao_process(t_s, max_doppler_hz, rng, n_sinusoids=8, trials=1):
    """Sum-of-sinusoids Rayleigh model of Zheng and Xiao (2003), unit power.

    Its ensemble autocorrelation is exact for any number of sinusoids; a single
    trial is not ergodic, so statistics must be averaged over ``trials``.
    Returns shape ``(trials, len(t))``.
    """
    m = positive_int("n_sinusoids", n_sinusoids)
    t = np.asarray(t_s, float)[None, None, :]
    u = lambda *s: rng.uniform(-np.pi, np.pi, s)
    alpha = (2 * np.pi * np.arange(1, m + 1)[None, :] - np.pi + u(trials, 1)) / (4 * m)
    psi, phi = u(trials, m), u(trials, 1, 1)
    arg = np.cos(2 * np.pi * float(max_doppler_hz) * t * np.cos(alpha)[:, :, None] + phi)
    return np.sqrt(2 / m) * np.sum(np.exp(1j * psi)[:, :, None] * arg, axis=1)


def rician_process(n, sample_rate_hz, max_doppler_hz, k_lin, rng, los_angle_rad=0.0, shape=()):
    """Rician process: classical scatter plus one specular line at fd cos(angle)."""
    k = float(non_negative("k_lin", k_lin))
    scatter = rayleigh_process(n, sample_rate_hz, max_doppler_hz, rng, shape)
    t = np.arange(int(n)) / sample_rate_hz
    phase = 2 * np.pi * rng.random(scatter.shape[:-1] + (1,))
    los = np.exp(1j * (2 * np.pi * max_doppler_hz * np.cos(los_angle_rad) * t + phase))
    return np.sqrt(k / (k + 1)) * los + np.sqrt(1 / (k + 1)) * scatter


def level_crossing_rate(rho, max_doppler_hz):
    """Rayleigh LCR, sqrt(2 pi) fd rho exp(-rho^2); rho is level/rms."""
    r = non_negative("rho", rho)
    return np.sqrt(2 * np.pi) * max_doppler_hz * r * np.exp(-(r**2))


def average_fade_duration(rho, max_doppler_hz):
    """Rayleigh AFD, (exp(rho^2) - 1) / (sqrt(2 pi) fd rho)."""
    r = positive("rho", rho)
    return np.expm1(r**2) / (np.sqrt(2 * np.pi) * positive("max_doppler_hz", max_doppler_hz) * r)


def measure_crossings(envelope, threshold, sample_rate_hz):
    """Measured (LCR in 1/s, AFD in s) of an envelope record."""
    below = np.asarray(envelope) < threshold
    ups = np.count_nonzero(below[..., :-1] & ~below[..., 1:])
    total_t = below.size / sample_rate_hz
    lcr = ups / total_t
    afd = (below.sum() / sample_rate_hz / ups) if ups else float("nan")
    return lcr, afd


def rayleigh_outage(margin_db):
    """P(instantaneous power < mean / margin) in Rayleigh fading."""
    return -np.expm1(-(10 ** (-np.asarray(margin_db, float) / 10)))

