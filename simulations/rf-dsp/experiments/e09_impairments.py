"""E09: oscillator, clock, quantisation and gain-control impairments."""

import numpy as np

from rfdsplab import ber_theory as th, channel as ch, fading as f, modulation as m, receiver as rx
from rfdsplab.montecarlo import rng_for

from .common import AQUA, BLUE, INK2, ORANGE, SEQ, VIOLET, note


def run(cfg, out):
    seed, rate = cfg["seed"], cfg["symbol_rate_hz"]

    fig, ax = out.figure(1, 3, (10.6, 3.9))
    bits = m.random_bits(2 * 600, rng_for(seed, "cfo"))
    s = m.map_symbols(bits, m.psk_constellation(4))
    y = ch.awgn(ch.frequency_offset(s, cfg["cfo_hz"], rate), 25, rng_for(seed, "n"))
    sc = ax[0].scatter(y.real, y.imag, c=np.arange(y.size) / rate * 1e3, s=7, cmap=_ramp())
    fig.colorbar(sc, ax=ax[0], label="Time (ms)", shrink=0.8)
    ax[0].set(title=f"QPSK with {cfg['cfo_hz']} Hz offset", xlabel="I", ylabel="Q", aspect="equal", xlim=(-1.5, 1.5), ylim=(-1.5, 1.5))
    df = np.linspace(0, 1.6, 400)
    ax[1].plot(df, rx.cfo_integration_loss_db(df, 1.0), color=BLUE)
    sim_x = np.array([0.1, 0.25, 0.5, 0.75, 1.25])
    n = 4000
    sim = [-20 * np.log10(abs(ch.frequency_offset(np.ones(n), q, n).mean())) for q in sim_x]
    ax[1].plot(sim_x, sim, "o", color=ORANGE, mec="white", ms=7)
    ax[1].set(title="Coherent integration loss", xlabel="Offset × integration time, Δf·T", ylabel="Loss (dB)", ylim=(30, 0))
    g = np.linspace(0, 12, 100); lin = 10 ** (g / 10)
    for deg, c in zip((0, 15, 30, 45), (INK2, SEQ[0], SEQ[2], SEQ[4])):
        ax[2].semilogy(g, th.qfunc(np.sqrt(2 * lin) * np.cos(np.radians(deg))), color=c, label=f"{deg}°")
    ax[2].set(title="BPSK with static phase error", xlabel="Eb/N0 (dB)", ylabel="Bit error rate", ylim=(1e-6, 0.3)); ax[2].legend(loc="lower left")
    out.results["cfo_loss_sim_minus_theory_db"] = float(np.max(np.abs(np.array(sim) - rx.cfo_integration_loss_db(sim_x, 1.0))))
    out.save(fig, "fig33_frequency_offset", "Uncorrected frequency offset rotates, then cancels, the received symbols",
             "Left: the constellation rotates with time. Centre: integrating across a rotation loses energy, with a null after one full turn. "
             "Right: a residual phase error costs 20·log(cos θ) in effective amplitude.",
             f"Fictional {rate/1e3:g} ksym/s; 25 dB Es/N0 on the left. Markers: simulated phasor sums.", "SIMULATION_VERIFIED")

    # --- sample clock
    sps, ns = cfg["sps"], cfg["clock_symbols"]
    rrc = m.root_raised_cosine(0.35, sps, 16)
    b = m.random_bits(2 * ns, rng_for(seed, "sco"))
    sym = m.map_symbols(b, m.psk_constellation(4))
    mf = np.convolve(m.shape_linear(sym, rrc, sps), rrc)
    d0 = 16 * sps
    fig, ax = out.figure(1, 2, (9.6, 4.2))
    win = cfg["clock_window"]
    for ppm, c in zip(cfg["clock_ppm"], (SEQ[0], SEQ[2], SEQ[4])):
        r = ch.sample_clock_offset(mf, ppm)
        k = np.arange(ns); idx = d0 + k * sps
        ok = idx < r.size
        got, ref = r[idx[ok]], sym[ok]
        w = got.size // win
        e = np.abs(got[: w * win] - ref[: w * win]).reshape(w, win) ** 2
        ax[0].plot((np.arange(w) + 0.5) * win, 100 * np.sqrt(e.mean(1)), color=c, label=f"{ppm} ppm")
    ax[0].set(title="Error vector growth without tracking", xlabel="Symbols since alignment", ylabel="Error vector magnitude (%)", ylim=(0, None)); ax[0].legend(loc="upper left")
    off = np.linspace(-0.5, 0.5, 41)
    ev, padded = [], np.concatenate([np.zeros(sps), mf])
    for o in off:
        r = ch.sample_clock_offset(padded, 0, delay_samples=sps + o * sps)
        q = r[d0 + np.arange(ns - 20) * sps]
        ev.append(rx.evm(q, sym[: ns - 20]) * 100)
    ax[1].plot(off, ev, color=BLUE)
    ax[1].set(title="Error vector against static timing error", xlabel="Timing error (symbols)", ylabel="Error vector magnitude (%)", ylim=(0, None))
    out.results["timing_evm_percent"] = {f"{o:.2f}": float(v) for o, v in zip(off[20::4], ev[20::4])}
    out.save(fig, "fig34_sample_clock", "A small clock error accumulates into a large timing error",
             "Left: with no timing loop, a constant clock offset walks the sampling instant away from the eye centre. Right: the penalty for a "
             "fixed error. Drift in symbols is ppm × 10⁻⁶ × elapsed symbols, so long blocks need tracking and short bursts may not.",
             f"QPSK, matched RRC filters with roll-off 0.35, {sps} samples/symbol, no noise; cubic-spline resampling.", "SIMULATION_VERIFIED")

    # --- quantisation and jitter
    fig, ax = out.figure(1, 2, (9.6, 4.3))
    nb = np.arange(2, 15)
    n = cfg["adc_samples"]
    ph = 2 * np.pi * (np.arange(n) * (np.sqrt(5) - 1) / 2 / 7.0)
    x = np.sin(ph) * (1 - 1e-12)
    rng = rng_for(seed, "adc")
    gauss = rng.standard_normal(n)
    sq, sg = [], {}
    for bt in nb:
        e = ch.quantize(x, int(bt), 1.0) - x; sq.append(10 * np.log10(np.mean(x**2) / np.mean(e**2)))
    ax[0].plot(nb, [rx.sine_sqnr_db(int(v)) for v in nb], color=INK2, ls="--", label="6.02 N + 1.76 dB")
    ax[0].plot(nb, sq, "o", color=BLUE, mec="white", ms=7, label="Full-scale sine")
    for load, c, mk in ((12, ORANGE, "s"), (24, VIOLET, "^")):
        fsv = 10 ** (load / 20)
        yq = [10 * np.log10(1 / np.mean((ch.quantize(gauss, int(bt), fsv) - gauss) ** 2)) for bt in nb]
        ax[0].plot(nb, yq, mk, color=c, mec="white", ms=6, label=f"Noise-like signal, {load} dB below full scale")
    ax[0].set(title="Quantisation", xlabel="Resolution (bits)", ylabel="Signal-to-distortion ratio (dB)"); ax[0].legend(loc="upper left")
    out.results["adc"] = [{"bits": int(b_), "simulated_db": float(v), "theory_db": float(rx.sine_sqnr_db(int(b_)))} for b_, v in zip(nb, sq)]
    fr = np.geomspace(1e6, 1e9, 100)
    for j, c in zip((10e-12, 1e-12, 0.1e-12), (SEQ[0], SEQ[2], SEQ[4])):
        ax[1].semilogx(fr / 1e6, rx.jitter_snr_db(fr, j), color=c, label=f"{j*1e12:g} ps rms")
    ax[1].set(title="Aperture jitter limit", xlabel="Input frequency (MHz)", ylabel="Signal-to-noise ratio (dB)"); ax[1].legend(loc="upper right", title="Clock jitter", title_fontsize=8)
    out.save(fig, "fig35_quantization_jitter", "Converter range is set by loading as well as by resolution",
             "Left: a full-scale sine follows 6 dB per bit; a noise-like signal must be backed off, and too little back-off leaves clipping that no "
             "resolution can fix. Right: clock jitter caps the ratio at high input frequency whatever the resolution.",
             f"Ideal uniform mid-rise quantiser, {n:,} samples; Gaussian signal for the backed-off cases.", "SIMULATION_VERIFIED")

    # --- phase noise and AGC
    fig, ax = out.figure(1, 2, (10.0, 4.3))
    lw = np.array(cfg["linewidths_hz"], float)
    block = np.arange(1, 1001)
    for l, c in zip(lw, (SEQ[0], SEQ[2], SEQ[4])):
        ax[0].loglog(block, np.degrees(np.sqrt(2 * np.pi * l * block / rate)), color=c, label=f"{l:g} Hz")
        ph = np.stack([ch.wiener_phase_noise(1000, l, rate, rng_for(seed, "pn", l, k)) for k in range(400)])
        pick = np.array([9, 99, 999])
        ax[0].loglog(block[pick], np.degrees(ph[:, pick].std(0)), "o", color=c, mec="white", ms=6)
    ax[0].set(title="Phase wander of a free-running oscillator", xlabel="Symbols since phase reference", ylabel="Rms phase error (degrees)"); ax[0].legend(loc="upper left", title="Linewidth", title_fontsize=8)
    fs = cfg["agc_rate_hz"]; n = int(fs * cfg["agc_duration_s"])
    h = f.rayleigh_process(4 * n, fs, cfg["agc_doppler_hz"], rng_for(seed, "agc"))[:n]
    lvl = h * np.where(np.arange(n) < n // 2, 1.0, 10 ** (-30 / 20))
    t = np.arange(n) / fs * 1e3
    ax[1].plot(t, 20 * np.log10(np.abs(lvl)), color="#c9c9c9", lw=0.9, label="Input")
    for tc, c in zip(cfg["agc_time_constants_s"], (ORANGE, BLUE)):
        step = 1 - np.exp(-1 / (tc * fs))
        y, _ = rx.agc_loop(lvl, step)
        ax[1].plot(t, 20 * np.log10(np.maximum(np.abs(y), 1e-6)), color=c, lw=1.2, label=f"Output, time constant {tc*1e3:g} ms")
        out.results.setdefault("agc_output_std_db", {})[f"{tc*1e3:g}ms"] = float(np.std(20 * np.log10(np.abs(y[n // 4 : n // 2]))))
    ax[1].set(title="Gain control during a 30 dB step", xlabel="Time (ms)", ylabel="Level (dB)", ylim=(-65, 32)); ax[1].legend(loc="lower left")
    out.save(fig, "fig36_phase_noise_agc", "Loop speed decides which variations a receiver tracks",
             "Left: random-walk phase error grows with the square root of time since the last reference. Right: a fast gain loop flattens fading "
             "as well as level steps, erasing amplitude information; a slow one preserves fading but recovers slowly.",
             f"Lorentzian linewidth model, 400 records; logarithmic first-order loop; Rayleigh input with f_d = {cfg['agc_doppler_hz']} Hz and a 30 dB drop at mid-record.",
             "SIMULATION_VERIFIED")


def _ramp():
    from matplotlib.colors import LinearSegmentedColormap
    return LinearSegmentedColormap.from_list("ramp", ["#b6d5f8", "#257de0", "#0e3d7e"])
