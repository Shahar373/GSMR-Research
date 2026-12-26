"""E08: impulse responses, delay spread, coherence bandwidth, equalisation."""

import numpy as np

from rfdsplab import ber_theory as th, channel as ch, detection as det, equalization as eq, fading as f
from rfdsplab.montecarlo import rng_for, run_error_count

from .common import AQUA, BLUE, CAT, INK2, ORANGE, SEQ, VIOLET, YELLOW, errorbars, note


def run(cfg, out):
    seed = cfg["seed"]
    profiles = cfg["profiles"]
    fig, ax = out.figure(1, len(profiles), (10.4, 3.9), sharey=True)
    cols = [BLUE, ORANGE, AQUA, VIOLET]
    for a, p, c in zip(ax, profiles, cols):
        t, pw = np.array(p["delays_us"]), 10 ** (np.array(p["powers_db"]) / 10)
        db = 10 * np.log10(pw / pw.sum())
        mean, rms = ch.delay_statistics(t * 1e-6, pw)
        bc50, bc90 = (ch.coherence_bandwidth(t * 1e-6, pw, q) for q in (0.5, 0.9))
        a.vlines(t, -35, db, color=c, lw=2.2); a.plot(t, db, "o", color=c, mec="white", ms=7)
        a.axvline(mean * 1e6, color=INK2, ls=":", lw=1)
        a.axvspan((mean - rms) * 1e6, (mean + rms) * 1e6, color=INK2, alpha=0.10, lw=0)
        a.set(title=p["name"], xlabel="Excess delay (µs)", ylim=(-35, 2), xlim=(-0.06 * t.max(), t.max() * 1.08))
        a.text(0.97, 0.97, f"rms delay spread {rms*1e6:.2f} µs", transform=a.transAxes, ha="right", va="top", fontsize=8)
        out.results.setdefault("profiles", []).append({"name": p["name"], "mean_delay_s": mean, "rms_delay_s": rms,
                                                       "bc50_hz": bc50, "bc90_hz": bc90, "product_bc50_rms": bc50 * rms})
    ax[0].set_ylabel("Mean tap power (dB of total)")
    out.save(fig, "fig29_impulse_responses", "Terrain sets the delay spread: nearly none in the open, microseconds with distant reflectors",
             "Mean power-delay profiles of four fictional environments. Dotted line: mean excess delay. Shaded band: one rms delay "
             "spread each side. A weak but late echo dominates the rms value.",
             "Invented tap sets with qualitative resemblance to open, cutting, urban and distant-hill situations; not taken from any standard or measurement.",
             "ANALYTICALLY_VERIFIED")

    # --- transfer functions and correlation
    fig, ax = out.figure(1, 2, (10.0, 4.4))
    band = np.linspace(-cfg["span_hz"] / 2, cfg["span_hz"] / 2, 1201)
    for p, c in zip(profiles, cols):
        t, pw = np.array(p["delays_us"]) * 1e-6, 10 ** (np.array(p["powers_db"]) / 10)
        pw = pw / pw.sum()
        g = f.rayleigh_samples(t.size, rng_for(seed, "tf", p["name"])) * np.sqrt(pw)
        if p["direct"]:
            g[0] = np.sqrt(pw[0])
        hf = np.exp(-2j * np.pi * np.outer(band, t)) @ g
        ax[0].plot(band / 1e3, 20 * np.log10(np.abs(hf)), color=c, lw=1.4, label=p["name"])
        df = np.linspace(0, cfg["span_hz"], 800)
        ax[1].plot(df / 1e3, np.abs(ch.frequency_correlation(t, pw, df)), color=c, label=p["name"])
    ax[1].axhline(0.5, color=INK2, lw=0.9, ls=":")
    ax[0].set(title="One realisation of |H(f)|", xlabel="Frequency offset (kHz)", ylabel="Gain (dB)", ylim=(-35, 12))
    ax[1].set(title="Frequency correlation", xlabel="Frequency separation (kHz)", ylabel="|Correlation|", ylim=(0, 1.02))
    ax[0].legend(loc="lower left", ncols=2)
    out.save(fig, "fig30_frequency_selectivity", "Delay spread alone does not fix the coherence bandwidth",
             "Left: one random transfer function per environment. Right: correlation between two frequencies. The hillside profile has the "
             "largest rms delay spread, yet its weak late echo only ripples the correlation: at the 90 % level it is the narrowest, at the "
             "50 % level the urban profile is narrower. State the correlation level with every coherence bandwidth.",
             "Uncorrelated scattering; Rayleigh taps, with a fixed first tap in the open profile.", "ANALYTICALLY_VERIFIED")

    # --- rule of thumb check
    tau = 1e-6
    t, pw = ch.exponential_profile(tau, tau / 200, 14)
    out.results["exponential_profile"] = {"bc50_times_rms": ch.coherence_bandwidth(t, pw, 0.5) * tau, "bc50_theory": float(np.sqrt(3) / (2 * np.pi)),
                                          "bc90_times_rms": ch.coherence_bandwidth(t, pw, 0.9) * tau,
                                          "bc90_theory": float(np.sqrt(1 / 0.81 - 1) / (2 * np.pi))}

    # --- equalisation
    h = np.array(cfg["isi_channel"], float); h = h / np.linalg.norm(h)
    fig, ax = out.figure(1, 2, (10.0, 4.7), width_ratios=[1, 1.3])
    w = np.linspace(-0.5, 0.5, 600)
    n = cfg["equalizer_taps"]
    wt, delay, _ = eq.linear_equalizer(h, n, 10 ** (-cfg["display_ebn0_db"] / 10))
    resp = lambda x: np.exp(-2j * np.pi * np.outer(w, np.arange(len(x)))) @ x
    ax[0].plot(w, 20 * np.log10(np.abs(resp(h))), color=INK2, label="Channel")
    ax[0].plot(w, 20 * np.log10(np.abs(resp(wt))), color=BLUE, label=f"Equaliser, {n} taps")
    ax[0].plot(w, 20 * np.log10(np.abs(resp(np.convolve(h, wt)))), color=ORANGE, ls="--", label="Cascade")
    ax[0].set(title=f"Linear equaliser at {cfg['display_ebn0_db']} dB", xlabel="Frequency × symbol period", ylabel="Gain (dB)", ylim=(-30, 22)); ax[0].legend(loc="lower center")
    g = np.linspace(0, 16, 100)
    ax[1].semilogy(g, th.bpsk_awgn(10 ** (g / 10)), color=INK2, ls=":", label="Matched-filter bound")
    blocks, length = 400, 500

    def batch_for(kind, db):
        nv = 10 ** (-db / 10)
        ww, dl, _ = eq.linear_equalizer(h, n, nv)

        def batch(rng):
            a = 1 - 2 * rng.integers(0, 2, (blocks, length)); a[:, : len(h)] = 1
            r = np.stack([np.convolve(np.concatenate([np.ones(len(h) - 1), row]), h)[len(h) - 1 : len(h) - 1 + length] for row in a])
            r = r + np.sqrt(nv / 2) * (rng.standard_normal(r.shape) + 1j * rng.standard_normal(r.shape))
            if kind == "none":
                dec = np.sign(r.real); d0 = int(np.argmax(np.abs(h)))
                dec, ref = dec[:, 10 + d0 : length - 20 + d0], a[:, 10 : length - 20]
            elif kind == "linear":
                y = np.stack([np.convolve(row, ww)[:length] for row in r]).real
                dec, ref = np.sign(y[:, 40 + dl : length - 20 + dl]), a[:, 40 : length - 20]
            else:
                dec, ref = det.bpsk_isi_mlse(r, h)[:, 10 : length - 20], a[:, 10 : length - 20]
            return np.count_nonzero(dec != ref), ref.size
        return batch

    for kind, lab, c, mk in (("none", "No equaliser", VIOLET, "D"), ("linear", "Linear (minimum mean square error)", BLUE, "o"), ("mlse", "Maximum-likelihood sequence", ORANGE, "s")):
        ests = [run_error_count(batch_for(kind, db), rng_for(seed, "eq", kind, db), min_errors=cfg["min_errors"], max_trials=cfg["max_bits"]) for db in cfg["ebn0_db"]]
        errorbars(ax[1], cfg["ebn0_db"], ests, c, mk, lab)
        yy = np.array([e.rate for e in ests]); ax[1].semilogy(np.array(cfg["ebn0_db"])[yy > 0], yy[yy > 0], color=c, lw=1)
        out.results.setdefault("equalization", {})[kind] = [{"ebn0_db": d, **e.as_dict()} for d, e in zip(cfg["ebn0_db"], ests)]
    ax[1].set(title="Error rate over the same channel", xlabel="Eb/N0 (dB)", ylabel="Bit error rate", ylim=(1e-5, 0.6), xlim=(0, 16)); ax[1].legend(loc="lower left")
    out.save(fig, "fig31_equalization", "Sequence detection recovers most of the loss that linear equalisation cannot",
             "A channel with a spectral null inside the band. A linear equaliser cannot restore the null without amplifying noise; the sequence detector "
             "uses the echo energy instead. This is why narrowband mobile receivers favour trellis equalisers.",
             f"Static symbol-spaced channel {cfg['isi_channel']} (normalised), perfectly known; BPSK; up to {cfg['max_bits']:.0e} bits per point; 95 % bars treat errors as independent.",
             "SIMULATION_VERIFIED")

    # --- channel estimation error
    fig, ax = out.figure(1, 1, (8.0, 4.3))
    lens, taps, nv = cfg["pilot_lengths"], len(h), 10 ** (-cfg["pilot_snr_db"] / 10)
    sim, theo, trials = [], [], cfg["pilot_trials"]
    for L in lens:
        rng = rng_for(seed, "ls", L)
        e = pr = 0.0
        for _ in range(trials):
            q = 1.0 - 2 * rng.integers(0, 2, L)
            while np.linalg.cond(eq.pilot_matrix(q, taps)) > 1e6:
                q = 1.0 - 2 * rng.integers(0, 2, L)
            r = np.convolve(q, h)[:L] + np.sqrt(nv / 2) * (rng.standard_normal(L) + 1j * rng.standard_normal(L))
            e += np.sum(np.abs(eq.ls_channel_estimate(r, q, taps) - h) ** 2); pr += eq.ls_estimate_mse(q, taps, nv)
        sim.append(e / trials); theo.append(pr / trials)
    ideal = [nv * taps / (L - taps + 1) for L in lens]
    ax.loglog(lens, ideal, color=INK2, ls=":", label="White-pilot bound, σ²·taps/N")
    ax.loglog(lens, theo, color=BLUE, label="Theory for the random pilots drawn")
    ax.loglog(lens, sim, "o", color=ORANGE, mec="white", ms=7, label="Simulated")
    ax.set_xticks(lens, [str(x) for x in lens]); ax.minorticks_off()
    ax.set(xlabel="Pilot length (symbols)", ylabel="Total squared estimation error"); ax.legend(loc="upper right")
    out.results["ls_estimation"] = [{"pilots": L, "simulated": s, "theory": t, "bound": b} for L, s, t, b in zip(lens, sim, theo, ideal)]
    out.save(fig, "fig32_channel_estimation", "Longer pilots give a proportionally smaller channel estimation error",
             "Mean squared error of a least-squares channel estimate. Random pilots approach the ideal white-pilot bound only when long, which "
             "is why practical systems use designed sequences.",
             f"{taps}-tap static channel, {cfg['pilot_snr_db']} dB SNR, independent random ±1 pilots for each of {trials} trials. No standard sequence is used.",
             "SIMULATION_VERIFIED")
