"""Spectrum estimation and measurements against known signals."""

import numpy as np
import pytest

from gsmr_rf import dsp, measure
from gsmr_rf.api import AnalysisConfig, Source
from gsmr_rf.processor import Processor, StreamInfo
from gsmr_rf.ring import Ring

RATE = 2e6
rng = np.random.default_rng(7)


def tone(hz, level_db, n, rate=RATE):
    return 10 ** (level_db / 20) * np.exp(2j * np.pi * hz / rate * np.arange(n))


def noise(level_db, n):
    return 10 ** (level_db / 20) * (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2)


def run(z, rate=RATE, center=0.0, bandwidth=0, block=5000, **config):
    """The frames for a signal, through the same path as real samples."""
    ring = Ring(1 << 21)
    p = Processor(ring, AnalysisConfig(**config))
    ring.mark(StreamInfo(Source.SIMULATION, "test", center, rate, bandwidth))
    i, q = (np.round(np.clip(x * 32768, -32768, 32767)).astype(np.int16) for x in (z.real, z.imag))
    frames = []
    for k in range(0, len(z), block):
        ring.push(i[k : k + block], q[k : k + block])
        while ring.available >= p.config.fft_size and (r := p.step()) is not False:
            if r:
                frames.append(r)
    return frames, p


@pytest.mark.parametrize("name", dsp.WINDOWS)
def test_transform_agrees_with_the_definition(name):
    """A direct sum of the Fourier series, without any FFT, gives the same powers."""
    n = 256
    z = (tone(3.3e5, -10, n) + noise(-30, n)).astype(np.complex64)
    w = dsp.window(name, n).astype(float)
    k = np.arange(n)
    direct = np.abs(np.exp(-2j * np.pi * np.outer(k, k) / n) @ (z * w)) ** 2 / w.sum() ** 2
    assert np.allclose(dsp.power_spectra(z, name, n, n)[0], direct, rtol=1e-3, atol=1e-9)


@pytest.mark.parametrize(("name", "expected"), [("rectangular", 1.0), ("hann", 1.5), ("hamming", 1.363), ("blackman", 1.727), ("blackman-harris", 2.004), ("flat-top", 3.770)])
def test_noise_bandwidth_of_the_windows(name, expected):
    assert dsp.enbw(name, 4096) == pytest.approx(expected, abs=0.002)


@pytest.mark.parametrize("name", dsp.WINDOWS)
@pytest.mark.parametrize("size", [256, 4096, 65536])
def test_full_scale_tone_is_zero_dbfs(name, size):
    z = tone(RATE / 8, 0, size).astype(np.complex64)
    assert dsp.db(dsp.power_spectra(z, name, size, size)[0].max()) == pytest.approx(0, abs=0.01)


@pytest.mark.parametrize(("name", "bins", "level"), [("hann", 0.03, 0.35), ("blackman-harris", 0.02, 0.1), ("flat-top", 0.4, 0.02)])
def test_frequency_and_level_of_a_tone_between_bins(name, bins, level):
    size = 4096
    for part in np.linspace(-0.5, 0.5, 11):
        hz = (700 + part) * RATE / size
        r = run(tone(hz, -20, 300_000) + noise(-70, 300_000), window=name, averages=1, fft_size=size)[0][-1].spectrum
        assert abs(r.measurements.peak_hz - hz) < bins * RATE / size
        assert abs(r.measurements.peak_db + 20) < level


