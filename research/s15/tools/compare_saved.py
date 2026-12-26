#!/usr/bin/env python3
"""Compare the saved laboratory results with the independent references, only where the assumptions coincide.

Usage: python3 research/s15/tools/compare_saved.py [--write | --check] [--markdown]
Reads simulations/rf-dsp/results/*.json and simulations/results/results.json. Runs no simulation and imports no code of the
laboratory. Exit code 1 when a comparison fails, or with --check when reference/comparison.json is out of date.

Kinds of comparison:
  FORMULA      two computations of the same exact quantity; tolerance 1e-6 or tighter
  NUMERIC      one side is discretised or truncated; the tolerance is the expected size of that error
  STATISTICAL  a counted or estimated value; the number is its distance in standard deviations, limit 4
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
from s15ref import checks, fading as fa, mobility as mo, modulation as md, multipath as mp, noise as no, propagation as pr  # noqa: E402
from s15ref.numerics import bisect  # noqa: E402

OUT = HERE / "reference" / "comparison.json"
LIMIT = 4.0


def load(name):
    return json.loads((REPO / "simulations/rf-dsp/results" / f"{name}.json").read_text(encoding="utf-8"))


def lin(db):
    return 10 ** (db / 10)


class Table:
    def __init__(self):
        self.rows = []

    def value(self, where, saved, reference, tol, kind="FORMULA", absolute=False):
        if saved == reference:  # includes two infinite values
            error = 0.0
        else:
            error = abs(saved - reference) / (1 if absolute else abs(reference))
        self.rows.append({"where": where, "kind": kind, "saved": saved, "reference": reference, "error": error,
                          "measure": "absolute" if absolute else "relative", "limit": tol, "ok": bool(error <= tol)})

    def score(self, where, saved, reference, deviation):
        z = (saved - reference) / deviation
        self.rows.append({"where": where, "kind": "STATISTICAL", "saved": saved, "reference": reference, "error": z,
                          "measure": "standard deviations", "limit": LIMIT, "ok": bool(abs(z) <= LIMIT)})

    def count(self, where, row, reference):
        self.score(where, row["rate"], reference, math.sqrt(reference * (1 - reference) / row["trials"]))


def deviation(t):
    e = load("e01_waveforms")
    t.value("e01 MSK peak deviation", e["results"]["msk_peak_deviation_hz"], e["config"]["symbol_rate_hz"] / 4, 1e-9)


def bandwidths(t):
    e = load("e02_spectra")["results"]["occupied_bandwidth_ft"]
    shares = ["0.9", "0.95", "0.99", "0.998", "0.999"]
    for s, ref in zip(shares, md.occupied_bandwidth(None, [float(s) for s in shares])):
        t.value(f"e02 MSK bandwidth {s}", e["msk"][s], ref, 1e-5, "NUMERIC")
    for bt, row in e["gmsk"].items():
        for (s, got), ref in zip(row.items(), md.occupied_bandwidth(float(bt), [float(s) for s in row])):
            t.value(f"e02 GMSK BT={bt} bandwidth {s}", got, ref, 2e-3, "NUMERIC")


def error_rates(t):
    e = load("e03_ber_awgn")["results"]
    models = {"qpsk": md.bpsk, "dqpsk": md.dqpsk, "16qam": md.qam16,
              "2fsk": lambda g: md.fsk_noncoherent(g, 2), "4fsk": lambda g: md.fsk_noncoherent(g, 4)}
    for name, rows in e["awgn"].items():
        for r in rows:
            ref = models[name](lin(r["ebn0_db"]))
            t.value(f"e03 {name} {r['ebn0_db']} dB theory", r["theory"], ref, 1e-8)
            t.count(f"e03 {name} {r['ebn0_db']} dB counted", r, ref)
    needs = {"QPSK, RRC": "qpsk", "π/4-DQPSK, RRC": "dqpsk", "16-QAM, RRC": "16qam", "2-FSK, non-coherent": "2fsk", "4-FSK, non-coherent": "4fsk"}
    for r in e["efficiency_plane"]:
        if r["scheme"] in needs:
            ref = bisect(lambda db: models[needs[r["scheme"]]](lin(db)) - 1e-3, 0.0, 20.0)
            t.value(f"e03 {r['scheme']} Eb/N0 for 1e-3", r["ebn0_db_at_1e-3"], ref, 1e-6, absolute=True)
    for r in e["gmsk_distance"]:
        t.value(f"e03 GMSK BT={r['bt']} squared distance", r["d2_over_2eb"], md.min_distance(r["bt"]), 1e-3, "NUMERIC")
    for name, bt in (("MSK", None), ("GMSK, BT = 0.3", 0.3), ("GMSK, BT = 0.2", 0.2)):
        for r in e["cpm"][name]:
            t.value(f"e03 {name} {r['ebn0_db']} dB union bound", r["union_bound"], md.sequence_union_bound(bt, lin(r["ebn0_db"])), 0.03, "NUMERIC")


def fading(t):
    e = load("e04_fading")
    c, r = e["config"], e["results"]
    fd, fs = c["statistics_doppler_hz"], c["process_rate_hz"]
    seconds = c["statistics_samples"] * c["statistics_records"] / fs
    for row in r["crossings"]:
        rho, db = 10 ** (row["level_db"] / 20), row["level_db"]
        t.value(f"e04 {db:g} dB crossing rate theory", row["lcr_theory"], fa.crossing_rate_hz(rho, fd), 1e-9)
        t.value(f"e04 {db:g} dB fade duration theory", row["afd_theory"], fa.fade_duration_s(rho, fd), 1e-9)
        ref = fa.crossing_rate_sampled_hz(rho, fd, fs)
        t.score(f"e04 {db:g} dB crossing rate counted, sampling included", row["lcr_measured"], ref, math.sqrt(ref / seconds))
    for k_db, got in r["rician_k_estimate_db"].items():
        t.value(f"e04 Rician K {k_db} dB estimated", got, float(k_db), 0.3, "NUMERIC", absolute=True)

    e = load("e05_fading_ber")
    c, r = e["config"], e["results"]
    models = {"rayleigh": lambda g: fa.bpsk_rice(g), "rician_6dB": lambda g: fa.bpsk_rice(g, lin(6)), "rician_10dB": lambda g: fa.bpsk_rice(g, 10.0),
              **{f"mrc_{n}": (lambda g, n=n: fa.bpsk_mrc(g, n)) for n in (1, 2, 4)}}
    for name, model in models.items():
        for row in r[name]:
            ref = model(lin(row["ebn0_db"]))
            t.value(f"e05 {name} {row['ebn0_db']} dB theory", row["theory"], ref, 1e-7)
            t.count(f"e05 {name} {row['ebn0_db']} dB counted", row, ref)
    for row in r["doppler_floor"]:
        ref = fa.dbpsk_floor(mo.doppler_hz(mo.kmh_to_ms(row["speed_kmh"]), c["carrier_hz"]), row["symbol_rate_hz"])
        where = f"e05 floor {row['symbol_rate_hz']:g}/s {row['speed_kmh']:g} km/h"
        t.value(where + " theory", row["theory"], ref, 1e-7)
        t.count(where + " counted", row, ref)
    ref, got = fa.mrc_outage(0.1, 2), r["mrc2_outage_at_-10db"]
    t.value("e05 two-branch outage theory", got["theory"], ref, 1e-9)
    t.score("e05 two-branch outage counted", got["simulated"], ref, math.sqrt(ref * (1 - ref) / c["diversity_samples"]))


def mobility(t):
    e = load("e06_mobility")
    c, f0 = e["config"], e["config"]["reference_carrier_hz"]
    for row in e["results"]["speed_table"]:
        v = mo.kmh_to_ms(row["speed_kmh"])
        fd, w = mo.doppler_hz(v, f0), f"e06 {row['speed_kmh']:g} km/h "
        for f in c["carriers_hz"]:
            t.value(f"{w}Doppler at {f/1e9:g} GHz", row["doppler_hz"][f"{f/1e9:g} GHz"], mo.doppler_hz(v, f), 1e-9)
        t.value(w + "phase per symbol", row["phase_per_symbol_deg"], 360 * fd / c["symbol_rate_hz"], 1e-9)
        t.value(w + "correlation across a frame", row["correlation_across_frame"], fa.correlation(fd, c["frame_s"]), 1e-9)
        t.value(w + "peak Doppler rate", row["max_rate_hz_per_s"], -mo.passage(v, f0, c["lateral_m"], 0.0)[1], 1e-9)
        t.value(w + "relativistic term", row["relativistic_term_hz"], mo.doppler_exact_hz(v, f0) - fd, 1e-6)
        t.value(w + "two-way offset", row["two_way_uncertainty_hz"], 2 * fd, 1e-9)
        t.value(w + "overlap", row["overlap_m"], v * (c["measure_s"] + c["decide_s"] + c["execute_s"]), 1e-9)
        if fd:
            t.value(w + "coherence time", row["coherence_time_50pct_ms"], mo.coherence_time_s(fd) * 1e3, 1e-9)
            t.value(w + "fades per second", row["fades_per_s_10db"], fa.crossing_rate_hz(10**-0.5, fd), 1e-9)
            t.value(w + "mean fade", row["mean_fade_ms_10db"], fa.fade_duration_s(10**-0.5, fd) * 1e3, 1e-9)


def path_loss(t):
    e = load("e07_path_loss")
    c, r = e["config"], e["results"]
    f, hb, hm, loss = c["carrier_hz"], c["h_base_m"], c["h_mobile_m"], r["loss_at_5km_db"]
    t.value("e07 free space 5 km", loss["free_space"], pr.fspl_db(5000, f), 1e-9)
    t.value("e07 two-ray 5 km", loss["two_ray"], pr.two_ray_db(5000, f, hb, hm), 1e-9)
    t.value("e07 rural macro 5 km (transcription)", loss["rma_los"], pr.rma_los_db(5000, f, hb, hm), 1e-9)
    for env in ("open", "suburban", "urban"):
        t.value(f"e07 Hata {env} 5 km (transcription)", loss[f"hata_{env}"], pr.hata_db(5, f / 1e6, hb, hm, env), 1e-9)
    t.value("e07 two-ray break", r["two_ray_break_m"], 4 * hb * hm / mo.wavelength_m(f), 1e-9)
    for rs, got in r["thin_film_db"].items():
        t.value(f"e07 film {rs} ohm", got, pr.film_loss_db(float(rs)), 1e-9)
    approx = lambda v: 6.9 + 20 * math.log10(math.hypot(v - 0.1, 1) + v - 0.1)
    worst = max(abs(approx(v) - pr.knife_edge_db(v)) for v in (-0.7 + 0.01 * k for k in range(500)))
    t.value("e07 worst error of the knife-edge approximation", r["knife_edge_max_approx_error_db"], worst, 1e-3, "NUMERIC", absolute=True)
    d, fit = c["log_distance"], r["log_distance_fit"]
    x = [d["start_m"] + d["step_m"] * k for k in range((d["stop_m"] - d["start_m"]) // d["step_m"])]
    true, naive = pr.slope_std_correlated(x, d["sigma_db"], d["decorrelation_m"])
    t.value("e07 slope deviation, independent samples", fit["std_if_independent"], naive, 1e-9)
    t.score("e07 slope deviation, correlated samples", fit["std_fit"], true, true / math.sqrt(2 * (fit["trials"] - 1)))
    t.score("e07 mean fitted exponent", fit["mean_fit"], d["exponent"], true / math.sqrt(fit["trials"]))
    u = c["tunnel"]
    for row in r["tunnel"]:
        lam = mo.wavelength_m(row["freq_hz"])
        smooth = pr.tunnel_smooth_db_per_m(row["freq_hz"], u["width_m"], u["height_m"], eps_r=u["eps_r"], sigma_s_m=u["sigma_s_m"])
        # The two wall terms are transcribed from the laboratory's document 02, section 2.15, not derived. See S15-D-10.
        walls = 4.34 * math.pi**2 * (lam * u["roughness_m"] ** 2 * (u["width_m"] ** -4 + u["height_m"] ** -4) + math.radians(u["tilt_deg"]) ** 2 / lam)
        t.value(f"e07 tunnel {row['freq_hz']/1e9:g} GHz", row["attenuation_db_per_100m"], 100 * (smooth + walls), 0.02, "NUMERIC")


def multipath(t):
    e = load("e08_multipath")
    c, r = e["config"], e["results"]
    for p, got in zip(c["profiles"], r["profiles"]):
        tau, pw = [v * 1e-6 for v in p["delays_us"]], [lin(v) for v in p["powers_db"]]
        mean, rms = mp.delay_moments_s(tau, pw)
        t.value(f"e08 {p['name']} mean delay", got["mean_delay_s"], mean, 1e-9)
        t.value(f"e08 {p['name']} rms delay", got["rms_delay_s"], rms, 1e-9)
        for level, key in ((0.5, "bc50_hz"), (0.9, "bc90_hz")):
            t.value(f"e08 {p['name']} coherence bandwidth {level}", got[key], mp.coherence_bandwidth_hz(tau, pw, level), 1e-8)
    q = math.exp(-1 / 200)  # the laboratory samples the exponential profile at 1/200 of its spread, up to 14 spreads
    exact = lambda level: bisect(lambda f: abs((1 - q**2800 * complex(math.cos(14 * 2 * math.pi * f), -math.sin(14 * 2 * math.pi * f)))
                                               / (1 - q * complex(math.cos(2 * math.pi * f / 200), -math.sin(2 * math.pi * f / 200))))
                                 * (1 - q) / (1 - q**2800) - level, 0.01, 0.4)
    for level, key in ((0.5, "bc50"), (0.9, "bc90")):
        t.value(f"e08 exponential profile {level}", r["exponential_profile"][key + "_times_rms"], exact(level), 1e-8)
    norm = math.sqrt(math.fsum(v * v for v in c["isi_channel"]))
    h = [v / norm for v in c["isi_channel"]]
    for row in r["equalization"]["none"]:
        t.count(f"e08 no equaliser {row['ebn0_db']} dB", row, mp.bpsk_error_rate(h, 1, math.sqrt(0.5 / lin(row["ebn0_db"]))))
    for row in r["equalization"]["linear"]:
        t.count(f"e08 linear equaliser {row['ebn0_db']} dB", row, mp.equalised_error_rate(h, c["equalizer_taps"], lin(row["ebn0_db"])))
    for row in r["equalization"]["mlse"]:
        low, high = mp.sequence_error_bounds(h, lin(row["ebn0_db"]), 9)
        inside = row["ci_high"] >= low and row["ci_low"] <= high
        t.rows.append({"where": f"e08 sequence detector {row['ebn0_db']} dB between its bounds", "kind": "STATISTICAL", "saved": row["rate"],
                       "reference": [low, high], "error": 0.0 if inside else 1.0, "measure": "outside the bounds", "limit": 0.0, "ok": inside})
    for row in r["ls_estimation"]:
        if row["pilots"] <= 12:
            mean, spread = mp.pilot_error(row["pilots"], len(h), lin(-c["pilot_snr_db"]))
            t.score(f"e08 pilot error, {row['pilots']} pilots", row["theory"], mean, spread / math.sqrt(c["pilot_trials"]))


def receiver(t):
    r = load("e09_impairments")["results"]
    for row in r["adc"]:
        t.value(f"e09 {row['bits']}-bit converter", row["simulated_db"], no.sine_quantiser_db(row["bits"]), 2e-3, "NUMERIC", absolute=True)
    for off, got in r["timing_evm_percent"].items():
        if float(off):
            t.value(f"e09 timing error {off}", got, 100 * md.timing_evm(float(off), 0.35), 0.02, "NUMERIC")

    e = load("e10_link_budget")
    c, r = e["config"], e["results"]
    b = c["base"]
    loss = pr.rma_los_db(c["distance_m"], c["carrier_hz"], c["h_base_m"], c["h_mobile_m"])
    for s, got in zip(c["scenarios"], r["budgets"]):
        p = {**b, **s["changes"]}
        rx = p["tx_power_dbm"] - p["tx_feeder_loss_db"] + p["tx_gain_dbi"] - loss - p.get("penetration_loss_db", 0) + p["rx_gain_dbi"] - p["rx_feeder_loss_db"]
        noise = no.noise_dbm(p["bandwidth_hz"], p["noise_figure_db"])
        rest = rx - noise - p["required_snr_db"] - p["fading_margin_db"] - p["shadowing_margin_db"] - p["interference_margin_db"]
        t.value(f"e10 {s['name']}: received level", got["rx_power_dbm"], rx, 1e-9)
        t.value(f"e10 {s['name']}: residual margin", got["residual_db"], rest, 1e-8, absolute=True)
    t.value("e10 noise floor", r["budgets"][0]["noise_dbm"], no.noise_dbm(b["bandwidth_hz"], b["noise_figure_db"]), 1e-9)
    t.value("e10 margin for 95 %", r["margin_for_95pct_edge_db"], pr.shadowing_margin_db(0.95, c["shadow_sigma_db"]), 1e-9)
    for row in r["track_coverage"]:
        ref = pr.track_coverage(row["margin_db"], c["shadow_sigma_db"], c["exponent"])
        t.value(f"e10 coverage at {row['margin_db']} dB, integral", row["theory"], ref, 1e-6)
        t.score(f"e10 coverage at {row['margin_db']} dB, counted", row["simulated"], ref, math.sqrt(ref * (1 - ref) / row["trials"]))
        lo, hi = no.clopper_pearson(round(row["simulated"] * row["trials"]), row["trials"])
        t.value(f"e10 interval at {row['margin_db']} dB, low", row["ci_low"], lo, 1e-8)
        t.value(f"e10 interval at {row['margin_db']} dB, high", row["ci_high"], hi, 1e-8)


def foundation(t):
    """simulations/results/results.json; five significant digits are stored."""
    r = json.loads((REPO / "simulations/results/results.json").read_text(encoding="utf-8"))
    five, f, symbol = 6e-5, 925e6, 48 / 13e6
    t.value("gsmr_lab symbol period", r["timing"]["symbol_us"], symbol * 1e6, five)
    t.value("gsmr_lab timing advance step", r["timing"]["ta_step_m"], checks.C0 * symbol / 2, five)
    for v, row in r["mobility"].items():
        fd = mo.doppler_hz(mo.kmh_to_ms(float(v)), f)
        t.value(f"gsmr_lab {v} km/h Doppler", row["doppler_hz"], fd, five)
        t.value(f"gsmr_lab {v} km/h rotation in a slot", row["phase_rotation_per_slot_deg"], 360 * fd * 156.25 * symbol, five)
        t.value(f"gsmr_lab {v} km/h correlation to the next frame", row["correlation_next_frame"], fa.correlation(fd, 1250 * symbol), 1e-5, absolute=True)
        held = math.fsum(2 * (1 - fa.correlation(fd, (n + 0.5) * symbol)) for n in range(13, 71)) / 58
        t.value(f"gsmr_lab {v} km/h held estimate", row["held_estimate_error_db"], 10 * math.log10(held), 1e-3, absolute=True)
    for v, row in r["fading"].items():
        fd = mo.doppler_hz(mo.kmh_to_ms(float(v)), f)
        t.value(f"gsmr_lab {v} km/h crossing rate theory", row["lcr_theory_hz"], fa.crossing_rate_hz(0.1, fd), five)
        ref = fa.crossing_rate_sampled_hz(0.1, fd, 160 * fd)
        t.score(f"gsmr_lab {v} km/h crossing rate counted, sampling included", row["lcr_sim_hz"], ref, math.sqrt(ref / (20 * 40_000 / (160 * fd))))
    t.value("gsmr_lab GMSK squared distance", r["gmsk"]["min_distance_squared"], md.min_distance(0.3), 1e-3, "NUMERIC")
    rate = 1 / symbol
    for s, ref in zip((90, 99), md.occupied_bandwidth(0.3, [0.90, 0.99])):  # bins of rate/256, both edges move together
        t.value(f"gsmr_lab GMSK bandwidth {s} %", r["gmsk"][f"occupied_bw_{s}_khz"], ref * rate / 1e3, 2 * rate / 256e3, "NUMERIC", absolute=True)
    t.value("gsmr_lab margin for 95 %", r["link_budget"]["margin_95_db"], pr.shadowing_margin_db(0.95, 6.0), five)
    t.value("gsmr_lab noise floor, density rounded to -174", r["link_budget"]["noise_floor_dbm_nf8"], no.noise_dbm(rate, 8), 0.03, "NUMERIC", absolute=True)


PARTS = (deviation, bandwidths, error_rates, fading, mobility, path_loss, multipath, receiver, foundation)


def run(part):
    t = Table()
    part(t)
    return t.rows


def build(jobs: int = 1):
    """All rows. More than one job forks, which is safe only in a program without threads, such as this script."""
    if jobs == 1:
        return [row for part in PARTS for row in run(part)]
    with ProcessPoolExecutor(jobs) as pool:
        return [row for rows in pool.map(run, PARTS) for row in rows]


def compact(x):
    if isinstance(x, list):
        return [compact(v) for v in x]
    if isinstance(x, float):
        return float(f"{x:.9g}") if math.isfinite(x) else str(x)  # strict JSON has no infinity
    return x


def summary(rows):
    lines = ["| Source | Formula | Numeric | Statistical | Largest distance (σ) | Failed |", "|---|---|---|---|---|---|"]
    for src in dict.fromkeys(r["where"].split()[0] for r in rows):
        part = [r for r in rows if r["where"].split()[0] == src]
        n = lambda kind: sum(r["kind"] == kind for r in part)
        z = [abs(r["error"]) for r in part if r["measure"] == "standard deviations"]
        lines.append(f"| {src} | {n('FORMULA')} | {n('NUMERIC')} | {n('STATISTICAL')} | {f'{max(z):.2f}' if z else '–'} | {sum(not r['ok'] for r in part)} |")
    return "\n".join(lines)


def same(a, b):
    """Equal apart from the last digits of the platform's math library. Differences are compared through their inputs."""
    if isinstance(a, float) and isinstance(b, float):
        return math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-12)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(map(same, a, b))
    return a == b


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--markdown", action="store_true")
    a = ap.parse_args()
    rows = build(min(4, os.cpu_count() or 1))
    failed = [r for r in rows if not r["ok"]]
    stored = [{k: compact(v) for k, v in r.items() if k != "error"} for r in rows]
    if a.write:
        OUT.write_text("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in stored) + "\n]\n", encoding="utf-8")
    if a.markdown:
        print(summary(rows))
    for r in failed:
        print("FAILED", r)
    stale = False
    if a.check:
        old = json.loads(OUT.read_text(encoding="utf-8"))
        stale = len(old) != len(stored) or not all(x.keys() == y.keys() and all(same(x[k], y[k]) for k in x) for x, y in zip(old, stored))
        print("reference/comparison.json is " + ("OUT OF DATE" if stale else "up to date"))
    z = [r["error"] for r in rows if r["measure"] == "standard deviations"]
    print(f"{len(z)} counted values: root mean square distance {math.sqrt(sum(v * v for v in z) / len(z)):.2f}, "
          f"{sum(abs(v) > 2 for v in z)} beyond 2 standard deviations")
    print(f"{len(rows)} comparisons, {len(failed)} failed")
    return 1 if failed or stale else 0


if __name__ == "__main__":
    sys.exit(main())
