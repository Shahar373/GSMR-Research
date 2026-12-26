"""Closed-form and single-integral error-rate results. Eb/N0 is linear here."""

from __future__ import annotations

from math import comb

import numpy as np
from scipy.integrate import quad
from scipy.special import erfc, i0e
from scipy.stats import ncx2

from .units import non_negative, positive, positive_int


def qfunc(x):
    return 0.5 * erfc(np.asarray(x, float) / np.sqrt(2))


def _vec(func, x):
    x = non_negative("snr", x)
    return np.vectorize(func, otypes=[float])(x)[()]


# --- AWGN -------------------------------------------------------------------

def bpsk_awgn(ebn0):
    """Coherent BPSK, and per-bit QPSK/OQPSK with Gray labels."""
    return qfunc(np.sqrt(2 * non_negative("ebn0", ebn0)))


def dbpsk_awgn(ebn0):
    return 0.5 * np.exp(-non_negative("ebn0", ebn0))


def mpsk_ser_awgn(esn0, order):
    """Exact M-PSK symbol error rate (Craig form)."""
    m = positive_int("order", order)
    g = np.sin(np.pi / m) ** 2
    top = np.pi * (m - 1) / m
    return _vec(lambda e: quad(lambda th: np.exp(-e * g / np.sin(th) ** 2), 0, top)[0] / np.pi, esn0)


def mqam_ser_awgn(esn0, order):
    """Exact square M-QAM symbol error rate."""
    m = positive_int("order", order)
    p = 2 * (1 - 1 / np.sqrt(m)) * qfunc(np.sqrt(3 * non_negative("esn0", esn0) / (m - 1)))
    return 1 - (1 - p) ** 2


def qam16_ber_awgn(ebn0):
    """Exact Gray 16-QAM bit error rate."""
    a = np.sqrt(0.8 * non_negative("ebn0", ebn0))
    return 0.75 * qfunc(a) + 0.5 * qfunc(3 * a) - 0.25 * qfunc(5 * a)


def dqpsk_ber_awgn(ebn0):
    """Exact Gray DQPSK (and pi/4-DQPSK) with differential detection.

    P = Q1(a, b) - I0(ab) exp(-(a^2+b^2)/2) / 2,
    a, b = sqrt(2 Eb/N0 (1 -/+ 1/sqrt 2)).
    """
    g = positive("ebn0", ebn0)
    a = np.sqrt(2 * g * (1 - np.sqrt(0.5)))
    b = np.sqrt(2 * g * (1 + np.sqrt(0.5)))
    marcum = ncx2.sf(b**2, 2, a**2)
    return marcum - 0.5 * i0e(a * b) * np.exp(a * b - (a**2 + b**2) / 2)


def mfsk_noncoherent_ser_awgn(esn0, order):
    """Exact SER of orthogonal M-FSK with non-coherent detection."""
    m = positive_int("order", order)
    if m < 2:
        raise ValueError("order must be >= 2")
    e = non_negative("esn0", esn0)
    total = 0.0
    for n in range(1, m):
        total = total + (-1) ** (n + 1) * comb(m - 1, n) / (n + 1) * np.exp(-n / (n + 1) * e)
    return total


def mfsk_noncoherent_ber_awgn(ebn0, order):
    k = np.log2(order)
    return order / (2 * (order - 1)) * mfsk_noncoherent_ser_awgn(np.asarray(ebn0, float) * k, order)


# --- fading -----------------------------------------------------------------

def bpsk_rayleigh(mean_ebn0):
    g = non_negative("mean_ebn0", mean_ebn0)
    # Algebraically (1 - sqrt(g/(1+g)))/2, rearranged to keep precision at high SNR.
    s = np.sqrt(g / (1 + g))
    return 0.5 / ((1 + g) * (1 + s))


def dbpsk_rayleigh(mean_ebn0, rho=1.0):
    """DBPSK in Rayleigh fading with symbol-to-symbol gain correlation ``rho``.

    rho = J0(2 pi fd T) for isotropic scatter. The limit for infinite SNR,
    (1 - rho)/2, is the error floor caused by motion.
    """
    g = non_negative("mean_ebn0", mean_ebn0)
    return (1 + g * (1 - np.asarray(rho, float))) / (2 * (1 + g))


