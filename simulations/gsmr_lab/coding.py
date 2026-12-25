"""Transmit-side coding facts from TS-100909 (encoders, parity, interleavers).

Only encoders and structural analysis are provided. A receiver chain for GSM
logical channels is deliberately out of scope (ADR-0002).
"""
import heapq

import numpy as np

G_HALF = ((1, 0, 0, 1, 1), (1, 1, 0, 1, 1))  # G0 = 1+D3+D4, G1 = 1+D+D3+D4
G_THIRD = ((1, 1, 0, 1, 1), (1, 0, 1, 0, 1), (1, 1, 1, 1, 1))  # TCH/F4.8


def conv_encode(u, gens):
    u = np.asarray(u, dtype=int)
    out = np.empty((len(u), len(gens)), dtype=int)
    for j, g in enumerate(gens):
        out[:, j] = np.convolve(u, g)[: len(u)] % 2
    return out.reshape(-1)


def poly_mod(bits, gen):
    """Remainder of the bit sequence (MSB first) divided by gen in GF(2)."""
    r = list(bits)
    for i in range(len(r) - len(gen) + 1):
        if r[i]:
            for j, c in enumerate(gen):
                r[i + j] ^= c
    return r[-(len(gen) - 1):]


def systematic_parity(data, gen):
    """Parity p such that data||p divided by gen leaves an all-ones remainder."""
    m = len(gen) - 1
    r = poly_mod(list(data) + [0] * m, gen)
    return [x ^ 1 for x in r]


def poly_mul(a, b):
    return [int(x) % 2 for x in np.convolve(a, b)]


FIRE = poly_mul([1] + [0] * 22 + [1], [1] + [0] * 13 + [1, 0, 0, 1])  # (D23+1)(D17+D3+1)


def encode_control_block(d):
    """184 bits -> 40 Fire parity + 4 tail -> rate 1/2 -> 456 bits (clause 4.1)."""
    assert len(d) == 184
    return conv_encode(list(d) + systematic_parity(d, FIRE) + [0] * 4, G_HALF)


def encode_tch_fs(d):
    """260 speech bits -> 456 coded bits (clause 3.1.2)."""
    assert len(d) == 260
    p = systematic_parity(d[:50], [1, 0, 1, 1])
    u = [0] * 189
    for i in range(91):
        u[i] = d[2 * i]
        u[184 - i] = d[2 * i + 1]
    u[91:94] = p
    return np.concatenate((conv_encode(u, G_HALF), np.asarray(d[182:], dtype=int)))


def encode_f96(d):
    """4 x 60 bits -> 488 -> puncture 32 -> 456 (clause 3.3)."""
    assert len(d) == 240
    c = conv_encode(list(d) + [0] * 4, G_HALF)
    return np.delete(c, [11 + 15 * j for j in range(32)])


def encode_f48(d):
    """2 x 60 bits, zero-stuffed to 152, rate 1/3 -> 456 (clause 3.4)."""
    assert len(d) == 120
    u = []
    for b in range(2):
        for q in range(4):
            u += list(d[60 * b + 15 * q : 60 * b + 15 * q + 15]) + [0] * 4
    return conv_encode(u, G_THIRD)


def interleave_block_rect(k_):
    """SACCH-type rule (clause 4.1.4): (burst, bit) for coded bit k."""
    return k_ % 4, 2 * ((49 * k_) % 57) + ((k_ % 8) // 4)


def interleave_block_diag(k_):
    """TCH/FS-type rule: 8 half-bursts (clause 3.1.3)."""
    return k_ % 8, 2 * ((49 * k_) % 57) + ((k_ % 8) // 4)


def interleave_data_diag(k_):
    """TCH/F9.6 and F4.8 rule (clause 3.3.4)."""
    return (k_ % 19) + (k_ // 114), (k_ % 19) + 19 * (k_ % 6)


def bits_per_burst(rule):
    counts = {}
    for i in range(456):
        b, _ = rule(i)
        counts[b] = counts.get(b, 0) + 1
    return [counts[b] for b in sorted(counts)]


def free_distance(gens):
    """Free distance by Dijkstra over the 16-state trellis."""
    def step(state, bit):
        reg = (bit,) + state
        return reg[:4], sum(sum(a & b for a, b in zip(reg, g)) % 2 for g in gens)

    start, w0 = step((0, 0, 0, 0), 1)
    heap, seen = [(w0, start)], set()
    while heap:
        w, s = heapq.heappop(heap)
        if s == (0, 0, 0, 0):
            return w
        if s in seen:
            continue
        seen.add(s)
        for bit in (0, 1):
            n, dw = step(s, bit)
            heapq.heappush(heap, (w + dw, n))
    raise RuntimeError("trellis never returns to zero")


def ta_sync_frame_number(t1, t2, t3):
    """FN from the SCH counters (TS-100912): FN = 51((T3-T2) mod 26) + T3 + 51*26*T1."""
    return 51 * ((t3 - t2) % 26) + t3 + 51 * 26 * t1
