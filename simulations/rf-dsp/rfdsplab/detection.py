"""Maximum-likelihood sequence detection for generic binary CPM and linear ISI.

These detectors work on synthetic blocks whose timing, phase and channel are
known by construction. No synchronisation or acquisition is implemented.
"""

from __future__ import annotations

from math import gcd

import numpy as np


def cpm_mlse(received, pulse, sps, h_num=1, h_den=2):
    """Viterbi detection of binary CPM.

    ``received`` has shape (blocks, n_symbols*sps). The starting trellis state
    is treated as unknown, so the first and last few decisions of each block
    are unreliable and should be excluded from error counts. Returns bipolar
    decisions of shape (blocks, n_symbols).
    """
    r = np.atleast_2d(received)
    blocks, n_samp = r.shape
    if n_samp % sps:
        raise ValueError("sample count must be a multiple of sps")
    n_sym = n_samp // sps
    length = len(pulse) // sps
    if h_num % 2 == 0 or gcd(h_num, h_den) != 1:
        raise ValueError("h = h_num/h_den must be in lowest terms with odd numerator")
    n_phase = 2 * h_den  # reachable phases are multiples of pi h_num / h_den
    n_mem = 1 << (length - 1)
    q = np.cumsum(pulse) / sps

    # Branch waveform for the tuple (a_n, a_{n-1}, ..., a_{n-L+1}); bit j of the
    # code gives a_{n-j}, with 0 -> +1 and 1 -> -1.
    n_branch = 1 << length
    sym = 1 - 2 * ((np.arange(n_branch)[:, None] >> np.arange(length)) & 1)
    phase = np.zeros((n_branch, sps))
    for j in range(length):
        phase += sym[:, j : j + 1] * q[j * sps : (j + 1) * sps]
    ref = np.exp(-2j * np.pi * h_num / h_den * phase)
    corr = np.einsum("bns,ws->bnw", r.reshape(blocks, n_sym, sps), ref)
    rot = np.exp(-1j * np.pi * h_num / h_den * np.arange(n_phase))

    # State = (phase index p, memory code of a_{n-1}..a_{n-L+1}). Precompute for
    # every next state its two predecessors and the branch joining them.
    pred_state = np.zeros((n_phase * n_mem, 2), int)
    pred_branch = np.zeros((n_phase * n_mem, 2), int)
    pred_phase = np.zeros((n_phase * n_mem, 2), int)
    fill = np.zeros(n_phase * n_mem, int)
    for p in range(n_phase):
        for mem in range(n_mem):
            for bit in (0, 1):
                code = (mem << 1) | bit
                oldest = 1 - 2 * ((code >> (length - 1)) & 1)
                nxt = ((p + oldest) % n_phase) * n_mem + (code & (n_mem - 1))
                k = fill[nxt]
                pred_state[nxt, k], pred_branch[nxt, k], pred_phase[nxt, k] = p * n_mem + mem, code, p
                fill[nxt] += 1

    metric = np.zeros((blocks, n_phase * n_mem))
    choice = np.empty((n_sym, blocks, n_phase * n_mem), dtype=bool)
    for n in range(n_sym):
        gain = (corr[:, n, :][:, pred_branch] * rot[pred_phase]).real
        cand = metric[:, pred_state] + gain
        choice[n] = cand[..., 1] > cand[..., 0]
        metric = np.where(choice[n], cand[..., 1], cand[..., 0])
        metric -= metric.max(axis=1, keepdims=True)

    out = np.empty((blocks, n_sym), int)
    state = metric.argmax(axis=1)
    rows = np.arange(blocks)
    for n in range(n_sym - 1, -1, -1):
        k = choice[n, rows, state].astype(int)
        code = pred_branch[state, k]
        out[:, n] = 1 - 2 * (code & 1)
        state = pred_state[state, k]
    return out


def bpsk_isi_mlse(received, channel):
    """Viterbi detection of +/-1 symbols through a known symbol-spaced FIR.

    ``received`` is (blocks, n_symbols); symbols before the block are assumed
    to be +1. Returns bipolar decisions.
    """
    r = np.atleast_2d(received)
    h = np.asarray(channel)
    mem = len(h) - 1
    blocks, n_sym = r.shape
    n_state = 1 << mem
    codes = np.arange(1 << (mem + 1))
    sym = 1 - 2 * ((codes[:, None] >> np.arange(mem + 1)) & 1)
    expected = sym @ h
    pred = np.array([[(s >> 1) | (b << (mem - 1)) if mem else 0 for b in (0, 1)] for s in range(n_state)])
    branch = np.array([[s | (b << mem) for b in (0, 1)] for s in range(n_state)])
    metric = np.full((blocks, n_state), np.inf)
    metric[:, 0] = 0.0
    choice = np.empty((n_sym, blocks, n_state), bool)
    for n in range(n_sym):
        cand = metric[:, pred] + np.abs(r[:, n, None, None] - expected[branch][None]) ** 2
        choice[n] = cand[..., 1] < cand[..., 0]
        metric = np.where(choice[n], cand[..., 1], cand[..., 0])
    out = np.empty((blocks, n_sym), int)
    state = metric.argmin(axis=1)
    rows = np.arange(blocks)
    for n in range(n_sym - 1, -1, -1):
        out[:, n] = 1 - 2 * (state & 1)
        state = pred[state, choice[n, rows, state].astype(int)]
    return out
