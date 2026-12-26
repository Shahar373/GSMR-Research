#!/usr/bin/env python3
"""Reference vectors for the laboratory and for the desktop calculator: reference/grid.json.

Usage: python3 research/s15/tools/make_grid.py [--check | --mobility-table]
Without an option the file is written. Every expected value comes from s15ref; no function of the laboratory is called. A row
names the laboratory function that should give the value, its arguments and the relative tolerance. "inf" stands for infinity.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from s15ref import fading as fa, mobility as mo, modulation as md, multipath as mp, noise as no, propagation as pr  # noqa: E402

OUT = HERE / "reference" / "grid.json"
SPEEDS = (0, 1, 30, 120, 250, 350, 400, 500)  # km/h
CARRIERS = (876e6, 925e6, 1e9, 1.9e9, 6e9)  # Hz: both ends of the UIC band, the laboratory's 1 GHz, and the calculator's upper limit


def lin(db):
    return 10 ** (db / 10)


def build():
    rows = []

    def add(function, expected, *args, tol=1e-9, **named):
        rows.append({"function": function, "args": list(args), "named": named, "expected": expected, "rel_tol": tol})

    for v in SPEEDS:
        for f in CARRIERS:
            fd = mo.doppler_hz(mo.kmh_to_ms(v), f)
            add("mobility.max_doppler_hz", fd, v, f)
            add("mobility.coherence_time_s", mo.coherence_time_s(fd), v, f)
        for degrees in (0, 45, 60, 90, 120, 180):
            angle = math.radians(degrees)
            add("mobility.doppler_shift_hz", mo.doppler_hz(mo.kmh_to_ms(v), 925e6, angle), v, 925e6, angle)
    for d in (100.0, 1000.0, 5000.0, 20000.0):
        for f in (400e6, 925e6, 1.9e9):
            add("pathloss.fspl_db", pr.fspl_db(d, f), d, f)
            for pol in "hv":
                add("pathloss.two_ray_db", pr.two_ray_db(d, f, 30, 4.5, polarization=pol), d, f, 30, 4.5, polarization=pol)
            add("pathloss.two_ray_db", pr.two_ray_db(d, f, 30, 4.5, gamma=-1), d, f, 30, 4.5, gamma=-1)
    for d1, d2, zone in ((500, 500, 1), (100, 4900, 1), (2500, 2500, 3)):  # exact ellipse against the parabolic formula
        add("pathloss.fresnel_radius_m", pr.fresnel_radius_m(d1, d2, 925e6, zone), d1, d2, 925e6, zone, tol=1e-3)
    for nu in (-3.0, -0.78, 0.0, 1.0, 2.4, 10.0):
        add("pathloss.knife_edge_loss_db", pr.knife_edge_db(nu), nu)
    for rs in (0.5, 5.0, 50.0, 5000.0):
        add("pathloss.thin_film_loss_db", pr.film_loss_db(rs), rs)
    for f in (400e6, 1e9, 2e9):  # the reference keeps the angle finite, as the laboratory's exact mode solution does
        for pol in "hv":
            add("pathloss.tunnel_mode_exact_db_per_m", pr.tunnel_smooth_db_per_m(f, 5, 6, eps_r=5.24, sigma_s_m=0.0462, polarization=pol),
                f, 5, 6, eps_r=5.24, sigma_s_m=0.0462, polarization=pol, tol=0.05 if f < 1e9 else 0.01)
    for db in (-5, 0, 5, 10):
        g = lin(db)
        add("ber_theory.bpsk_awgn", md.bpsk(g), g)
        add("ber_theory.dqpsk_ber_awgn", md.dqpsk(g), g, tol=1e-7)
        add("ber_theory.qam16_ber_awgn", md.qam16(g), g)
        for order in (2, 4, 8):
            add("ber_theory.mfsk_noncoherent_ber_awgn", md.fsk_noncoherent(g, order), g, order, tol=1e-7)
        for k in (0.0, 1.0, 4.0, 20.0):
            add("ber_theory.bpsk_rician", fa.bpsk_rice(g, k), g, k, tol=1e-7)
        for branches in (1, 2, 3, 4, 8):
            add("ber_theory.bpsk_rayleigh_mrc", fa.bpsk_mrc(g, branches), g, branches, tol=1e-6)
    for rho in (0.01, 0.1, 0.5, 1.0, 2.0):
        for fd in (1.0, 300.0):
            add("fading.level_crossing_rate", fa.crossing_rate_hz(rho, fd), rho, fd)
            add("fading.average_fade_duration", fa.fade_duration_s(rho, fd), rho, fd)
    for sigma in (0.01, 0.1, 0.5):
        add("receiver.evm_from_phase_noise", no.evm_phase_noise(sigma, scaled=False), sigma)
    for bw, nf in ((1.0, 0.0), (200e3, 5.0), (1.4e6, 7.0)):
        add("receiver.noise_power_dbm", no.noise_dbm(bw, nf), bw, nf)
    tau, powers = [0.0, 0.2e-6, 0.6e-6, 1.6e-6], [1.0, 0.5, 0.2, 0.05]
    for level in (0.5, 0.7, 0.9):
        add("channel.coherence_bandwidth", mp.coherence_bandwidth_hz(tau, powers, level), tau, powers, level)
    for p, sigma in ((0.5, 8.0), (0.9, 6.0), (0.95, 6.0), (0.99, 10.0)):
        add("linkbudget.shadowing_margin_db", pr.shadowing_margin_db(p, sigma), p, sigma)
    for margin, sigma, n in ((0.0, 8.0, 3.5), (5.0, 6.0, 3.0), (10.0, 8.0, 4.0)):
        add("linkbudget.disc_coverage", pr.disc_coverage(margin, sigma, n), margin, sigma, n)
        add("linkbudget.track_coverage", pr.track_coverage(margin, sigma, n), margin, sigma, n, tol=1e-6)
    return [{**r, "expected": r["expected"] if math.isfinite(r["expected"]) else "inf"} for r in rows]


def mobility_table():
    lines = ["| Speed (km/h) | Speed (m/s) | Carrier (MHz) | Wavelength (m) | Maximum Doppler (Hz) | Coherence time, 50 % (ms) |", "|---|---|---|---|---|---|"]
    for v in (0, 30, 120, 250, 350, 500):
        for f in (876e6, 925e6, 1e9):
            fd = mo.doppler_hz(mo.kmh_to_ms(v), f)
            tc = mo.coherence_time_s(fd)
            lines.append(f"| {v} | {mo.kmh_to_ms(v):.4f} | {f/1e6:g} | {mo.wavelength_m(f):.6f} | {fd:.4f} | {f'{1e3 * tc:.4f}' if fd else '∞'} |")
    return "\n".join(lines)


def main():
    if "--mobility-table" in sys.argv:
        print(mobility_table())
        return 0
    rows = build()
    if "--check" not in sys.argv:
        OUT.write_text("[\n" + ",\n".join(map(json.dumps, rows)) + "\n]\n", encoding="utf-8")
        print(f"wrote {len(rows)} vectors")
        return 0
    old = json.loads(OUT.read_text(encoding="utf-8"))
    ok = len(old) == len(rows) and all(
        all(a[k] == b[k] for k in ("function", "args", "named", "rel_tol"))
        and math.isclose(float(a["expected"]), float(b["expected"]), rel_tol=1e-10, abs_tol=1e-12) for a, b in zip(old, rows))
    print("reference/grid.json is " + ("up to date" if ok else "OUT OF DATE"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
