"""E01: pulses, time-domain signals, I/Q and phase trajectories."""

import numpy as np

from rfdsplab import modulation as m
from rfdsplab.montecarlo import rng_for

from .common import AQUA, BLUE, CAT, INK2, ORANGE, SEQ, note


def run(cfg, out):
    sps, seed = cfg["sps"], cfg["seed"]
    rate = cfg["symbol_rate_hz"]
    span = cfg["pulse_span_symbols"]

    # --- frequency and phase pulses
    fig, ax = out.figure(1, 2, (8.6, 3.9))
    for bt, c in zip(cfg["bt_values"], [SEQ[4], SEQ[2], SEQ[0]]):
        g = m.frequency_pulse("gauss", sps, length=span, bt=bt)
        t = (np.arange(g.size) + 0.5) / sps - span / 2
        ax[0].plot(t, g, color=c, label=f"Gaussian, BT = {bt}")
        ax[1].plot(t, np.cumsum(g) / sps, color=c, label=f"Gaussian, BT = {bt}")
    t = np.linspace(-span / 2, span / 2, 2001)
    ax[0].plot(t, np.where(np.abs(t) < 0.5, 0.5, 0), color=ORANGE, ls="--", label="Rectangular (MSK)")
    ax[1].plot(t, np.clip((t + 0.5) / 2, 0, 0.5), color=ORANGE, ls="--", label="Rectangular (MSK)")
    ax[0].set(title="Frequency pulse g(t)", xlabel="Time t / T (symbols)", ylabel="g(t) · T (dimensionless)")
    ax[1].set(title="Phase pulse q(t)", xlabel="Time t / T (symbols)", ylabel="q(t) (cycles per unit h)")
    ax[0].legend(loc="upper right"); ax[1].legend(loc="upper left")
    out.save(fig, "fig01_cpm_pulses", "Gaussian filtering spreads each symbol's frequency pulse over its neighbours",
             "A lower BT product widens the frequency pulse beyond one symbol. Its area stays 1/2, so each "
             "symbol still contributes the same total phase, but the contribution is spread over several "
             "symbols. This is controlled intersymbol interference (partial response).",
             "Generic CPM pulses; Gaussian pulse truncated to "
             f"{span} symbols and renormalised to area 1/2; no noise.", "ANALYTICALLY_VERIFIED")

    # --- time domain
    n = cfg["display_symbols"]
    a = m.bits_to_bipolar(m.random_bits(n, rng_for(seed, "time")))
    bt = cfg["bt_values"][1]
    lg = 4
    gm = m.frequency_pulse("gauss", sps, length=lg, bt=bt)
    rec = m.frequency_pulse("rec", sps)
    msk, gmsk = m.cpm_modulate(a, rec, sps), m.cpm_modulate(a, gm, sps)
    fs = rate * sps
    t_us = np.arange(msk.size) / fs * 1e6
    shift = (lg - 1) / 2 / rate * 1e6  # remove the Gaussian pulse's bulk delay for comparison
    fig, ax = out.figure(3, 1, (8.6, 6.4), sharex=True)
    ax[0].plot(t_us, msk.real, color=ORANGE, label="MSK")
    ax[0].plot(t_us - shift, gmsk.real, color=BLUE, label=f"GMSK, BT = {bt}")
    ax[1].plot(t_us, msk.imag, color=ORANGE)
    ax[1].plot(t_us - shift, gmsk.imag, color=BLUE)
    ax[2].plot(t_us[1:], m.instantaneous_frequency(msk, fs) / 1e3, color=ORANGE)
    ax[2].plot(t_us[1:] - shift, m.instantaneous_frequency(gmsk, fs) / 1e3, color=BLUE)
    ax[0].set(title="In-phase component", ylabel="I (normalised)", xlim=(0, (n - lg) / rate * 1e6))
    ax[1].set(title="Quadrature component", ylabel="Q (normalised)")
    ax[2].set(title="Instantaneous frequency", ylabel="Deviation (kHz)", xlabel="Time (µs)")
    ax[0].legend(loc="lower right", bbox_to_anchor=(1.0, 0.98), ncols=2)
    out.save(fig, "fig02_time_domain", "MSK switches frequency abruptly; GMSK glides between the same limits",
             "The I and Q waveforms are smooth in both cases because phase is continuous. The instantaneous "
             "frequency shows the difference: MSK jumps between +R/4 and -R/4, while GMSK moves gradually and "
             "often does not reach the limit for alternating data.",
             f"Random bits; fictional rate {rate/1e3:g} ksym/s; {sps} samples/symbol; GMSK trace advanced by its "
             "pulse delay; no noise.", "SIMULATION_VERIFIED")
    dev = m.instantaneous_frequency(msk, fs)
    out.results["msk_peak_deviation_hz"] = float(np.abs(dev).max())
    out.results["msk_expected_deviation_hz"] = rate / 4

    # --- I/Q trajectories
    ns = cfg["iq_symbols"]
    bits = m.random_bits(2 * ns, rng_for(seed, "iq"))
    rrc = m.root_raised_cosine(cfg["rrc_rolloff"], sps, 12)
    trim = slice(12 * sps, -12 * sps)
    qpsk = m.shape_linear(m.map_symbols(bits, m.psk_constellation(4)), rrc, sps)[trim]
    dq = m.shape_linear(m.pi4dqpsk_modulate(bits), rrc, sps)[trim]
    b = m.bits_to_bipolar(bits[:ns])
    waves = [("QPSK, RRC", qpsk), ("π/4-DQPSK, RRC", dq), ("MSK", m.cpm_modulate(b, rec, sps)),
             (f"GMSK, BT = {bt}", m.cpm_modulate(b, gm, sps)[lg * sps:])]
    fig, ax = out.figure(1, 4, (10.4, 3.5), sharey=True)
    out.results["papr_db"] = {}
    for axis, (name, x) in zip(ax, waves):
        x = x / np.sqrt(np.mean(np.abs(x) ** 2))
        papr = m.papr_db(x)
        out.results["papr_db"][name] = papr
        out.results.setdefault("min_envelope", {})[name] = float(np.abs(x).min())
        axis.plot(x.real, x.imag, color=BLUE, lw=0.5, alpha=0.55, rasterized=True)
        axis.set(title=name, xlabel="I (normalised)", aspect="equal", xlim=(-2, 2), ylim=(-2, 2))
        axis.text(0.5, 0.02, f"PAPR {abs(papr):.2f} dB", transform=axis.transAxes, ha="center", fontsize=8.5)
    ax[0].set_ylabel("Q (normalised)")
    out.save(fig, "fig03_iq_trajectories", "Only the continuous-phase signals stay on a circle",
             "Filtered QPSK passes through the origin, π/4-DQPSK avoids it but still varies, and MSK/GMSK keep "
             "constant magnitude. A constant envelope lets a transmitter use a saturated power amplifier.",
             f"{ns} random symbols; RRC roll-off {cfg['rrc_rolloff']}, transmit filter only; each trace scaled to "
             "unit mean power; PAPR is the observed value for this record.", "SIMULATION_VERIFIED")

    # --- phase trajectories
    k = cfg["phase_symbols"]
    fig, ax = out.figure(1, 2, (8.6, 4.2))
    codes = (np.arange(2**k)[:, None] >> np.arange(k)) & 1
    t = np.arange(k * sps + 1) / sps
    for code in codes:
        ph = np.concatenate([[0], m.cpm_phase(1 - 2 * code, rec, sps)])
        ax[0].plot(t, ph / np.pi, color="#c9c9c9", lw=0.8)
    hi = 1 - 2 * np.array(([0, 0, 1, 0, 1, 1, 1, 0] * 4)[:k])
    ax[0].plot(t, np.concatenate([[0], m.cpm_phase(hi, rec, sps)]) / np.pi, color=ORANGE, lw=2.4, label="One data sequence")
    ax[0].legend(loc="upper left")
    ax[0].set(title="MSK phase tree", xlabel="Time t / T (symbols)", ylabel="Excess phase (units of π rad)")
    seq = m.bits_to_bipolar(m.random_bits(16, rng_for(seed, "phase")))
    tt = np.arange(16 * sps) / sps
    ax[1].plot(tt, m.cpm_phase(seq, rec, sps) / np.pi, color=ORANGE, label="MSK")
    for b_t, c in zip(cfg["bt_values"], [SEQ[4], SEQ[2], SEQ[0]]):
        p = m.cpm_phase(seq, m.frequency_pulse("gauss", sps, length=span, bt=b_t), sps) / np.pi
        ax[1].plot(tt - (span - 1) / 2, p, color=c, label=f"GMSK, BT = {b_t}")
    ax[1].set(title="Same data, increasing filtering", xlabel="Time t / T (symbols)", xlim=(0, 16 - span / 2),
              ylabel="Excess phase (units of π rad)")
    ax[1].legend()
    out.save(fig, "fig04_phase_trajectories", "Phase is continuous in every case; filtering rounds the corners",
             "Left: every MSK path moves by exactly ±π/2 per symbol, giving straight segments with corners. Right: "
             "Gaussian filtering removes the corners, which lowers side lobes, but the trajectory no longer reaches "
             "the ±π/2 grid when the data alternate.",
             "h = 0.5; random or enumerated data; traces aligned by removing filter delay; no noise.",
             "ANALYTICALLY_VERIFIED")
