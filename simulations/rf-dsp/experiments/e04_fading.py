"""E04: fading distributions, Doppler processes and fade statistics."""

import numpy as np
from scipy.stats import kstest

from rfdsplab import fading as f, mobility as mo
from rfdsplab.montecarlo import rng_for

from .common import AQUA, BLUE, INK, INK2, ORANGE, SEQ, VIOLET, note


def run(cfg, out):
    seed, n = cfg["seed"], cfg["samples"]
    r = np.linspace(0, 3, 400)

    # --- distributions
    fig, ax = out.figure(1, 3, (10.2, 4.0), sharey=True)
    bins = np.linspace(0, 3, 61)
    h = np.abs(f.rayleigh_samples(n, rng_for(seed, "ray")))
    ax[0].hist(h, bins, density=True, color="#cce3fd", label="Simulated histogram")
    ax[0].plot(r, f.rayleigh_pdf(r), color=BLUE, label="Theory")
    ax[0].set(title="Rayleigh", ylabel="Probability density")
    ks = {"rayleigh": kstest(h, f.rayleigh_cdf)}
    for k_db, c in zip(cfg["rician_k_db"], (SEQ[0], SEQ[2], SEQ[4])):
        k = 10 ** (k_db / 10)
        h = np.abs(f.rician_samples(n, k, rng_for(seed, "rice", k_db)))
        ax[1].hist(h, bins, density=True, histtype="step", color=c, lw=0.8, alpha=0.6)
        ax[1].plot(r, f.rician_pdf(r, k), color=c, label=f"K = {k_db} dB")
        out.results.setdefault("rician_k_estimate_db", {})[str(k_db)] = 10 * np.log10(f.estimate_rician_k(h))
    ax[1].set(title="Rician")
    for m, c in zip(cfg["nakagami_m"], (SEQ[0], SEQ[2], SEQ[4])):
        h = f.nakagami_samples(n, m, rng_for(seed, "nak", m))
        ks[f"nakagami_{m}"] = kstest(h, lambda x, m=m: f.nakagami_cdf(x, m))
        ax[2].hist(h, bins, density=True, histtype="step", color=c, lw=0.8, alpha=0.6)
        ax[2].plot(r[1:], f.nakagami_pdf(r[1:], m), color=c, label=f"m = {m}")
    ax[2].set(title="Nakagami-m")
    for a in ax:
        a.set_xlabel("Envelope r / rms"); a.legend(loc="upper right"); a.set_xlim(0, 3)
    out.results["ks_pvalues"] = {k: float(v.pvalue) for k, v in ks.items()}
    out.save(fig, "fig12_fading_distributions", "A stronger direct path narrows the envelope distribution",
             "Rayleigh fading (no direct path) spreads down to zero. Rising Rician K or Nakagami m concentrates the "
             "envelope near its rms value, so deep fades become rare.",
             f"Unit mean power; {n:,} independent samples per curve; histograms are simulation, lines are closed forms.",
             "SIMULATION_VERIFIED")

    # --- envelopes at different speeds, autocorrelation, Doppler spectrum
    fc, fs = cfg["carrier_hz"], cfg["process_rate_hz"]
    fig, ax = out.figure(2, 1, (8.6, 5.2), sharex=True, sharey=True)
    ns = int(fs * cfg["display_s"])
    for a, v, c in zip(ax, cfg["display_speeds_kmh"], (SEQ[1], SEQ[4])):
        fd = float(mo.max_doppler_hz(v, fc))
        h = f.rayleigh_process(4 * ns, fs, fd, rng_for(seed, "env", v))[:ns]
        a.plot(np.arange(ns) / fs * 1e3, 20 * np.log10(np.abs(h)), color=c, lw=1.3)
        a.set(title=f"{v} km/h, maximum Doppler shift {fd:.0f} Hz", ylabel="Level / rms (dB)", ylim=(-35, 10))
        a.axhline(-10, color=INK2, lw=0.8, ls=":")
    ax[1].set_xlabel("Time (ms)")
    note(ax[0], 165, -14.6, "10 dB below rms")
    out.save(fig, "fig13_fading_envelopes", "Speed compresses the same fading pattern in time",
             "Rayleigh envelopes for a slow and a fast terminal. The depth statistics are identical; only the time scale "
             "changes. Fast movement gives many short fades and slow movement a few long ones.",
             f"Isotropic scattering, classical Doppler spectrum, laboratory carrier {fc/1e9:g} GHz.", "SIMULATION_VERIFIED")

    fd = cfg["statistics_doppler_hz"]
    nlong = cfg["statistics_samples"]
    h = f.rayleigh_process(nlong, fs, fd, rng_for(seed, "acf"), (cfg["statistics_records"],))
    lag = np.arange(0, int(fs * 2.0 / fd))
    spec = np.abs(np.fft.fft(h, axis=1)) ** 2
    acf = np.fft.ifft(spec.mean(0)).real[: lag.size] / nlong
    zx = f.zheng_xiao_process(lag / fs, fd, rng_for(seed, "zx"), 16, cfg["zheng_xiao_trials"])
    acf_zx = np.mean(zx * np.conj(zx[:, :1]), axis=0).real
    theory = f.jakes_autocorrelation(lag / fs, fd)
    out.results["acf_rms_error"] = {"spectral": float(np.sqrt(np.mean((acf - theory) ** 2))),
                                    "zheng_xiao": float(np.sqrt(np.mean((acf_zx - theory) ** 2)))}
    fig, ax = out.figure(1, 2, (9.4, 4.1))
    ax[0].plot(lag / fs * fd, theory, color=INK, lw=1.4, label=r"Theory, $J_0(2\pi f_d\tau)$")
    ax[0].plot((lag / fs * fd)[::4], acf[::4], "o", color=BLUE, ms=4, label="Spectral method")
    ax[0].plot((lag / fs * fd)[2::4], acf_zx[2::4], "^", color=ORANGE, ms=4, label="Sum of 16 sinusoids")
    ax[0].axhline(0.5, color=INK2, lw=0.8, ls=":")
    ax[0].set(title="Time correlation", xlabel=r"Normalised lag, $f_d\tau$", ylabel="Autocorrelation", xlim=(0, 2))
    ax[0].legend(loc="upper right")
    x = np.linspace(-1.3, 1.3, 1301)
    fr = np.fft.fftshift(np.fft.fftfreq(nlong, 1 / fs)) / fd
    ps = np.fft.fftshift(spec.mean(0)) / nlong / fs * fd
    width = max(1, int(0.02 / (fr[1] - fr[0])))
    m = (np.abs(fr) < 1.3)
    k = m.sum() // width * width
    ax[1].plot(fr[m][:k].reshape(-1, width).mean(1), ps[m][:k].reshape(-1, width).mean(1), color=BLUE, lw=1.4, label="Simulated")
    ax[1].plot(x, f.jakes_psd(x, 1.0), color=INK, lw=1.2, ls="--", label="Theory")
    ax[1].set(title="Doppler spectrum", xlabel="Frequency / $f_d$", ylabel="PSD × $f_d$", ylim=(0, 2.6))
    ax[1].legend(loc="upper center")
    out.save(fig, "fig14_doppler_correlation", "Two independent fading generators reproduce the classical statistics",
             "Left: the correlation of the channel gain falls to one half after 0.24/f_d, which defines a coherence time. "
             "Right: isotropic scattering concentrates power near the extreme Doppler shifts.",
             f"{cfg['statistics_records']} records of {nlong:,} samples, f_d = {fd} Hz; sum-of-sinusoids result averaged over "
             f"{cfg['zheng_xiao_trials']:,} trials (Zheng & Xiao 2003).", "SIMULATION_VERIFIED")

    # --- crossing rate and fade duration
    env = np.abs(h)
    rho_db = np.array(cfg["crossing_levels_db"])
    meas = np.array([f.measure_crossings(env, 10 ** (x / 20), fs) for x in rho_db])
    fine = np.linspace(-30, 6, 200)
    rho = 10 ** (fine / 20)
    fig, ax = out.figure(1, 2, (9.2, 4.0))
    ax[0].semilogy(fine, f.level_crossing_rate(rho, 1.0), color=BLUE, label="Theory")
    ax[0].semilogy(rho_db, meas[:, 0] / fd, "o", color=ORANGE, ms=6, mec="white", label="Simulated")
    ax[1].semilogy(fine, f.average_fade_duration(rho, 1.0), color=BLUE, label="Theory")
    ax[1].semilogy(rho_db, meas[:, 1] * fd, "o", color=ORANGE, ms=6, mec="white", label="Simulated")
    ax[0].set(title="Level crossing rate", xlabel="Threshold relative to rms (dB)", ylabel="Crossings per second / $f_d$")
    ax[1].set(title="Average fade duration", xlabel="Threshold relative to rms (dB)", ylabel="Duration × $f_d$")
    ax[0].legend(loc="lower right"); ax[1].legend(loc="upper left")
    ref = 10 ** (rho_db / 20)
    out.results["crossings"] = [
        {"level_db": float(a), "lcr_measured": m0, "lcr_theory": float(f.level_crossing_rate(x, fd)),
         "afd_measured": m1, "afd_theory": float(f.average_fade_duration(x, fd))}
        for a, x, (m0, m1) in zip(rho_db, ref, meas)]
    out.save(fig, "fig15_fade_rate_duration", "Fade rate and fade length follow the Rice formulas",
             "How often the envelope crosses a threshold and how long it stays below it, both normalised by maximum "
             "Doppler shift. These set the interleaver depth and frame length a link needs.",
             f"Rayleigh fading with classical spectrum; {env.size/fs:.0f} s of simulated channel at f_d = {fd} Hz sampled at "
             f"{fs/1e3:g} kHz.", "SIMULATION_VERIFIED")