def bpsk_rician(mean_ebn0, k_lin):
    k = float(non_negative("k_lin", k_lin))

    def one(g):
        def integrand(th):
            s = np.sin(th) ** 2
            den = (1 + k) * s + g
            return (1 + k) * s / den * np.exp(-k * g / den)
        return quad(integrand, 0, np.pi / 2)[0] / np.pi

    return _vec(one, mean_ebn0)


def bpsk_nakagami(mean_ebn0, m):
    m = float(positive("m", m))
    return _vec(lambda g: quad(lambda th: (1 + g / (m * np.sin(th) ** 2)) ** (-m), 0, np.pi / 2)[0] / np.pi,
                mean_ebn0)


def bpsk_rayleigh_mrc(mean_branch_ebn0, branches):
    """BPSK, L-branch MRC, i.i.d. Rayleigh; argument is SNR per branch."""
    n = positive_int("branches", branches)
    p = bpsk_rayleigh(mean_branch_ebn0)
    return p**n * sum(comb(n - 1 + k, k) * (1 - p) ** k for k in range(n))


def frame_error_rate(ber, n_bits):
    """FER of an uncoded frame with independent bit errors."""
    n = positive_int("n_bits", n_bits)
    return -np.expm1(n * np.log1p(-np.asarray(ber, float)))


# --- CPM distance -----------------------------------------------------------

def cpm_error_events(pulse, sps, h_num=1, h_den=2, max_span=6):
    """Enumerate merging error events of binary CPM under ideal MLSE.

    Returns a list of (d2, weight) with d2 the squared Euclidean distance
    normalised by 2 Eb, so that pairwise error probability is
    Q(sqrt(d2 Eb/N0)); antipodal signalling has d2 = 2. ``weight`` is the
    number of differing bits. One entry per signed difference sequence.
    """
    g = np.asarray(pulse, float)
    length = g.size // sps
    h = h_num / h_den
    q = np.cumsum(g) / sps
    events = []
    for span in range(1, max_span + 1):
        n = (span + length) * sps
        for code in range(3**span):
            digits = [(code // 3**i) % 3 - 1 for i in range(span)]
            if digits[0] == 0 or digits[-1] == 0:
                continue
            total = 2 * sum(digits)
            # Paths merge when the net phase difference pi h total is 0 mod 2 pi.
            if (total * h_num) % (2 * h_den):
                continue
            dphi = np.zeros(n)
            for i, d in enumerate(digits):
                if d:
                    seg = np.full(n - i * sps, 0.5)
                    m = min(seg.size, q.size)
                    seg[:m] = q[:m]
                    dphi[i * sps:] += 2 * d * seg
            d2 = np.sum(1 - np.cos(2 * np.pi * h * dphi)) / sps
            events.append((float(d2), sum(1 for d in digits if d)))
    return sorted(events)


def cpm_min_distance(pulse, sps, h_num=1, h_den=2, max_span=6):
    """Normalised squared free distance over the enumerated events."""
    return cpm_error_events(pulse, sps, h_num, h_den, max_span)[0][0]


def cpm_union_ber(ebn0, pulse, sps, h_num=1, h_den=2, max_span=4):
    """Union bound on MLSE bit error rate for binary CPM."""
    e = non_negative("ebn0", ebn0)
    total = 0.0
    for d2, w in cpm_error_events(pulse, sps, h_num, h_den, max_span):
        total = total + w * 0.5**w * qfunc(np.sqrt(d2 * e))
    return total


def murota_gmsk_ber(ebn0, alpha=0.68):
    """The empirical fit P = Q(sqrt(2 alpha Eb/N0)) of Murota and Hirade.

    alpha=0.68 summarises their *measured* hardware at BT=0.25, and includes
    implementation loss; it is not the ideal-detector figure.
    """
    return qfunc(np.sqrt(2 * alpha * non_negative("ebn0", ebn0)))
