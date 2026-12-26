"""Channel estimation and equalisation on generic symbol-spaced channels."""

from __future__ import annotations

import numpy as np
from scipy.linalg import toeplitz

from .units import non_negative, positive_int


def pilot_matrix(pilots, taps):
    """Convolution matrix using only outputs that depend entirely on pilots."""
    p = np.asarray(pilots)
    taps = positive_int("taps", taps)
    if p.size < 2 * taps - 1:
        raise ValueError("need at least 2*taps-1 pilots")
    return toeplitz(p[taps - 1:], p[taps - 1:: -1])


def ls_channel_estimate(received, pilots, taps):
    """Least-squares FIR estimate; ``received`` aligns with ``pilots``."""
    a = pilot_matrix(pilots, taps)
    return np.linalg.lstsq(a, np.asarray(received)[taps - 1: len(pilots)], rcond=None)[0]


def ls_estimate_mse(pilots, taps, noise_var):
    """Total expected squared error, noise_var * trace((A^H A)^-1)."""
    a = pilot_matrix(pilots, taps)
    return float(non_negative("noise_var", noise_var) * np.trace(np.linalg.inv(a.conj().T @ a)).real)


def linear_equalizer(channel, n_taps, noise_var=0.0, delay=None):
    """MMSE (or, for noise_var=0, least-squares zero-forcing) FIR equaliser.

    Unit symbol energy is assumed. Returns (taps w, delay, mmse); the estimate
    of symbol s[n-delay] is sum_k w[k] r[n-k].
    """
    h = np.asarray(channel, complex)
    n = positive_int("n_taps", n_taps)
    col = np.concatenate([h, np.zeros(n - 1)])
    conv = toeplitz(col, np.concatenate([[h[0]], np.zeros(n - 1)]))  # combined = conv @ w
    gram = conv.conj().T @ conv + float(non_negative("noise_var", noise_var)) * np.eye(n)
    gram_inv = np.linalg.pinv(gram)
    if delay is None:
        proj = np.einsum("ij,jk,ik->i", conv, gram_inv, conv.conj()).real
        # Prefer the latest numerically tied optimum, independent of BLAS rounding.
        delay = int(np.flatnonzero(proj >= proj.max() - 1e-12)[-1])
    w = gram_inv @ conv[delay].conj()
    mmse = float(1 - (conv[delay] @ w).real)
    return w, delay, mmse


def matched_filter_bound_gain(channel):
    """Energy collected by an ideal receiver, relative to a unit single tap."""
    return float(np.sum(np.abs(np.asarray(channel)) ** 2))
