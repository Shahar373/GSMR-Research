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


def frame_error_with_interleaving(fd, spread, frame_s, blocks, rng, erased_limit, rho=0.316):
    """Toy interleaver study: a burst is 'lost' when its envelope is below rho.

    A block fails when more than `erased_limit` of its `spread` bursts are lost.
    This isolates time diversity; it is not a GSM receiver model.
    """
    env = np.abs(rayleigh(fd, 1 / frame_s, blocks * spread, rng, paths=128))
    lost = (env < rho).reshape(blocks, spread).sum(axis=1)
    return float(np.mean(lost > erased_limit)), float(np.mean(env < rho))
