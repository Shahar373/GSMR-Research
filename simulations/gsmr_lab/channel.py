"""Synthetic flat-fading channel (Clarke/Jakes and Rice) with artificial speeds."""
import math

import numpy as np


def rayleigh(fd, fs, n, rng, paths=64):
    """Sum-of-sinusoids Rayleigh process with a Clarke Doppler spectrum."""
    t = np.arange(n) / fs
    theta = (2 * math.pi * np.arange(paths) + rng.uniform(0, 2 * math.pi)) / paths
    phase = rng.uniform(0, 2 * math.pi, paths)
    h = np.zeros(n, complex)
    for th, ph in zip(theta, phase):
        h += np.exp(1j * (2 * math.pi * fd * math.cos(th) * t + ph))
    return h / math.sqrt(paths)


def rice(fd, fs, n, rng, k_factor, los_angle_cos=1.0):
    """Rayleigh plus a line-of-sight ray at fd*cos(angle)."""
    t = np.arange(n) / fs
    los = np.exp(1j * (2 * math.pi * fd * los_angle_cos * t + rng.uniform(0, 2 * math.pi)))
    return math.sqrt(k_factor / (k_factor + 1)) * los + rayleigh(fd, fs, n, rng) / math.sqrt(k_factor + 1)


def level_crossing_rate(env, fs, rho):
    """Downward crossings per second of rho times the RMS level."""
    thr = rho * math.sqrt(np.mean(env**2))
    below = env < thr
    return np.count_nonzero(~below[:-1] & below[1:]) * fs / len(env)


def average_fade_duration(env, fs, rho):
    thr = rho * math.sqrt(np.mean(env**2))
    lcr = level_crossing_rate(env, fs, rho)
    return np.mean(env < thr) / lcr if lcr else math.inf


def clarke_lcr(fd, rho):
    return math.sqrt(2 * math.pi) * fd * rho * math.exp(-(rho**2))


def clarke_afd(fd, rho):
    return (math.exp(rho**2) - 1) / (rho * fd * math.sqrt(2 * math.pi))


def block_frames(kind, blocks):
    """TDMA frame numbers of the bursts of successive blocks on one full-rate channel (TS-100908, clause 7)."""
    b = np.arange(blocks)[:, None]
    if kind == "control":  # four frames in a row
        return 4 * b + np.arange(4)
    if kind == "SACCH":  # one frame in each 26-multiframe, four of them per block
        return 104 * b + 12 + 26 * np.arange(4)
    n = {"speech": 8, "data": 22}[kind]
    traffic = np.array([f for f in range(26 * (blocks // 6 + 3)) if f % 26 not in (12, 25)])
    return traffic[4 * b + np.arange(n)]


def block_loss(fd, frame_s, kinds, blocks, rng, rho=0.316):
    """Toy interleaver study: a burst is 'lost' when its envelope is below rho.

    A block fails when more than a quarter of its bursts are lost. This isolates
    time diversity; it is not a GSM receiver model. Returns failure rates and the burst loss.
    """
    frames = {kind: block_frames(kind, blocks if kind != "SACCH" else blocks // 26) for kind in kinds}
    env = np.abs(rayleigh(fd, 1 / frame_s, max(int(f.max()) for f in frames.values()) + 1, rng, paths=128))
    lost = env < rho
    return {kind: float(np.mean(lost[f].sum(axis=1) > f.shape[1] / 4)) for kind, f in frames.items()}, float(np.mean(lost))