def test_the_centre_frequency_is_added():
    r = run(tone(-250e3, -20, 200_000), center=868e6)[0][-1].spectrum
    assert r.measurements.peak_hz == pytest.approx(868e6 - 250e3, abs=20)
    f = r.meta.frequencies()
    assert (f[0], f[r.meta.fft_size // 2]) == (868e6 - RATE / 2, 868e6)


@pytest.mark.parametrize("size", [256, 1024, 8192])
@pytest.mark.parametrize("averages", [1, 16])
@pytest.mark.parametrize("name", ["rectangular", "hann", "blackman-harris"])
def test_noise_floor_with_and_without_signals(size, averages, name):
    n = 1_000_000
    for signals in (0, sum(tone(f, -25, n) for f in np.arange(-0.7e6, 0.75e6, 1e5))):
        if name == "rectangular" and np.any(signals):
            continue  # its side lobes cover the noise, which is a property of the window
        z = noise(-50, n) + signals
        r = run(z, fft_size=size, averages=averages, window=name)[0][-1].spectrum
        expected = -50 - 10 * np.log10(size) + 10 * np.log10(dsp.enbw(name, size))
        assert r.measurements.noise_floor_db == pytest.approx(expected, abs=0.6)
        assert r.measurements.noise_density_db == pytest.approx(-50 - 10 * np.log10(RATE), abs=0.6)


def test_noise_floor_when_half_of_the_band_is_occupied():
    n = 1_000_000
    f = np.fft.fftfreq(n)
    wide = np.fft.ifft(np.where(np.abs(f) < 0.2, np.fft.fft(noise(-20, n)), 0))  # 1.0 of the 1.6 MHz that are looked at
    r = run(wide * 0.5 + noise(-60, n), averages=16)[0][-1].spectrum
    expected = -60 - 10 * np.log10(4096) + 10 * np.log10(dsp.enbw("blackman-harris", 4096))
    assert r.measurements.noise_floor_db == pytest.approx(expected, abs=1.0)


def test_total_power_and_band_power():
    n = 400_000
    z = tone(1e5, -20, n) + tone(-4e5, -23, n) + noise(-40, n)
    r = run(z)[0][-1].spectrum
    assert r.measurements.total_power_db == pytest.approx(10 * np.log10(np.mean(np.abs(z) ** 2)), abs=0.05)
    c = measure.cursors(r, 5e4, 1.5e5)
    assert c.band_power_db == pytest.approx(-20, abs=0.05)
    assert c.delta_hz == 1e5


@pytest.mark.parametrize("width", [50e3, 200e3, 700e3])
@pytest.mark.parametrize("snr", [15, 40])
def test_occupied_bandwidth_of_a_flat_band(width, snr):
    """99 % of the power of a flat spectrum lies in 99 % of its width."""
    n = 1_000_000
    shape = np.abs(np.fft.fftfreq(n, 1 / RATE) - 1e5) < width / 2
    z = np.fft.ifft(np.where(shape, np.fft.fft(noise(0, n)), 0)) * 0.1
    z += noise(-20 - snr, n)
    r = run(z, averages=20)[0][-1].spectrum.measurements
    assert r.obw_hz == pytest.approx(0.99 * width, abs=0.02 * width + 1000)
    assert (r.obw_low_hz + r.obw_high_hz) / 2 == pytest.approx(1e5, abs=2000)


def test_occupied_bandwidth_is_not_invented_from_noise():
    frames = run(noise(-40, 1_500_000), averages=8)[0]
    assert sum(f.spectrum.measurements.obw_hz is not None for f in frames[8:]) == 0


def test_range_limits_peak_and_bandwidth():
    z = tone(3e5, -10, 300_000) + tone(-3e5, -30, 300_000) + noise(-70, 300_000)
    assert run(z)[0][-1].spectrum.measurements.peak_hz == pytest.approx(3e5, abs=30)
    r = run(z, span_hz=(-4e5, -2e5))[0][-1].spectrum.measurements
    assert r.peak_hz == pytest.approx(-3e5, abs=30)
    assert r.obw_hz < 5000


def test_averaging_reduces_the_scatter_and_peak_hold_only_rises():
    z = noise(-40, 2_000_000)
    single, many = (run(z, averages=a, fft_size=1024)[0] for a in (1, 20))
    assert np.std(many[-1].spectrum.trace_db) < 0.35 * np.std(single[-1].spectrum.trace_db)
    holds = [f.spectrum.peak_hold_db for f in many]
    assert all((b >= a).all() for a, b in zip(holds, holds[1:], strict=False))
    assert (holds[-1] >= many[-1].spectrum.trace_db).all()


def test_peak_hold_keeps_a_short_burst():
    z = noise(-60, 1_000_000)
    z[300_000:304_096] += tone(2e5, -10, 4096)
    frames, p = run(z, averages=1, fft_size=1024)
    k = 512 + round(2e5 / RATE * 1024)
    assert frames[-1].spectrum.peak_hold_db[k - 1 : k + 2].max() > -12
    assert frames[-1].spectrum.trace_db[k] < -70
    p.reset_hold()
    assert p._hold is None


def test_overlap_analyses_short_events_better():
    """With an overlap of 50 % no sample is only at the weak edge of a window."""
    assert run(tone(1e5, -20, 100_000), overlap=0.0)[0][-1].spectrum.meta.ffts * 1.9 < run(tone(1e5, -20, 100_000), overlap=0.5)[0][-1].spectrum.meta.ffts


def test_waterfall_line_is_narrow_and_keeps_peaks():
    r = run(tone(123_456, -20, 400_000) + noise(-60, 400_000), fft_size=65536)[0][-1]
    assert len(r.spectrum.trace_db) == 65536 and len(r.waterfall.row_db) == 2048
    assert r.waterfall.row_db.max() == pytest.approx(-20, abs=1)
    assert np.argmax(r.waterfall.row_db) == pytest.approx((123_456 / RATE + 0.5) * 2048, abs=1)


def test_clipping_is_reported():
    assert run(tone(1e5, 3, 100_000))[0][-1].spectrum.meta.clipping
    assert not run(tone(1e5, -1, 100_000))[0][-1].spectrum.meta.clipping


def test_markers():
    r = run(tone(2e5, -20, 200_000) + tone(-1e5, -35, 200_000) + noise(-70, 200_000), center=1e6)[0][-1].spectrum
    assert measure.marker(r, 1.2e6).level_db == pytest.approx(-20, abs=1)
    assert measure.marker(r, 5e6) is None and measure.cursors(r, 5e6, 6e6) is None
    top, near = measure.marker_to_peak(r), measure.marker_to_peak(r, 0.905e6, 40e3)
    assert (top.frequency_hz, near.frequency_hz) == (pytest.approx(1.2e6, abs=20), pytest.approx(0.9e6, abs=20))
    assert near.level_db == pytest.approx(-35, abs=0.2)


def test_results_never_claim_calibration():
    m = run(tone(1e5, -20, 100_000))[0][-1].spectrum.meta
    assert m.unit == "dBFS" and m.calibrated is False and m.measured is False
