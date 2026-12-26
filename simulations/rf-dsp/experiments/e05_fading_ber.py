"""E05: error rates in fading, diversity gain and the Doppler error floor."""

import numpy as np

from rfdsplab import ber_theory as th, diversity as dv, fading as f, mobility as mo
from rfdsplab.montecarlo import rng_for, run_error_count

from .common import AQUA, BLUE, INK2, MARK, ORANGE, SEQ, VIOLET, errorbars, note


def bpsk_batch(gain, ebn0_db, n):
    """gain(rng, n) returns the real effective amplitude after ideal combining."""
    def batch(rng):
        amp = gain(rng, n)
        noise = rng.standard_normal(n) * np.sqrt(0.5 / 10 ** (ebn0_db / 10))
        return np.count_nonzero(amp + noise < 0), n
    return batch


def run(cfg, out):
    seed, n = cfg["seed"], 200_000
    mc = dict(min_errors=cfg["min_errors"], max_trials=cfg["max_bits"])
    g = np.linspace(0, 30, 121)
    lin = 10 ** (g / 10)

    def sweep(ax, name, theory, gain, color, marker, label, dbs):
        ax.semilogy(g, theory(lin), color=color, label=label)
        ests = []
        for db in dbs:
            e = run_error_count(bpsk_batch(gain, db, n), rng_for(seed, name, db), **mc)
            ests.append(e)
            ref = float(theory(10 ** (db / 10)))
            out.results.setdefault(name, []).append({"ebn0_db": db, "theory": ref, "contains_theory": e.contains(ref), **e.as_dict()})
        errorbars(ax, dbs, ests, color, marker)

    fig, ax = out.figure(1, 2, (10.0, 4.8), sharey=True)
    dbs = cfg["ebn0_db"]
    ax[0].semilogy(g, th.bpsk_awgn(lin), color=INK2, ls=":", label="No fading")
    sweep(ax[0], "rayleigh", th.bpsk_rayleigh, lambda r, k: np.abs(f.rayleigh_samples(k, r)), SEQ[0], "o", "Rayleigh", dbs)
    for k_db, c, mk in zip(cfg["rician_k_db"], (SEQ[2], SEQ[4]), ("s", "^")):
        k = 10 ** (k_db / 10)
        lim = [d for d in dbs if th.bpsk_rician(10 ** (d / 10), k) > 3e-5]
        sweep(ax[0], f"rician_{k_db}dB", lambda x, k=k: th.bpsk_rician(x, k),
              lambda r, s, k=k: np.abs(f.rician_samples(s, k, r)), c, mk, f"Rician, K = {k_db} dB", lim)
    ax[0].set(title="Effect of a direct path", xlabel="Mean Eb/N0 (dB)", ylabel="Bit error rate", ylim=(1e-6, 0.5), xlim=(0, 30))
    for nb, c, mk in zip((1, 2, 4), (SEQ[0], SEQ[2], SEQ[4]), ("o", "s", "^")):
        lim = [d for d in dbs if th.bpsk_rayleigh_mrc(10 ** (d / 10), nb) > 3e-5]
        sweep(ax[1], f"mrc_{nb}", lambda x, nb=nb: th.bpsk_rayleigh_mrc(x, nb),
              lambda r, s, nb=nb: np.sqrt(dv.combined_power(f.rayleigh_samples((nb, s), r), "maximal_ratio")),
              c, mk, f"{nb} branch{'es' if nb > 1 else ''}", lim)
    ax[1].set(title="Maximal-ratio diversity in Rayleigh fading", xlabel="Mean Eb/N0 per branch (dB)", xlim=(0, 30))
    for a in ax:
        a.legend(loc="lower left")
    pts = [p for v in out.results.values() for p in v]
    inside = sum(p["contains_theory"] for p in pts)
    out.results["points_inside_95ci"] = f"{inside}/{len(pts)}"
    out.save(fig, "fig16_ber_fading_diversity", "Fading turns an exponential error curve into a straight line; diversity bends it back",
             "Rayleigh fading makes the error rate fall only as 1/SNR. A direct path or independent antenna branches restore "
             "steep curves: the slope equals the number of branches.",
             "Coherent BPSK with perfect channel knowledge, one independent fade per bit, independent equal branches. "
             f"95 % Clopper-Pearson bars; {inside} of {len(pts)} contain theory. Per-branch SNR includes array gain.", "SIMULATION_VERIFIED")

    # --- outage by combining method
    ns = cfg["diversity_samples"]
    x_db = np.linspace(-30, 10, 161)
    fig, ax = out.figure(1, 1, (8.2, 4.5))
    h = f.rayleigh_samples((2, ns), rng_for(seed, "div"))
    methods = [("maximal_ratio", "Maximal ratio", BLUE), ("equal_gain", "Equal gain", AQUA), ("selection", "Selection", ORANGE)]
    emp = lambda p: np.searchsorted(np.sort(p), 10 ** (x_db / 10)) / p.size
    ax.semilogy(x_db, np.maximum(-np.expm1(-(10 ** (x_db / 10))), 1e-9), color=INK2, ls=":", label="Single branch")
    for meth, lab, c in methods:
        ax.semilogy(x_db, np.maximum(emp(dv.combined_power(h, meth)), 1e-9), color=c, label=f"Two branches: {lab.lower()}")
    hc = dv.correlated_rayleigh(ns, cfg["branch_power_correlation"] ** 0.5, rng_for(seed, "corr"))
    ax.semilogy(x_db, np.maximum(emp(dv.combined_power(hc, "maximal_ratio")), 1e-9), color=VIOLET, ls="--",
                label=f"Maximal ratio, envelope correlation ≈ {cfg['branch_power_correlation']:g}")
    ax.set(xlabel="Combined SNR relative to mean SNR of one branch (dB)", ylabel="Probability SNR is below abscissa",
           ylim=(1e-4, 1), xlim=(-30, 10))
    ax.legend(loc="lower right")
    out.results["mrc2_outage_at_-10db"] = {"simulated": float((dv.combined_power(h, "maximal_ratio") < 0.1).mean()),
                                           "theory": float(dv.mrc_outage(0.1, 2))}
    out.save(fig, "fig17_diversity_outage", "Two branches cut deep fades by orders of magnitude, even when partly correlated",
             "Outage probability for three combining rules. The rules differ by only 1-3 dB from each other; having a second "
             "branch at all matters far more. Correlation shifts the curve but keeps its slope.",
             f"Rayleigh branches with equal mean and noise; {ns:,} samples; correlated case uses complex correlation "
             f"{cfg['branch_power_correlation']**0.5:.2f}.", "SIMULATION_VERIFIED")

    # --- error floor due to motion
    speeds = np.array(cfg["speeds_kmh"], float)
    fc = cfg["carrier_hz"]
    fig, ax = out.figure(1, 1, (8.4, 4.8))
    fine = np.linspace(5, 400, 200)
    for rate, c, mk in zip(cfg["symbol_rates_hz"], (SEQ[0], SEQ[2], SEQ[4]), ("o", "s", "^")):
        floor = lambda v: 0.5 * (1 - f.jakes_autocorrelation(1 / rate, mo.max_doppler_hz(v, fc)))
        ax.semilogy(fine, floor(fine), color=c, label=f"{rate/1e3:g} ksym/s")
        pts, ests = [], []
        for v in speeds[speeds > 0]:
            ref = float(floor(v))
            if ref < cfg["min_floor"]:
                continue
            rho = float(f.jakes_autocorrelation(1 / rate, mo.max_doppler_hz(v, fc)))

            def batch(rng, rho=rho):
                h0 = f.rayleigh_samples(n, rng)
                h1 = rho * h0 + np.sqrt(1 - rho**2) * f.rayleigh_samples(n, rng)
                return np.count_nonzero((h1 * np.conj(h0)).real < 0), n
            e = run_error_count(batch, rng_for(seed, "floor", rate, v), **mc)
            pts.append(v); ests.append(e)
            out.results.setdefault("doppler_floor", []).append(
                {"symbol_rate_hz": rate, "speed_kmh": float(v), "theory": ref, "contains_theory": e.contains(ref), **e.as_dict()})
        errorbars(ax, pts, ests, c, mk)
    ax.set(xlabel="Speed (km/h)", ylabel="Irreducible bit error rate", ylim=(1e-7, 0.3), xlim=(0, 410))
    ax.legend(loc="lower right", title="Symbol rate", title_fontsize=8, ncols=3)
    out.save(fig, "fig18_doppler_error_floor", "Movement sets an error floor that power cannot remove; higher symbol rates lower it",
             "Error rate of differential BPSK with no thermal noise at all. The channel rotates between consecutive symbols, "
             "so errors persist at any power. The floor scales as (f_d·T)², which favours short symbols on fast vehicles.",
             f"Flat Rayleigh fading, isotropic scattering, carrier {fc/1e9:g} GHz, fictional symbol rates, infinite SNR, no coding.",
             "SIMULATION_VERIFIED")
