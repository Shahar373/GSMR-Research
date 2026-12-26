#!/usr/bin/env python3
"""Regenerate simulations/results/results.json from synthetic inputs only.

Usage: python3 simulations/run_all.py [--check]
--check compares against the stored file instead of writing it.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from gsmr_lab import channel, coding, constants as k, gmsk, logical_channels as lc, rf_math as r  # noqa: E402

OUT = Path(__file__).parent / "results" / "results.json"
F_DL = 925e6  # upper edge of the UIC downlink band, worst case for Doppler


def db(x):
    return 10 * math.log10(x)


def sim_timing():
    return {
        "symbol_us": float(k.SYMBOL_PERIOD) * 1e6,
        "slot_us": float(k.SLOT) * 1e6,
        "frame_ms": float(k.FRAME) * 1e3,
        "multiframe26_ms": float(k.MULTIFRAME_26) * 1e3,
        "multiframe51_ms": float(k.MULTIFRAME_51) * 1e3,
        "superframe_s": float(k.SUPERFRAME),
        "hyperframe_s": float(k.HYPERFRAME),
        "fcch_offset_hz": float(k.SYMBOL_RATE) / 4,
        "spectral_efficiency_gross_bit_s_hz": float(k.SYMBOL_RATE) / k.CARRIER_SPACING,
        "ta_step_m": r.ta_step_m(),
        "ta_max_range_km": k.TA_MAX * r.ta_step_m() / 1e3,
        "ta_step_time_s_500kmh": r.ta_step_time_s(500),
        "rlt_4_blocks_s": r.radio_link_failure_time_s(4),
        "rlt_64_blocks_s": r.radio_link_failure_time_s(64),
    }


def sim_gmsk():
    f, p = gmsk.psd()
    ref = gmsk.power_in_band(f, p, 0, 30e3)
    chan = gmsk.power_in_band(f, p, 0, 200e3)
    d2 = gmsk.min_distance_squared()
    return {
        "occupied_bw_90_khz": gmsk.occupied_bandwidth_hz(f, p, 0.90) / 1e3,
        "occupied_bw_99_khz": gmsk.occupied_bandwidth_hz(f, p, 0.99) / 1e3,
        "psd_rel_db_30khz": {str(int(o)): db(gmsk.power_in_band(f, p, o * 1e3, 30e3) / ref) for o in (100, 200, 250, 400)},
        "leakage_200khz_brickwall_db": {str(o): db(gmsk.power_in_band(f, p, o * 1e3, 200e3) / chan) for o in (200, 400)},
        "min_distance_squared": d2,
        "loss_vs_msk_db": db(2 / d2),
    }


def sim_coding():
    return {
        "free_distance_half_rate_code": coding.free_distance(coding.G_HALF),
        "free_distance_third_rate_code": coding.free_distance(coding.G_THIRD),
        "bits_per_burst_control": coding.bits_per_burst(coding.interleave_block_rect),
        "bits_per_burst_speech": coding.bits_per_burst(coding.interleave_block_diag),
        "bits_per_burst_data": coding.bits_per_burst(coding.interleave_data_diag),
        "interleaving_span_ms": {
            # one speech block in three crosses a SACCH or idle frame
            "speech_8_bursts_min": 7 * float(k.FRAME) * 1e3,
            "speech_8_bursts_max": 8 * float(k.FRAME) * 1e3,
            # a run of traffic frames is 12 long, so 22 bursts cross one or two SACCH/idle frames
            "data_22_bursts_min": 22 * float(k.FRAME) * 1e3,
            "data_22_bursts_max": 23 * float(k.FRAME) * 1e3,
        },
    }


def sim_mobility():
    out = {}
    for v in (3, 50, 120, 250, 300, 350, 500):
        fd = r.doppler_hz(v, F_DL)
        out[str(v)] = {
            "doppler_hz": fd,
            "coherence_time_ms": r.coherence_time_s(fd) * 1e3,
            "phase_rotation_per_slot_deg": 360 * fd * float(k.SLOT),
            "correlation_next_frame": r.bessel_j0(2 * math.pi * fd * float(k.FRAME)),
            "held_estimate_error_db": r.held_estimate_error_db(fd),
            "metres_per_300ms": r.kmh(v) * 0.3,
        }
    return out


def sim_fading():
    rng = np.random.default_rng(7)
    out = {}
    for v in (50, 250, 500):
        fd = r.doppler_hz(v, F_DL)
        fs = 160 * fd  # fine enough to resolve fades of ~0.1 ms at 500 km/h
        env = np.abs(np.concatenate([channel.rayleigh(fd, fs, 40_000, rng) for _ in range(20)]))
        rho = 0.1
        out[str(v)] = {
            "rho_db": 20 * math.log10(rho),
            "lcr_sim_hz": channel.level_crossing_rate(env, fs, rho),
            "lcr_theory_hz": channel.clarke_lcr(fd, rho),
            "afd_sim_ms": channel.average_fade_duration(env, fs, rho) * 1e3,
            "afd_theory_ms": channel.clarke_afd(fd, rho) * 1e3,
        }
    return out


def sim_interleaver():
    out = {}
    for v in (3, 50, 250, 500):
        rng = np.random.default_rng(11)
        fd = r.doppler_hz(v, F_DL)
        kinds = ("control", "speech", "data", "SACCH")
        runs = [channel.block_loss(fd, float(k.FRAME), kinds, 2400, rng) for _ in range(60)]
        out[str(v)] = {kind: float(np.mean([x[0][kind] for x in runs])) for kind in kinds}
        out[str(v)]["burst_loss"] = float(np.mean([x[1] for x in runs]))
        out[str(v)]["mean_fade_ms"] = channel.clarke_afd(fd, 0.316) * 1e3
    return out


def sim_link_budget():
    """FICTIONAL laboratory parameters. Not a planning result for any railway."""
    eirp, hb, hm, f = 57.0, 30.0, 4.0, 922.5
    sigma = 6.0
    m = r.shadow_margin_db(sigma, 0.95)
    out = {"assumed_eirp_dbm": eirp, "assumed_bs_height_m": hb, "assumed_sigma_db": sigma, "margin_95_db": m}
    for lvl in (-98, -95, -92):
        loss = eirp - lvl - m
        out[str(lvl)] = {
            "field_dbuv_m": r.dbm_to_dbuv_per_m(lvl, 922.5e6),
            "max_median_loss_db": loss,
            "range_quasi_open_km": r.range_km(loss, r.hata_quasi_open_db, f, hb, hm),
            "range_quasi_open_km_minus_15db_model_error": r.range_km(loss - 15, r.hata_quasi_open_db, f, hb, hm),
            "margin_over_reference_sensitivity_after_6db_loss_db": lvl - 6 + 104,
        }
    # The margin above holds for the average over all places, not for each 100 m interval (EIRENE-SRS 3.2.5).
    rng = np.random.default_rng(5)
    out["share_of_100m_intervals_below_95_percent"] = {
        f"{d}_m_decorrelation": r.interval_shortfall(sigma, m, d, rng) for d in (22, 96)}
    out["noise_floor_dbm_nf8"] = r.noise_floor_dbm(float(k.SYMBOL_RATE), 8)
    out["sensitivity_dbm_nf8_ec_n0_8"] = r.noise_floor_dbm(float(k.SYMBOL_RATE), 8) + 8
    return out


def sim_logical_channels():
    idle = {}
    for name, (_, slots) in lc.COMBINATIONS.items():
        idle[name] = {d: "{}/{}".format(*lc.idle_share(name, d, slots[0])) for d in (lc.DOWN, lc.UP)}
    return {
        "idle_frames": idle,
        "nch_positions": len(lc.NCH_POSITIONS),
        "nch_positions_combined": [list(p) for v in range(32) if (p := lc.nch_position(v, combined=True))],
        "calls_per_notification": {d: lc.calls_per_notification(d) for d in ("none", "not hopping", "frequency short list")},
        "paging_blocks_left_by_nch": {str(n): lc.paging_blocks(n) for n in range(8)},
    }


def rounded(x):
    if isinstance(x, dict):
        return {a: rounded(b) for a, b in x.items()}
    if isinstance(x, list):
        return [rounded(a) for a in x]
    return float(f"{x:.5g}") if isinstance(x, float) else x


def close(a, b, tol=0.02):
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(close(a[i], b[i]) for i in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(map(close, a, b))
    if isinstance(a, str):
        return a == b
    return math.isclose(a, b, rel_tol=tol, abs_tol=5e-3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    res = rounded({
        "note": "Synthetic inputs only; link-budget parameters are fictional.",
        "timing": sim_timing(), "gmsk": sim_gmsk(), "coding": sim_coding(), "mobility": sim_mobility(),
        "fading": sim_fading(), "interleaver_toy": sim_interleaver(), "link_budget": sim_link_budget(),
        "logical_channels": sim_logical_channels(),
    })
    if a.check:
        ok = close(res, json.loads(OUT.read_text()))
        print("results match" if ok else "results DIFFER from the stored file")
        return 0 if ok else 1
    OUT.write_text(json.dumps(res, indent=2) + "\n")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
