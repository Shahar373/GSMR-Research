"""E03: error rates in white noise and the distance cost of partial response."""

import numpy as np

from rfdsplab import ber_theory as th, detection as det, modulation as m
from rfdsplab.channel import awgn
from rfdsplab.montecarlo import rng_for, run_error_count

from .common import AQUA, BLUE, CAT, GREEN, INK2, MAGENTA, MARK, ORANGE, RED, SEQ, VIOLET, YELLOW, errorbars, note


def linear_batch(kind, ebn0_db, n):
    """Return batch(rng) for a symbol-spaced modulation."""
    if kind == "dqpsk":
        def batch(rng):
            b = m.random_bits(2 * n, rng)
            r = awgn(m.pi4dqpsk_modulate(b), ebn0_db + 10 * np.log10(2), rng)
            return np.count_nonzero(m.pi4dqpsk_demodulate(r) != b), b.size
        return batch
    if kind.endswith("fsk"):
        order = int(kind[:-3])
        k = int(np.log2(order))

        def batch(rng):
            sent = rng.integers(0, order, n)
            tones = np.zeros((n, order), complex)
            tones[np.arange(n), sent] = np.exp(2j * np.pi * rng.random(n))
            got = np.abs(awgn(tones, ebn0_db + 10 * np.log10(k), rng)).argmax(axis=1)
            return np.count_nonzero(m.index_to_bits(got, k) != m.index_to_bits(sent, k)), n * k
        return batch
    points = {"qpsk": m.psk_constellation(4), "8psk": m.psk_constellation(8), "16qam": m.qam_constellation(16)}[kind]
    k = int(np.log2(len(points)))

    def batch(rng):
        b = m.random_bits(k * n, rng)
        r = awgn(m.map_symbols(b, points), ebn0_db + 10 * np.log10(k), rng)
        return np.count_nonzero(m.index_to_bits(m.nearest_symbol(r, points), k) != b), b.size
    return batch


def cpm_batch(pulse, sps, ebn0_db, blocks=200, symbols=400, guard=12):
    def batch(rng):
        a = 1 - 2 * rng.integers(0, 2, (blocks, symbols))
        x = np.stack([m.cpm_modulate(row, pulse, sps) for row in a])
        d = det.cpm_mlse(awgn(x, ebn0_db, rng, sps), pulse, sps)
        inner = slice(guard, symbols - guard)
        return np.count_nonzero(d[:, inner] != a[:, inner]), blocks * (symbols - 2 * guard)
    return batch


