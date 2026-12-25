"""GMSK as defined in TS-100959: BT = 0.3, h = 1/2, differential precoding."""
import math

import numpy as np

from . import constants as k

BT = 0.3
H = 0.5


def frequency_pulse(sps=16, bt=BT, span=5):
    """g(t) = h(t) * rect(t/T), sampled; scaled so that its integral is 1/2."""
    t = (np.arange(span * sps) + 0.5) / sps - span / 2  # symbols

    def phi(x):
        return 0.5 * (1 + np.vectorize(math.erf)(x / math.sqrt(2)))

    s = 2 * math.pi * bt / math.sqrt(math.log(2))  # T/(delta*T), delta from TS-100959
    g = 0.5 * (phi(s * (t + 0.5)) - phi(s * (t - 0.5)))
    return g / (g.sum() / sps) * 0.5


def differential_precode(bits):
    """d'[i] = d[i] xor d[i-1], alpha = 1 - 2 d', with ones assumed before the burst."""
    prev = np.concatenate(([1], bits[:-1]))
    return 1 - 2 * np.bitwise_xor(bits, prev)


def modulate(alpha, sps=16, bt=BT, h=H):
    """Complex baseband for +-1 symbols. Returns unit-envelope samples."""
    g = frequency_pulse(sps, bt)
    x = np.zeros(len(alpha) * sps)
    x[::sps] = alpha
    freq = np.convolve(x, g)
    phase = 2 * math.pi * h * np.cumsum(freq) / sps
    return np.exp(1j * phase)


def psd(sps=16, symbols=400_000, bt=BT, seed=1, seg_symbols=256):
    """Averaged periodogram (Hann, 50 % overlap) of random data. Returns f [Hz], S."""
    rng = np.random.default_rng(seed)
    s = modulate(rng.choice([-1.0, 1.0], symbols), sps, bt)
    n = seg_symbols * sps
    w = np.hanning(n)
    acc = np.zeros(n)
    count = 0
    for i in range(0, len(s) - n, n // 2):
        acc += np.abs(np.fft.fft(s[i : i + n] * w)) ** 2
        count += 1
    f = np.fft.fftfreq(n, 1 / (sps * float(k.SYMBOL_RATE)))
    o = np.argsort(f)
    p = acc[o] / count
    return f[o], p / p.sum()


def occupied_bandwidth_hz(f, p, fraction=0.99):
    centre = np.argsort(np.abs(f), kind="stable")
    c = np.cumsum(p[centre])
    return 2 * abs(f[centre][np.searchsorted(c, fraction)])


def power_in_band(f, p, offset_hz, bandwidth_hz):
    return p[np.abs(f - offset_hz) <= bandwidth_hz / 2].sum()


def min_distance_squared(sps=16, bt=BT, depth=5):
    """Normalised minimum squared Euclidean distance d^2/(2 Eb).

    MSK gives 2. Differences start and end with a non-zero element, so all short
    error events up to `depth` symbols are searched.
    """
    from itertools import product

    g = frequency_pulse(sps, bt)
    best = math.inf
    for n in range(1, depth + 1):
        for gamma in product((-2, 0, 2), repeat=n):
            if gamma[0] != 2 or gamma[-1] == 0:
                continue
            x = np.zeros((n + 6) * sps)
            x[: n * sps : sps] = gamma
            dphi = 2 * math.pi * H * np.cumsum(np.convolve(x, g)[: len(x)]) / sps
            if abs(math.cos(dphi[-1]) - 1) > 1e-3:  # paths must merge modulo 2*pi
                continue
            best = min(best, float(np.sum(1 - np.cos(dphi)) / sps))
    return best
