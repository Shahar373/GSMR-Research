"""E07: large-scale loss, diffraction, tunnels and penetration."""

import numpy as np

from rfdsplab import pathloss as p
from rfdsplab.montecarlo import rng_for

from .common import AQUA, BLUE, GREEN, INK, INK2, ORANGE, SEQ, VIOLET, YELLOW, note


def run(cfg, out):
    fc, hb, hm = cfg["carrier_hz"], cfg["h_base_m"], cfg["h_mobile_m"]
    d = np.geomspace(10, 20_000, 1200)

    fig, ax = out.figure(1, 1, (8.6, 5.2))
    ax.semilogx(d / 1e3, p.fspl_db(d, fc), color=INK2, ls="--", label="Free space")
    ax.semilogx(d / 1e3, p.two_ray_db(d, fc, hb, hm), color=AQUA, lw=1.1, label="Two-ray, medium-dry ground")
    dr = d[d <= 10_000]
    ax.semilogx(dr / 1e3, p.rma_los_db(dr, fc, hb, hm), color=BLUE, label="3GPP rural macro, line of sight")
    dh = d[(d >= 1000)]
    fm = fc / 1e6
    hata = {}
    for env, c in (("open", ORANGE), ("suburban", YELLOW), ("urban", VIOLET)):
        hata[env] = p.okumura_hata_db(dh / 1e3, fm, hb, hm, env)
        ax.semilogx(dh / 1e3, hata[env], color=c, label=f"Okumura-Hata, {env}")
    ax.set(xlabel="Distance (km)", ylabel="Basic transmission loss (dB)", ylim=(170, 45), xlim=(0.01, 20))
    ax.set_xticks([0.01, 0.1, 1, 10], ["0.01", "0.1", "1", "10"])
    ax.legend(loc="lower left")
    spot = 5000.0
    out.results["loss_at_5km_db"] = {
        "free_space": float(p.fspl_db(spot, fc)), "two_ray": float(p.two_ray_db(spot, fc, hb, hm)),
        "rma_los": float(p.rma_los_db(spot, fc, hb, hm)),
        **{f"hata_{e}": float(p.okumura_hata_db(5, fm, hb, hm, e)) for e in ("open", "suburban", "urban")}}
    vals = list(out.results["loss_at_5km_db"].values())
    out.save(fig, "fig23_path_loss_vs_distance", "Model choice alone moves the predicted loss by tens of decibels",
             "Basic transmission loss from five models for one fictional geometry. Curves are drawn only inside each model's "
             f"stated range. At 5 km they span {max(vals)-min(vals):.0f} dB, more than most link margins.",
             f"Carrier {fc/1e9:g} GHz, base height {hb:g} m, train antenna {hm:g} m, isotropic antennas, vertical polarization, "
             "ground εr = 15, σ = 0.005 S/m. No model shown was fitted to railway data.", "REFERENCE_VERIFIED")

    # --- log-distance with shadowing and regression recovery
    c2 = cfg["log_distance"]
    x = np.arange(c2["start_m"], c2["stop_m"], c2["step_m"])
    ref = float(p.fspl_db(c2["ref_m"], fc))
    med = p.log_distance_db(x, c2["exponent"], ref, c2["ref_m"])
    sh = p.correlated_shadowing_db(x.size, c2["step_m"], c2["sigma_db"], c2["decorrelation_m"], rng_for(cfg["seed"], "shadow"))
    y = med + sh
    A = np.column_stack([10 * np.log10(x / c2["ref_m"]), np.ones(x.size)])
    fit = np.linalg.lstsq(A, y, rcond=None)[0]
    runs = []
    for k in range(c2["trials"]):
        s = p.correlated_shadowing_db(x.size, c2["step_m"], c2["sigma_db"], c2["decorrelation_m"], rng_for(cfg["seed"], "fit", k))
        runs.append(np.linalg.lstsq(A, med + s, rcond=None)[0][0])
    runs = np.array(runs)
    naive = c2["sigma_db"] / np.sqrt(np.sum((A[:, 0] - A[:, 0].mean()) ** 2))
    out.results["log_distance_fit"] = {"true_exponent": c2["exponent"], "mean_fit": float(runs.mean()),
                                       "std_fit": float(runs.std(ddof=1)), "std_if_independent": float(naive), "trials": len(runs)}
    fig, ax = out.figure(1, 2, (9.8, 4.3), width_ratios=[1.35, 1])
    ax[0].plot(x / 1e3, y, color=SEQ[0], lw=0.8, label="Simulated local mean")
    ax[0].plot(x / 1e3, med, color=BLUE, label=f"Median, n = {c2['exponent']}")
    ax[0].plot(x / 1e3, A @ fit, color=ORANGE, ls="--", label=f"One regression, n = {fit[0]:.2f}")
    ax[0].set(title="One run along the track", xlabel="Distance (km)", ylabel="Path loss (dB)"); ax[0].invert_yaxis()
    ax[0].legend(loc="upper right")
    ax[1].hist(runs, 30, color=SEQ[1], edgecolor="white")
    ax[1].axvline(c2["exponent"], color=INK, lw=1.4)
    ax[1].set(title="Fitted exponent over repeated runs", xlabel="Path loss exponent n", ylabel="Count")
    ax[1].text(0.02, 0.97, f"spread {runs.std(ddof=1):.3f}\nif samples were\nindependent: {naive:.3f}", transform=ax[1].transAxes, va="top", fontsize=8, color=INK2)
    out.save(fig, "fig24_log_distance_shadowing", "Correlated shadowing makes one drive test look more certain than it is",
             "A log-distance channel with spatially correlated shadowing, and the exponent recovered by regression from repeated "
             f"runs. The true spread is {runs.std(ddof=1)/naive:.0f} times what ordinary least squares reports when neighbouring samples are treated as independent.",
             f"Exponent {c2['exponent']}, σ = {c2['sigma_db']} dB, decorrelation {c2['decorrelation_m']} m, one sample per {c2['step_m']} m, "
             f"{c2['trials']} runs; exponential correlation.", "SIMULATION_VERIFIED")

    # --- two-ray
    fig, ax = out.figure(1, 1, (8.4, 4.8))
    dd = np.geomspace(20, 30_000, 4000)
    ax.semilogx(dd / 1e3, p.fspl_db(dd, fc), color=INK2, ls="--", label="Free space")
    ax.semilogx(dd / 1e3, p.two_ray_db(dd, fc, hb, hm, gamma=-1), color=SEQ[0], lw=1, label="Perfect reflector, Γ = -1")
    ax.semilogx(dd / 1e3, p.two_ray_db(dd, fc, hb, hm, polarization="v"), color=ORANGE, lw=1.2, label="Real ground, vertical polarization")
    ax.semilogx(dd / 1e3, p.two_ray_db(dd, fc, hb, hm, polarization="h"), color=SEQ[3], lw=1.2, label="Real ground, horizontal polarization")
    br = float(p.two_ray_break_m(fc, hb, hm))
    far = dd > br
    ax.semilogx(dd[far] / 1e3, p.two_ray_asymptote_db(dd[far], hb, hm), color=INK, ls=":", label="40 log d asymptote")
    ax.axvline(br / 1e3, color=INK2, lw=0.9); note(ax, br / 1e3 * 1.05, 70, f"4$h_t h_r$/λ\n= {br/1e3:.2f} km")
    ax.set(xlabel="Distance (km)", ylabel="Transmission loss (dB)", ylim=(150, 60), xlim=(0.02, 30))
    ax.set_xticks([0.1, 1, 10], ["0.1", "1", "10"]); ax.legend(loc="lower left")
    out.results["two_ray_break_m"] = br
    out.save(fig, "fig25_two_ray", "Ground reflection: nulls near the mast, fourth-power decay far away",
             "Interference between the direct and ground-reflected paths. Vertical polarization shows shallower nulls because the "
             "ground reflects it weakly near the Brewster angle.",
             f"Flat, smooth, infinite ground; heights {hb:g} m and {hm:g} m; {fc/1e9:g} GHz; isotropic antennas. Real track beds and rails are neither flat nor uniform.",
             "ANALYTICALLY_VERIFIED")

    # --- diffraction and Fresnel zone
    fig, ax = out.figure(1, 2, (9.6, 4.2))
    nu = np.linspace(-3, 5, 600)
    ax[0].plot(nu, p.knife_edge_loss_db(nu), color=BLUE, lw=2.4, label="Fresnel integral (exact)")
    ax[0].plot(nu, p.knife_edge_loss_approx_db(nu), color=ORANGE, ls="--", lw=1.4, label="ITU-R P.526 approximation")
    ax[0].plot([0], [p.knife_edge_loss_db(0)], "o", color=INK, ms=6)
    note(ax[0], 0.15, 5.0, "grazing: 6.02 dB")
    ax[0].invert_yaxis()
    ax[0].set(title="Knife-edge loss", xlabel="Diffraction parameter ν", ylabel="Loss relative to free space (dB)")
    ax[0].legend(loc="lower left")
    path = cfg["fresnel_path_m"]
    xx = np.linspace(1, path - 1, 500)
    for f0, c in zip(cfg["fresnel_carriers_hz"], (SEQ[0], SEQ[2], SEQ[4])):
        ax[1].plot(xx / 1e3, p.fresnel_radius_m(xx, path - xx, f0), color=c, label=f"{f0/1e9:g} GHz")
    ax[1].set(title="First Fresnel zone radius", xlabel=f"Position along a {path/1e3:g} km path (km)", ylabel="Radius (m)", ylim=(0, None))
    ax[1].legend(loc="lower center")
    dense = np.linspace(-0.7, 10, 4000)
    out.results["knife_edge_max_approx_error_db"] = float(np.max(np.abs(p.knife_edge_loss_approx_db(dense) - p.knife_edge_loss_db(dense))))
    out.save(fig, "fig26_diffraction_fresnel", "An obstacle at grazing height already costs 6 dB",
             "Left: loss over one knife edge; a clearance of about 0.6 zone radii (ν ≈ -0.85) gives roughly free-space level. Right: how much "
             "clearance that means. Cutting shoulders and over-bridges commonly intrude into this zone.",
             "Single thin absorbing edge, no ground reflection, small angles.", "REFERENCE_VERIFIED")

    # --- tunnels
    t = cfg["tunnel"]
    ff = np.geomspace(200e6, 6e9, 300)
    fig, ax = out.figure(1, 2, (10.0, 4.6))
    kw = dict(eps_r=t["eps_r"], sigma_s_m=t["sigma_s_m"])
    for pol, c, lab in (("h", BLUE, "Horizontal"), ("v", ORANGE, "Vertical")):
        a = p.tunnel_attenuation_db_per_m(ff, t["width_m"], t["height_m"], polarization=pol, **kw)
        ax[0].loglog(ff / 1e9, a["basic"] * 100, color=c, label=f"{lab}, smooth walls")
        ex = [p.tunnel_mode_exact_db_per_m(v, t["width_m"], t["height_m"], polarization=pol, **kw) * 100 for v in ff[::30]]
        ax[0].loglog(ff[::30] / 1e9, ex, "o", color=c, ms=5, mec="white", label=f"{lab}, characteristic equation")
    a = p.tunnel_attenuation_db_per_m(ff, t["width_m"], t["height_m"], polarization="h", roughness_m=t["roughness_m"],
                                      tilt_rad=np.radians(t["tilt_deg"]), **kw)
    ax[0].loglog(ff / 1e9, a["total"] * 100, color=VIOLET, ls="--", label="Horizontal, rough and tilted")
    ax[0].set(title="Fundamental-mode attenuation", xlabel="Frequency (GHz)", ylabel="Attenuation (dB per 100 m)", ylim=(0.005, 60))
    ax[0].set_xticks([0.2, 0.5, 1, 2, 5], ["0.2", "0.5", "1", "2", "5"]); ax[0].minorticks_off(); ax[0].legend(loc="lower left")
    ib = int(np.argmin(a["total"]))
    z = np.linspace(20, t["length_m"], 600)
    for f0, c in zip(t["profile_carriers_hz"], (SEQ[0], SEQ[2], SEQ[4])):
        al = p.tunnel_attenuation_db_per_m(f0, t["width_m"], t["height_m"], polarization="h", roughness_m=t["roughness_m"],
                                           tilt_rad=np.radians(t["tilt_deg"]), **kw)["total"]
        zb = max(t["width_m"], t["height_m"]) ** 2 * f0 / p.C0
        prof = np.where(z < zb, p.fspl_db(z, f0), p.fspl_db(zb, f0) + al * (z - zb))
        ax[1].plot(z / 1e3, prof, color=c, label=f"Tunnel, {f0/1e9:g} GHz")
        ax[1].plot(z / 1e3, p.fspl_db(z, f0), color=c, ls=":", lw=1.1)
        out.results.setdefault("tunnel", []).append({"freq_hz": f0, "attenuation_db_per_100m": float(al * 100), "assumed_break_m": float(zb),
            "loss_at_end_db": float(prof[-1]), "free_space_at_end_db": float(p.fspl_db(z[-1], f0))})
    out.results["tunnel_minimum_total_attenuation_hz"] = float(ff[ib])
    ax[1].plot([], [], color=INK2, ls=":", label="Free space, same carrier")
    ax[1].invert_yaxis(); ax[1].set(title="Two-region loss profile", xlabel="Distance along tunnel (km)", ylabel="Loss (dB)"); ax[1].legend(loc="upper right")
    out.save(fig, "fig27_tunnel", "A tunnel guides higher frequencies better, until wall irregularity takes over",
             "Left: smooth-wall attenuation falls with the square of frequency; the exact mode solution (markers) confirms the ITU-R closed form. "
             "Wall roughness adds loss proportional to wavelength, wall tilt adds loss proportional to frequency, so the total has a minimum. Right: guided loss compared with free space.",
             f"Fictional empty rectangular tunnel {t['width_m']:g} × {t['height_m']:g} m, εr = {t['eps_r']:g}, σ = {t['sigma_s_m']:g} S/m, rms roughness {t['roughness_m']:g} m, "
             f"tilt {t['tilt_deg']:g}°. Right panel assumes free space up to w²/λ, then the fundamental mode only (NOT_VALIDATED); trains and curves are ignored.",
             "REFERENCE_VERIFIED")

    # --- penetration
    fig, ax = out.figure(1, 2, (9.6, 4.2))
    rs = np.geomspace(1, 1000, 300)
    ax[0].semilogx(rs, p.thin_film_loss_db(rs), color=BLUE)
    for r0 in (5, 15, 100):
        v = float(p.thin_film_loss_db(r0)); ax[0].plot([r0], [v], "o", color=ORANGE, mec="white", ms=7)
        note(ax[0], r0, v, f"{r0} Ω/sq: {v:.1f} dB", xytext=(8, 2), textcoords="offset points")
    ax[0].set(title="Metallised film alone", xlabel="Sheet resistance (Ω per square)", ylabel="Transmission loss (dB)", ylim=(0, None))
    frac = np.linspace(0, 0.4, 200)
    pc = cfg["carriage"]
    for wl, c, lab in ((pc["plain_glass_db"], SEQ[0], "plain glass"), (pc["coated_glass_db"], SEQ[4], "coated glass")):
        ax[1].plot(frac * 100, [p.parallel_paths_loss_db([wl, pc["panel_db"]], [q, 1 - q]) for q in frac], color=c, label=lab)
    ax[1].set(title="Carriage side: window plus metal panel", xlabel="Window share of illuminated area (%)", ylabel="Area-averaged loss (dB)", ylim=(0, None))
    ax[1].legend(loc="upper right")
    out.results["thin_film_db"] = {str(r0): float(p.thin_film_loss_db(r0)) for r0 in (3, 5, 15, 100)}
    out.save(fig, "fig28_penetration", "Coated glass removes the main route into a metal carriage",
             "Left: a transparent conductive coating of a few ohms per square costs 25-35 dB by itself, independent of frequency. Right: since "
             "the metal body is opaque, windows dominate, so their coating controls the total.",
             f"Normal incidence, power averaging over area, fictional {pc['plain_glass_db']:g}/{pc['coated_glass_db']:g}/{pc['panel_db']:g} dB for plain glass, coated glass and panel. "
             "Ignores aperture resonance, angle, doors and seals.", "ANALYTICALLY_VERIFIED")