def run(cfg, out):
    seed = cfg["seed"]
    mc = dict(min_errors=cfg["min_errors"], max_trials=cfg["max_bits"])
    g = np.linspace(0, 14, 141)
    lin = 10 ** (g / 10)
    schemes = [
        ("qpsk", "BPSK / QPSK, coherent", th.bpsk_awgn(lin), BLUE),
        ("dqpsk", "π/4-DQPSK, differential", th.dqpsk_ber_awgn(lin), ORANGE),
        ("2fsk", "2-FSK, non-coherent", th.mfsk_noncoherent_ber_awgn(lin, 2), AQUA),
        ("4fsk", "4-FSK, non-coherent", th.mfsk_noncoherent_ber_awgn(lin, 4), YELLOW),
        ("16qam", "16-QAM, coherent", th.qam16_ber_awgn(lin), VIOLET),
    ]
    theory_at = {"qpsk": th.bpsk_awgn, "dqpsk": th.dqpsk_ber_awgn,
                 "2fsk": lambda x: th.mfsk_noncoherent_ber_awgn(x, 2),
                 "4fsk": lambda x: th.mfsk_noncoherent_ber_awgn(x, 4), "16qam": th.qam16_ber_awgn}
    fig, ax = out.figure(1, 1, (8.4, 5.2))
    total = inside = 0
    for i, (kind, label, curve, c) in enumerate(schemes):
        ax.semilogy(g, curve, color=c, label=label)
        pts, est = [], []
        for db in cfg["ebn0_db"]:
            if theory_at[kind](10 ** (db / 10)) < cfg["min_theory_ber"]:
                continue
            e = run_error_count(linear_batch(kind, db, 50_000), rng_for(seed, kind, db), **mc)
            pts.append(db); est.append(e)
            ref = float(theory_at[kind](10 ** (db / 10)))
            total += 1; inside += e.contains(ref)
            out.results.setdefault("awgn", {}).setdefault(kind, []).append({"ebn0_db": db, "theory": ref, **e.as_dict()})
        errorbars(ax, pts, est, c, MARK[i])
    out.results["awgn_points_inside_95ci"] = f"{inside}/{total}"
    ax.set(xlabel="Eb/N0 (dB)", ylabel="Bit error rate", ylim=(1e-6, 0.5), xlim=(0, 14))
    ax.legend(loc="lower left", title="Lines: theory   Markers: simulation, 95 % CI", title_fontsize=8, alignment="left")
    out.save(fig, "fig09_ber_awgn", "Simulated error rates follow theory across five modulation families",
             "Bit error rate against Eb/N0. Coherent antipodal signalling is best. At an error rate of 10⁻³, differential "
             "detection of QPSK costs 2.4 dB and 16-QAM pays 3.7 dB for twice the spectral efficiency of QPSK.",
             f"White Gaussian noise, ideal timing and phase, Gray labels, uncoded. Each point runs to {cfg['min_errors']} errors or "
             f"{cfg['max_bits']:.0e} bits; bars are 95 % Clopper-Pearson intervals ({inside} of {total} contain theory).",
             "SIMULATION_VERIFIED")

    # --- CPM: sequence detection
    sps = cfg["cpm_sps"]
    fig, ax = out.figure(1, 2, (9.6, 4.8), width_ratios=[1.25, 1])
    ax[0].semilogy(g, th.bpsk_awgn(lin), color=INK2, ls=":", label="Antipodal limit (BPSK)")
    for i, (name, pulse, c) in enumerate((
            ("MSK", m.frequency_pulse("rec", sps), ORANGE),
            ("GMSK, BT = 0.3", m.frequency_pulse("gauss", sps, bt=0.3, length=4), SEQ[2]),
            ("GMSK, BT = 0.2", m.frequency_pulse("gauss", sps, bt=0.2, length=5), SEQ[4]))):
        ax[0].semilogy(g, np.minimum(th.cpm_union_ber(lin, pulse, sps), 0.5), color=c, label=f"{name}, union bound")
        est = []
        for db in cfg["cpm_ebn0_db"]:
            e = run_error_count(cpm_batch(pulse, sps, db), rng_for(seed, name, db), min_errors=cfg["min_errors"],
                                max_trials=cfg["cpm_max_bits"])
            est.append(e)
            out.results.setdefault("cpm", {}).setdefault(name, []).append(
                {"ebn0_db": db, "union_bound": float(th.cpm_union_ber(10 ** (db / 10), pulse, sps)), **e.as_dict()})
        errorbars(ax[0], cfg["cpm_ebn0_db"], est, c, MARK[i])
    ax[0].set(title="Error rate, ideal sequence detector", xlabel="Eb/N0 (dB)", ylabel="Bit error rate", ylim=(1e-5, 0.3), xlim=(0, 11))
    ax[0].legend(loc="lower left")
    bts = np.array([0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0])
    d2 = [th.cpm_min_distance(m.frequency_pulse("gauss", 16, bt=float(b), length=8 if b < 0.3 else 6), 16, max_span=4) for b in bts]
    loss = 10 * np.log10(2 / np.array(d2))
    out.results["gmsk_distance"] = [{"bt": float(b), "d2_over_2eb": float(d), "loss_db": float(l)} for b, d, l in zip(bts, d2, loss)]
    ax[1].plot(bts, loss, "-o", color=SEQ[2], mec="white")
    for b, l in zip(bts, loss):
        if b in (0.2, 0.25, 0.3, 0.5):
            note(ax[1], b, l, f"{l:.2f} dB", xytext=(7, 4), textcoords="offset points")
    ax[1].set(title="Distance loss relative to MSK", xlabel="BT", ylabel="Asymptotic loss (dB)", ylim=(0, 2.1))
    out.save(fig, "fig10_gmsk_sequence_detection", "Narrower GMSK costs a fraction of a decibel under ideal detection",
             "Left: Viterbi detection of MSK and GMSK against the union bound. Right: loss of minimum distance caused by "
             "Gaussian filtering: 0.49 dB at BT = 0.3 and 0.74 dB at BT = 0.25. Murota & Hirade state about 0.7 dB for the latter.",
             f"Coherent detector with perfect timing and phase and the full trellis; {sps} samples/symbol; independent bits "
             f"without precoding; up to {cfg['cpm_max_bits']:.0e} bits per point. Intervals treat bit errors as independent "
             "and are therefore optimistic.", "SIMULATION_VERIFIED")

    # --- efficiency plane
    fig, ax = out.figure(1, 1, (8.2, 4.8))
    from scipy.optimize import brentq
    need = lambda f: 10 * np.log10(brentq(lambda x: float(f(x)) - 1e-3, 0.5, 200))
    alpha = cfg["rrc_rolloff"]
    pts = [
        ("BPSK, RRC", need(th.bpsk_awgn), 1 / (1 + alpha), "linear"),
        ("QPSK, RRC", need(th.bpsk_awgn), 2 / (1 + alpha), "linear"),
        ("π/4-DQPSK, RRC", need(th.dqpsk_ber_awgn), 2 / (1 + alpha), "linear"),
        ("8-PSK, RRC", need(lambda x: th.mpsk_ser_awgn(3 * x, 8) / 3), 3 / (1 + alpha), "linear"),
        ("16-QAM, RRC", need(th.qam16_ber_awgn), 4 / (1 + alpha), "linear"),
        ("2-FSK, non-coherent", need(lambda x: th.mfsk_noncoherent_ber_awgn(x, 2)), 0.5, "constant"),
        ("4-FSK, non-coherent", need(lambda x: th.mfsk_noncoherent_ber_awgn(x, 4)), 0.5, "constant"),
    ]
    p3 = m.frequency_pulse("gauss", 8, bt=0.3, length=5)
    pts.append(("MSK", need(lambda x: th.cpm_union_ber(x, m.frequency_pulse("rec", 8), 8)), 1 / 1.182, "constant"))
    pts.append(("GMSK, BT = 0.3", need(lambda x: th.cpm_union_ber(x, p3, 8)), 1 / 0.909, "constant"))
    eta = np.geomspace(0.2, 6, 200)
    ax.semilogy(10 * np.log10((2**eta - 1) / eta), eta, color=INK2, ls="--", lw=1.3)
    note(ax, 3.0, 4.6, "Shannon limit")
    for cls, c, mk in (("linear", BLUE, "o"), ("constant", ORANGE, "s")):
        sel = [p for p in pts if p[3] == cls]
        ax.plot([p[1] for p in sel], [p[2] for p in sel], mk, color=c, ms=8, mec="white",
                label="Varying envelope" if cls == "linear" else "Constant envelope")
    for name, x, y, _ in pts:
        ha = "right" if name in ("BPSK, RRC", "QPSK, RRC", "MSK", "4-FSK, non-coherent") else "left"
        note(ax, x, y, name, xytext=(-8 if ha == "right" else 8, -3), textcoords="offset points", ha=ha)
    ax.set(xlabel="Eb/N0 required for bit error rate 10⁻³ (dB)", ylabel="Spectral efficiency (bit/s/Hz)", xlim=(-2, 15), ylim=(0.3, 6))
    ax.set_yticks([0.5, 1, 2, 4], ["0.5", "1", "2", "4"]); ax.minorticks_off()
    ax.legend(loc="lower right")
    out.results["efficiency_plane"] = [{"scheme": n, "ebn0_db_at_1e-3": float(x), "bit_per_s_hz": float(y), "envelope": c} for n, x, y, c in pts]
    out.save(fig, "fig11_efficiency_plane", "GMSK sits between robust FSK and spectrally efficient linear modulation",
             "Power efficiency against spectral efficiency for the modulation families compared. Among constant-envelope "
             "schemes GMSK gives the best combination; linear schemes go further right or up but need a linear amplifier.",
             f"Bandwidth: (1 + {alpha})/Ts for RRC signals, 99 % power for MSK/GMSK, and tone spacing 1/Ts for non-coherent FSK. "
             "These definitions differ, so vertical positions are indicative. MSK/GMSK abscissae use the union bound.",
             "ANALYTICALLY_VERIFIED")
