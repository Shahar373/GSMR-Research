"""E10: link budgets, coverage probability and Monte Carlo convergence."""

from dataclasses import replace

import numpy as np

from rfdsplab import linkbudget as lb, pathloss as p, receiver as rx
from rfdsplab.montecarlo import clopper_pearson_interval, rng_for

from .common import AQUA, BLUE, INK, INK2, ORANGE, SEQ, VIOLET, note


def run(cfg, out):
    seed, fc = cfg["seed"], cfg["carrier_hz"]
    base = lb.LinkBudget(**cfg["base"])
    d = cfg["distance_m"]
    loss = float(p.rma_los_db(d, fc, cfg["h_base_m"], cfg["h_mobile_m"]))
    scen = []
    for s in cfg["scenarios"]:
        scen.append((s["name"], replace(base, path_loss_db=loss, **s["changes"])))

    # --- waterfall for the first scenario
    b0 = scen[0][1]
    items = [(n, v) for n, v in b0.items() if abs(v) > 0]
    fig, ax = out.figure(1, 1, (9.0, 5.0))
    run_, y = 0.0, 0
    for i, (n, v) in enumerate(items):
        ax.barh(i, v, left=run_, height=0.62, color=BLUE if v > 0 else ORANGE)
        ax.text(max(run_, run_ + v) + 2, i, f"{v:+.1f}", va="center", fontsize=8, color=INK)
        run_ += v
        ax.plot([run_, run_], [i + 0.31, i + 0.69], color=INK2, lw=0.8)
    ax.barh(len(items), run_, height=0.62, color=INK2)
    ax.text(max(run_, 0) + 2, len(items), f"{run_:+.1f}", va="center", fontsize=8, fontweight="bold", color=INK)
    ax.set_yticks(range(len(items) + 1), [n for n, _ in items] + ["Residual margin"]); ax.invert_yaxis(); ax.grid(axis="y", visible=False)
    ax.set(xlabel="Running total (dB, referred to 0 dBm)", xlim=(-76, 78))
    ax.plot([], [], "s", color=BLUE, label="Adds to margin"); ax.plot([], [], "s", color=ORANGE, label="Subtracts"); ax.legend(loc="lower right")
    out.save(fig, "fig37_link_budget_waterfall", "Itemised budget: 51 dB of signal-to-noise ratio shrinks to 8 dB of margin",
             "Every contribution in signal order for one fictional link. The bar at the foot is what remains after the required SNR and all "
             "planned margins.",
             f"Fictional parameters throughout; path loss from the 3GPP rural-macro formula at {d/1e3:g} km and {fc/1e9:g} GHz; "
             f"{b0.bandwidth_hz/1e3:g} kHz noise bandwidth, {b0.noise_figure_db:g} dB noise figure.", "ANALYTICALLY_VERIFIED")

    # --- comparison
    fig, ax = out.figure(1, 1, (8.8, 4.2))
    for i, (n, b) in enumerate(scen):
        ax.barh(i, b.residual_db, height=0.58, color=BLUE if b.residual_db >= 0 else ORANGE)
        ax.text(b.residual_db + (0.6 if b.residual_db >= 0 else -0.6), i, f"{b.residual_db:+.1f} dB", va="center",
                ha="left" if b.residual_db >= 0 else "right", fontsize=8.5)
        out.results.setdefault("budgets", []).append({"scenario": n, "path_loss_db": loss, "rx_power_dbm": b.rx_power_dbm, "noise_dbm": b.noise_dbm,
            "snr_db": b.snr_db, "residual_db": b.residual_db, "max_path_loss_db": b.max_path_loss_db})
    r = [b.residual_db for _, b in scen]
    ax.set_yticks(range(len(scen)), [n for n, _ in scen]); ax.invert_yaxis(); ax.axvline(0, color=INK, lw=1); ax.grid(axis="y", visible=False)
    ax.set(xlabel="Residual margin (dB)", xlim=(min(r) - 7, max(r) + 7))
    out.save(fig, "fig38_link_budget_comparison", "Penetration loss and fading margin outweigh a 3 dB power increase",
             "Residual margin of five variants of the same link. The second receive branch and the carriage body each shift the "
             "margin by more than the 3 dB transmit power increase shown.",
             "Fictional values. Penetration losses are illustrative points inside the 3-28 dB range reported for British rolling stock; diversity is "
             "represented as a reduced fading margin.", "NOT_VALIDATED")

    # --- coverage probability vs margin
    sig, n = cfg["shadow_sigma_db"], cfg["exponent"]
    mg = np.linspace(0, 20, 81)
    fig, ax = out.figure(1, 1, (8.2, 4.5))
    ax.plot(mg, 100 * lb.edge_probability(mg, sig), color=ORANGE, label="At the far edge")
    ax.plot(mg, [100 * lb.disc_coverage(x, sig, n) for x in mg], color=INK2, ls="--", label="Average over a disc")
    ax.plot(mg, [100 * lb.track_coverage(x, sig, n) for x in mg], color=BLUE, label="Average along a straight track")
    rng = rng_for(seed, "cover"); trials = cfg["coverage_trials"]
    sim = []
    for x in (0, 4, 8, 12):
        pos = rng.uniform(0.02, 1, trials)
        ok = np.count_nonzero(x - 10 * n * np.log10(pos) + sig * rng.standard_normal(trials) > 0)
        lo, hi = clopper_pearson_interval(ok, trials)
        sim.append(ok / trials)
        out.results.setdefault("track_coverage", []).append({"margin_db": x, "simulated": ok / trials, "ci_low": lo, "ci_high": hi, "trials": trials,
                                                             "theory": lb.track_coverage(x, sig, n)})
    ax.plot((0, 4, 8, 12), 100 * np.array(sim), "o", color=BLUE, mec="white", ms=8, label=f"Simulated track, {trials:,} positions")
    m95 = lb.shadowing_margin_db(0.95, sig)
    ax.axhline(95, color=INK2, lw=0.8, ls=":"); note(ax, 11.2, 93.2, f"95 % at the edge needs {m95:.1f} dB")
    ax.set(xlabel="Shadowing margin at the edge (dB)", ylabel="Probability of sufficient level (%)", ylim=(48, 101), xlim=(0, 20)); ax.legend(loc="lower right")
    out.results["margin_for_95pct_edge_db"] = m95
    out.save(fig, "fig39_coverage_probability", "Average coverage flatters a design; railways must plan for the edge",
             "Probability of sufficient level against margin. Averages over an area or a track look comfortable while the edge is still poor. Every "
             "train passes every edge, so the edge probability is the relevant figure.",
             f"Log-normal shadowing σ = {sig} dB, exponent {n}, single site.", "SIMULATION_VERIFIED")

    # --- convergence of a Monte Carlo estimate
    ptrue, nmax = cfg["convergence_probability"], cfg["convergence_trials"]
    pts = np.unique(np.geomspace(100, nmax, 60).astype(int))
    fig, ax = out.figure(1, 2, (9.8, 4.2))
    cum = np.cumsum(rng_for(seed, "conv").random(nmax) < ptrue)
    lohi = np.array([clopper_pearson_interval(int(cum[k - 1]), int(k)) for k in pts])
    ax[0].fill_between(pts, lohi[:, 0], lohi[:, 1], color="#cce3fd", label="95 % interval")
    ax[0].semilogx(pts, cum[pts - 1] / pts, color=BLUE, label="Estimate"); ax[0].axhline(ptrue, color=INK, lw=1, ls="--", label="True value")
    ax[0].set(title="One running estimate", xlabel="Trials", ylabel="Error rate", ylim=(0, 5 * ptrue)); ax[0].legend(loc="upper right")
    errs = np.array([10, 20, 50, 100, 200, 400, 1000])
    ax[1].loglog(errs, 196 / np.sqrt(errs), "-o", color=BLUE, mec="white")
    for e in (10, 100, 1000):
        note(ax[1], e, 196 / np.sqrt(e), f"±{196/np.sqrt(e):.0f} %", xytext=(8, -2), textcoords="offset points")
    ax[1].set_xticks(errs, [str(e) for e in errs]); ax[1].set_yticks([5, 10, 20, 50], ["5", "10", "20", "50"]); ax[1].minorticks_off()
    ax[1].set(title="Precision depends on errors, not trials", xlabel="Errors counted", ylabel="95 % half-width (% of estimate)")
    reps = cfg["coverage_check_repeats"]; nn = 20_000
    cnt = rng_for(seed, "cp").binomial(nn, ptrue, reps)
    cov = np.mean([lo <= ptrue <= hi for lo, hi in (clopper_pearson_interval(int(c), nn) for c in cnt)])
    out.results["interval_coverage"] = {"nominal": 0.95, "observed": float(cov), "repeats": reps}
    out.save(fig, "fig40_monte_carlo_confidence", "About 100 errors are needed before an error rate is worth quoting",
             "Left: an estimate and its exact interval as trials accumulate. Right: relative precision is 1.96/√errors, so a rate of 10⁻⁶ needs about "
             "10⁸ bits for ±20 %.",
             f"Independent trials with true rate {ptrue:g}. Across {reps} repeated experiments the interval contained the truth {100*cov:.1f} % of the time.",
             "SIMULATION_VERIFIED")
