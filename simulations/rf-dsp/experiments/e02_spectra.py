"""E02: spectra, occupied bandwidth, amplifier regrowth, adjacent channel."""

import numpy as np

from rfdsplab import modulation as m, spectral as s
from rfdsplab.montecarlo import rng_for

from .common import AQUA, BLUE, GREEN, INK, INK2, ORANGE, SEQ, VIOLET, note

# Published 99 % bandwidth in units of 1/T.
MUROTA = {0.2: 0.79, 0.25: 0.86, 0.5: 1.04}
SM328 = {0.15: 0.70, 0.25: 0.86, 0.3: 0.91, 0.5: 1.03}


def _db(p):
    return 10 * np.log10(np.maximum(p, 1e-14))


def run(cfg, out):
    sps, seed, n = cfg["sps"], cfg["seed"], cfg["symbols"]
    rng = rng_for(seed, "psd")
    bits = m.random_bits(2 * n, rng)
    a = m.bits_to_bipolar(bits[:n])
    rrc = m.root_raised_cosine(cfg["rrc_rolloff"], sps, 32)
    qpsk = m.shape_linear(m.map_symbols(bits, m.psk_constellation(4)), rrc, sps)
    qpsk /= np.sqrt(np.mean(np.abs(qpsk) ** 2))
    rec = m.frequency_pulse("rec", sps)
    g3 = m.frequency_pulse("gauss", sps, bt=0.3, length=6)
    msk, gmsk = m.cpm_modulate(a, rec, sps), m.cpm_modulate(a, g3, sps)
    ff = np.linspace(0, 3, 1501)

    # --- family comparison against bit rate
    fig, ax = out.figure(1, 1, (8.4, 4.9))
    f, p = s.welch_psd(msk, sps)
    keep = (f >= 0) & (f <= 3)
    ref = s.msk_psd(np.array([0.0]))[0]
    ax.plot(f[keep], _db(p[keep] / ref), color=ORANGE, lw=1, alpha=0.5)
    ax.plot(ff, _db(s.msk_psd(ff) / ref), color=ORANGE, label="MSK")
    for bt, c in ((0.5, SEQ[0]), (0.3, SEQ[2]), (0.2, SEQ[4])):
        fx, px = s.cpm_psd_exact(m.frequency_pulse("gauss", sps, bt=bt, length=8), sps, n_fft=2**14)
        k = (fx >= 0) & (fx <= 3)
        ax.plot(fx[k], _db(px[k] / px.max()), color=c, label=f"GMSK, BT = {bt}")
    # QPSK carries two bits per symbol: f Tb = (f Ts) / 2.
    ax.plot(ff, _db(s.rect_linear_psd(2 * ff)), color=AQUA, lw=1.3, label="QPSK, rectangular pulses")
    ax.set(xlabel="Frequency offset × bit period, f·Tb", ylabel="PSD relative to carrier (dB)", ylim=(-100, 3), xlim=(0, 3))
    ax.legend(loc="upper right")
    out.save(fig, "fig05_spectral_comparison", "Gaussian filtering removes the slow side-lobe decay of MSK and QPSK",
             "At equal bit rate, MSK has a wider main lobe than QPSK but its side lobes fall as f⁻⁴ instead of f⁻². "
             "Gaussian pre-filtering pushes the side lobes far down; the smaller BT, the narrower the skirt.",
             f"Smooth curves are exact (closed form or autocorrelation method); faint trace is a Welch estimate for MSK "
             f"from {n} random symbols, visible down to its window floor.", "ANALYTICALLY_VERIFIED")
    band = np.abs(f) <= 1.5
    welch_err = _db(p[band]) - _db(s.msk_psd(f[band]))
    main = np.abs(f[band]) <= 0.6
    out.results["msk_welch_vs_theory_main_lobe_rms_db"] = float(np.sqrt(np.mean(welch_err[main] ** 2)))

    # --- occupied bandwidth
    bts = np.array(cfg["obw_bt_values"])
    table = {}
    for bt in bts:
        length = 10 if bt < 0.25 else 8
        fx, px = s.cpm_psd_exact(m.frequency_pulse("gauss", 32, bt=float(bt), length=length), 32, n_fft=2**15)
        table[float(bt)] = {str(x): s.occupied_bandwidth(fx, px, x) for x in (0.9, 0.99, 0.999)}
    wide = np.linspace(-200, 200, 4_000_001)
    msk_bw = {str(x): s.occupied_bandwidth(wide, s.msk_psd(wide), x) for x in (0.9, 0.95, 0.99, 0.998, 0.999)}
    out.results["occupied_bandwidth_ft"] = {"gmsk": {str(k): v for k, v in table.items()}, "msk": msk_bw}
    fig, ax = out.figure(1, 1, (8.2, 4.5))
    for frac, c, lab in (("0.9", SEQ[0], "90 %"), ("0.99", SEQ[2], "99 %"), ("0.999", SEQ[4], "99.9 %")):
        y = [table[float(b)][frac] for b in bts]
        ax.plot(bts, y, color=c, label=f"This work, {lab} power")
    ax.plot(list(MUROTA), list(MUROTA.values()), "o", color=ORANGE, ms=8, mec="white", label="Murota & Hirade 1981, 99 %")
    ax.plot(list(SM328), list(SM328.values()), "x", color=INK, ms=7, mew=1.6, label="ITU-R SM.328-12, 99 %")
    ax.axhline(msk_bw["0.99"], color=INK2, ls=":", lw=1.2)
    note(ax, bts[0], msk_bw["0.99"] + 0.02, f"MSK limit, 99 %: {msk_bw['0.99']:.2f}")
    ax.set(xlabel="Gaussian filter bandwidth × symbol period, BT", ylabel="Occupied bandwidth × T", ylim=(0.35, 1.9))
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.98))
    out.save(fig, "fig06_occupied_bandwidth", "Computed GMSK bandwidth agrees with two published tables",
             "Occupied bandwidth against BT for three power fractions. Markers are independent published 99 % values; "
             "the agreement validates both the pulse definition and the spectrum computation.",
             "Exact CPM spectrum, h = 0.5, independent equiprobable data; symmetric power definition of RR No. 1.153.",
             "REFERENCE_VERIFIED")

    # --- amplifier regrowth
    fig, ax = out.figure(1, 2, (9.0, 4.2), sharey=True)
    out.results["regrowth_db"] = {}
    for axis, (name, x, col) in zip(ax, (("QPSK, RRC filtered", qpsk, AQUA), ("GMSK, BT = 0.3", gmsk, SEQ[2]))):
        for bo, ls, c, lw in ((None, "-", col, 3.6), (cfg["amplifier_backoff_db"], "-", ORANGE, 1.3)):
            y = x if bo is None else m.rapp_amplifier(x, bo)
            f, p = s.welch_psd(y, sps, 1024)
            p = p / p.max()
            k = np.abs(f) <= 2.5
            axis.plot(f[k], _db(p[k]), color=c, ls=ls, lw=lw, label="Linear" if bo is None else f"Amplifier, {bo:g} dB back-off")
            sh = (np.abs(f) > 1.0) & (np.abs(f) < 1.4)
            out.results["regrowth_db"].setdefault(name, {})["linear" if bo is None else "amplified"] = float(_db(p[sh].mean()))
        axis.set(title=name, xlabel="Frequency offset × symbol period, f·Ts", ylim=(-95, 5))
        axis.legend(loc="lower center")
    ax[0].set_ylabel("PSD relative to peak (dB)")
    out.save(fig, "fig07_spectral_regrowth", "A saturating amplifier widens filtered QPSK but leaves GMSK unchanged",
             "Compression acts on envelope variations. Filtered QPSK has them, so its shoulders rise; GMSK has none, so "
             "its two traces coincide. This is the main engineering case for constant-envelope modulation.",
             f"Rapp AM/AM model, smoothness 2, no AM/PM, no memory; RRC roll-off {cfg['rrc_rolloff']}; {n} symbols; "
             "Welch estimate with Blackman-Harris window.", "SIMULATION_VERIFIED")

    # --- adjacent-channel ratio
    spacing = np.linspace(0.8, 2.0, 49)
    fig, ax = out.figure(1, 1, (8.2, 4.4))
    curves = {}
    fx, px = wide[np.abs(wide) < 40], s.msk_psd(wide[np.abs(wide) < 40])
    curves["MSK"] = [s.adjacent_power_ratio_db(fx, px, d, 1.0) for d in spacing]
    for bt in (0.5, 0.3, 0.2):
        fx, px = s.cpm_psd_exact(m.frequency_pulse("gauss", 32, bt=bt, length=8), 32, n_fft=2**16)
        curves[f"GMSK, BT = {bt}"] = [s.adjacent_power_ratio_db(fx, px, d, 1.0) for d in spacing]
    for (name, y), c in zip(curves.items(), (ORANGE, SEQ[0], SEQ[2], SEQ[4])):
        ax.plot(spacing, y, color=c, label=name)
    ax.set(xlabel="Carrier spacing × symbol period, Δf·T", ylabel="Adjacent-channel power ratio (dB)", ylim=(-90, 0))
    ax.legend(loc="lower left")
    i15 = int(np.argmin(np.abs(spacing - 1.5)))
    out.results["acpr_at_1p5_db"] = {k: float(v[i15]) for k, v in curves.items()}
    out.save(fig, "fig08_adjacent_channel", "Tighter filtering buys closer channel spacing",
             "Power falling into a neighbouring channel's receive band, against carrier spacing. It quantifies the trade: "
             "a lower BT allows denser channels at the price of intersymbol interference.",
             "Ideal rectangular receive filters of width 1/T, as in Murota & Hirade Fig. 4; ideal transmitters.",
             "ANALYTICALLY_VERIFIED")
