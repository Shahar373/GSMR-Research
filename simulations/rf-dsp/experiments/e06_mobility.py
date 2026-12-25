"""E06: Doppler, coherence time and conceptual cell change against speed."""

import numpy as np

from rfdsplab import fading as f, mobility as mo
from rfdsplab.montecarlo import mean_interval, rng_for

from .common import AQUA, BLUE, INK2, MARK, ORANGE, SEQ, VIOLET, note


def run(cfg, out):
    v = np.array(cfg["speeds_kmh"], float)
    carriers = cfg["carriers_hz"]
    cols, name = (SEQ[0], SEQ[2], SEQ[4]), lambda fc: f"{fc/1e9:g} GHz"

    fig, ax = out.figure(1, 1, (8.2, 4.5))
    for fc, c, mk in zip(carriers, cols, MARK):
        y = mo.max_doppler_hz(v, fc)
        ax.plot(v, y, "-" + mk, color=c, mec="white", label=name(fc))
        note(ax, v[-1], y[-1], f"{y[-1]:.0f} Hz", xytext=(6, -3), textcoords="offset points")
    ax.set(xlabel="Speed (km/h)", ylabel="Maximum Doppler shift (Hz)", xlim=(0, 430), ylim=(0, None))
    ax.set_xticks(v[[0, 2, 3, 4, 5, 6, 7, 8, 9]])
    ax.legend(loc="upper left", title="Laboratory carrier", title_fontsize=8, alignment="left")
    out.save(fig, "fig19_doppler_vs_speed", "Doppler shift grows linearly with speed and carrier frequency",
             "Maximum Doppler shift at the ten study speeds. Even at 400 km/h and 2 GHz it stays below 1 kHz, small against "
             "a channel of tens or hundreds of kilohertz but large against the rate at which a channel estimate ages.",
             "First-order Doppler, motion directly toward the source, generic laboratory carriers.", "ANALYTICALLY_VERIFIED")

    fc = cfg["reference_carrier_hz"]
    moving = v[v > 0]
    rules = [("inverse", "1/$f_d$", INK2, ":"), ("geometric", "0.423/$f_d$", AQUA, "-"),
             ("correlation50", "50 % correlation, 0.242/$f_d$", BLUE, "-"), ("clarke", r"9/(16$\pi f_d$)", ORANGE, "-")]
    fig, ax = out.figure(1, 1, (8.2, 4.7))
    for (rule, lab, c, ls), mk in zip(rules, MARK):
        ax.loglog(moving, mo.coherence_time_s(moving, fc, rule) * 1e3, ls + mk, color=c, mec="white", label=lab)
    ax.set_xticks(moving, [f"{int(x)}" for x in moving]); ax.minorticks_off()
    ax.set_yticks([0.5, 1, 2, 5, 10, 20, 40], ["0.5", "1", "2", "5", "10", "20", "40"])
    ax.set(xlabel="Speed (km/h)", ylabel="Coherence time (ms)")
    ax.legend(loc="lower left", title="Definition", title_fontsize=8, alignment="left")
    out.save(fig, "fig20_coherence_time_vs_speed", "Coherence time falls as 1/speed, and depends on its definition",
             "Four common definitions of coherence time. All fall inversely with speed. They differ by a factor of 5.6, so a "
             "coherence time quoted without its definition is ambiguous. At 0 km/h it is unbounded and is not plotted.",
             f"Isotropic scattering; laboratory carrier {fc/1e9:g} GHz. A strong direct path lengthens the actual coherence time.",
             "ANALYTICALLY_VERIFIED")

    # --- table of all speeds
    rate, frame = cfg["symbol_rate_hz"], cfg["frame_s"]
    rows = []
    for s in v:
        fd = float(mo.max_doppler_hz(s, fc))
        rows.append({
            "speed_kmh": float(s), "speed_ms": float(s / 3.6),
            "doppler_hz": {name(c): float(mo.max_doppler_hz(s, c)) for c in carriers},
            "coherence_time_50pct_ms": None if fd == 0 else float(mo.coherence_time_s(s, fc) * 1e3),
            "phase_per_symbol_deg": 360 * fd / rate, "phase_per_frame_deg": 360 * fd * frame,
            "wavelengths_per_frame": fd * frame,
            "correlation_across_frame": float(f.jakes_autocorrelation(frame, fd)),
            "max_rate_hz_per_s": float(mo.max_doppler_rate(s, fc, cfg["lateral_m"])),
            "fades_per_s_10db": float(f.level_crossing_rate(10 ** -0.5, fd)),
            "mean_fade_ms_10db": None if fd == 0 else float(f.average_fade_duration(10 ** -0.5, fd) * 1e3),
            "relativistic_term_hz": float(mo.relativistic_correction_hz(s, fc)),
            "two_way_uncertainty_hz": float(mo.two_way_frequency_uncertainty_hz(s, fc)),
            "overlap_m": float(mo.required_overlap_m(s, cfg["measure_s"], cfg["decide_s"], cfg["execute_s"], cfg["attempts"])),
        })
    out.results["speed_table"] = rows

    # --- fly-by
    lat = cfg["lateral_m"]
    along = np.linspace(1500, -1500, 3001)
    fig, ax = out.figure(1, 2, (9.8, 4.2))
    for s, c in zip(cfg["flyby_speeds_kmh"], (SEQ[0], SEQ[2], SEQ[4])):
        shift, slope = mo.flyby(s, fc, lat, along)
        ax[0].plot(-along, shift, color=c, label=f"{s} km/h")
        ax[1].plot(-along, -slope, color=c, label=f"{s} km/h")
    ax[0].set(title="Shift", xlabel="Position past closest approach (m)", ylabel="Doppler shift (Hz)")
    ax[1].set(title="Rate of change", xlabel="Position past closest approach (m)", ylabel="|df/dt| (Hz/s)", xlim=(-300, 300))
    ax[0].legend(loc="upper right"); ax[1].legend(loc="upper right")
    out.save(fig, "fig21_flyby_doppler", "Passing a mast reverses the Doppler shift within a few seconds or less",
             "Direct-path Doppler shift past a fictional trackside mast. The shift is nearly constant far away; the reversal is "
             "concentrated near the mast, where its rate grows with speed squared and inversely with lateral distance.",
             f"Straight track, constant speed, mast {lat:g} m from the track, carrier {fc/1e9:g} GHz, direct path only, heights ignored.",
             "ANALYTICALLY_VERIFIED")

    # --- cell change
    fig, ax = out.figure(1, 2, (10.0, 4.4))
    for att, c, mk in ((1, SEQ[2], "o"), (2, SEQ[4], "s")):
        y = [mo.required_overlap_m(s, cfg["measure_s"], cfg["decide_s"], cfg["execute_s"], att) for s in v]
        ax[0].plot(v, y, "-" + mk, color=c, mec="white", label=f"{att} attempt{'s' if att > 1 else ''}")
    ax[0].set(title="Track length consumed", xlabel="Speed (km/h)", ylabel="Distance (m)", ylim=(0, None))
    ax[0].legend(loc="upper left")
    trials = cfg["cell_change_trials"]
    for s, c, mk in zip(cfg["cell_change_speeds_kmh"], (SEQ[0], SEQ[2], SEQ[4]), MARK):
        mean, lo, hi, pos = [], [], [], []
        for hyst in cfg["hysteresis_db"]:
            first, count = mo.simulate_cell_change(
                s, spacing_m=cfg["spacing_m"], exponent=cfg["exponent"], shadow_sigma_db=cfg["shadow_sigma_db"],
                decorr_m=cfg["decorrelation_m"], hysteresis_db=hyst, filter_s=cfg["filter_s"], dwell_s=cfg["dwell_s"],
                step_s=cfg["step_s"], rng=rng_for(cfg["seed"], "cell", s, hyst), trials=trials)
            a, b, d = mean_interval(count)
            mean.append(a); lo.append(a - b); hi.append(d - a)
            pos.append(float(np.nanmean(first)) - cfg["spacing_m"] / 2)
            out.results.setdefault("cell_change", []).append(
                {"speed_kmh": s, "hysteresis_db": hyst, "mean_changes": a, "ci_low": b, "ci_high": d, "trials": trials,
                 "mean_first_offset_m": pos[-1], "no_change_trials": int(np.isnan(first).sum())})
        ax[1].errorbar(cfg["hysteresis_db"], mean, yerr=[lo, hi], fmt="-" + mk, color=c, mec="white", capsize=2.5, label=f"{s} km/h")
    ax[1].axhline(1, color=INK2, lw=0.9, ls=":")
    note(ax[1], cfg["hysteresis_db"][0], 1.06, "ideal: one change")
    ax[1].set(title="Changes per boundary crossing", xlabel="Hysteresis (dB)", ylabel="Mean number of changes", ylim=(0.8, None))
    ax[1].legend(loc="upper right")
    out.save(fig, "fig22_cell_change", "Faster trains need longer overlap; hysteresis suppresses repeated changes",
             "Left: distance travelled while a change is measured, decided and executed. Right: repeated changes caused by "
             "shadowing. Fixed-time averaging spans more independent shadowing at high speed, so fast trains need less hysteresis.",
             f"Conceptual two-site model, not a standard procedure. Fictional timings {cfg['measure_s']}/{cfg['decide_s']}/{cfg['execute_s']} s; "
             f"spacing {cfg['spacing_m']/1e3:g} km, exponent {cfg['exponent']}, shadowing {cfg['shadow_sigma_db']} dB with {cfg['decorrelation_m']} m "
             f"decorrelation; {trials} trials per point; bars are 95 % intervals of the mean.", "NOT_VALIDATED")
