"""The SDRplay adapter through its real ctypes binding, against a stand-in library written in C.

These tests show that the program follows the documented interface. They do not show that it works with an RSP1B; that is
the purpose of the hardware checklist."""

import ctypes
import gc
import sys
import threading
import time

import pytest
from rf_bench import wait_for

from gsmr_rf.api import AnalysisConfig, ReceiverConfig, RfError, Severity, Source, State
from gsmr_rf.sources import sdrplay, sdrplay_api
from gsmr_rf.sources.sdrplay import adc_bits, adc_plan, bandwidth_choices, lna_steps, normalise

TONE = 100.25e6


# ---- binding
def test_layouts_of_the_official_header():
    """Sizes and offsets that a C compiler gives for the header of API 3.15 on a 64-bit system."""
    a, ch = sdrplay_api, sdrplay_api.ChannelParams
    assert [ctypes.sizeof(t) for t in (a.Device, a.DevParams, ch, a.DeviceParams, a.ErrorInfo, a.StreamParams, a.EventParams, a.Callbacks)] == [
        96, 64, 144, 24, 1540, 20, 16, 24]  # fmt: skip
    assert [a.Device.tuner.offset, a.Device.valid.offset, a.Device.handle.offset] == [68, 76, 88]
    assert [a.DevParams.fs.offset, a.DevParams.mode.offset, a.DevParams.rsp1a.offset, a.DevParams.duo_ext_ref.offset] == [8, 36, 44, 48]
    tuner, control = ch.tuner.offset, ch.control.offset
    t, c = type(ch().tuner), type(ch().control)
    assert [tuner + t.gain.offset, tuner + t.rf.offset, tuner + t.dc.offset] == [12, 40, 56]
    assert [control, control + c.decimation.offset, control + c.agc.offset, control + c.adsb_mode.offset] == [72, 74, 80, 100]
    assert [ch.rsp1a_bias_t.offset, ch.rsp2.offset, ch.duo.offset, ch.dx_hdr_bandwidth.offset] == [104, 108, 124, 140]


def test_layouts_agree_with_the_compiler_here(mock):
    a, ch = sdrplay_api, sdrplay_api.ChannelParams
    t, c = type(ch().tuner), type(ch().control)
    mine = [ctypes.sizeof(a.Device), a.Device.handle.offset, ctypes.sizeof(a.DevParams), a.DevParams.rsp1a.offset, ctypes.sizeof(ch), t.gain.offset,
            t.rf.offset, ch.control.offset + c.agc.offset, ch.rsp1a_bias_t.offset, ch.dx_hdr_bandwidth.offset, ctypes.sizeof(a.ErrorInfo)]  # fmt: skip
    assert mine == [mock.dll.mock_layout(k) for k in range(len(mine))]


# ---- settings
def test_every_offered_rate_has_a_plan_and_filters():
    for rate in sdrplay.SAMPLE_RATES:
        adc, decimation = adc_plan(rate)
        assert adc == rate * decimation and 2e6 <= adc <= 10.66e6 and decimation in (1, 2, 4, 8, 16, 32)
        assert bandwidth_choices(rate)
    assert bandwidth_choices(2e6) == (200, 300, 600, 1536) and bandwidth_choices(62_500) == (200,) and bandwidth_choices(10e6)[-1] == 8000
    assert [adc_bits(r * 1e6) for r in (2, 6, 7, 9, 10)] == [14, 14, 12, 10, 8]


def test_lna_states_follow_the_frequency():
    assert [len(lna_steps(mhz * 1e6)) for mhz in (0.1, 49, 55, 100, 500, 1500, 2000)] == [7, 7, 10, 10, 10, 9, 9]
    assert normalise(ReceiverConfig(center_hz=10e6, lna_state=9))[0].lna_state == 6


def test_settings_are_brought_into_range():
    wild = ReceiverConfig(center_hz=9e9, sample_rate=1, bandwidth_khz=123, lna_state=99, if_gain_reduction_db=0, agc="X", agc_setpoint_dbfs=5, ppm=1e6)
    c, bandwidth = normalise(wild)
    assert (c.center_hz, c.sample_rate, c.bandwidth_khz, bandwidth) == (2e9, 62_500, 0, 200)
    assert (c.lna_state, c.if_gain_reduction_db, c.agc, c.agc_setpoint_dbfs, c.ppm) == (8, 20, "OFF", -20, 100)


# ---- starting
def test_missing_runtime(bench, tmp_path, monkeypatch):
    b = bench(library=str(tmp_path / "sdrplay_api.dll"))
    b.do("set_source", Source.LIVE_RF, None).do("list_devices").do("start")
    assert b.codes == ["RUNTIME_MISSING"] * 2 and b.devices == []
    assert b.status.state is State.ERROR and b.status.source is Source.LIVE_RF
    time.sleep(0.2)
    b.pump()
    assert not b.frames and not b.rows  # no other data in place of the missing device

    monkeypatch.setattr(sdrplay_api, "candidate_paths", list)
    b = bench()
    b.do("list_devices")
    assert b.codes == ["RUNTIME_MISSING"]


def test_file_that_is_no_library(bench, tmp_path):
    path = tmp_path / "sdrplay_api.dll"
    path.write_bytes(b"not a library")
    b = bench(library=str(path))
    b.do("set_source", Source.LIVE_RF, None).do("start")
    assert b.codes == ["RUNTIME_LOAD_FAILED"]


def test_enumeration(live, mock):
    live.do("list_devices")
    (d,) = live.devices
    assert (d.serial, d.model, d.supported, d.in_use) == ("MOCK000001", "RSP1B", True, False)
    assert not mock.state("opened")  # closed again, so that other programs are not disturbed
    live.do("start").do("list_devices")
    assert [d.in_use for d in live.devices] == [True]
    live.do("stop")
    mock.dll.mock_plug(0)
    live.do("list_devices")
    assert live.devices == []


@pytest.mark.parametrize(("prepare", "code"), [
    (lambda m: m.dll.mock_plug(0), "NO_DEVICE"),
    (lambda m: m.dll.mock_device(6, 1, 1), "NO_DEVICE"),  # used by another program
    (lambda m: m.dll.mock_device(6, 0, 0), "DEVICE_NOT_READY"),
    (lambda m: m.dll.mock_device(3, 1, 0), "DEVICE_UNSUPPORTED"),
    (lambda m: m.dll.mock_version(3.14), "API_VERSION"),
    (lambda m: m.dll.mock_version(3.16), "API_VERSION"),
    (lambda m: m.fail("Open"), "SERVICE_NOT_RESPONDING"),
    (lambda m: m.fail("List", 14), "SERVICE_NOT_RESPONDING"),
    (lambda m: m.fail("Select"), "DEVICE_BUSY"),
    (lambda m: m.fail("Params"), "INIT_FAILED"),
    (lambda m: m.fail("Init", 7), "INIT_FAILED"),
])  # fmt: skip
def test_failures_at_the_start(live, mock, prepare, code):
    prepare(mock)
    live.do("start")
    assert live.codes == [code] and live.status.state is State.ERROR and live.status.source is Source.LIVE_RF
    assert not any(mock.state(s) for s in ("opened", "selected", "running", "locked"))
    if code == "INIT_FAILED" and mock.calls("Init"):
        assert "HwError" in live.notes[-1].detail and "mock message" in live.notes[-1].detail
    assert not live.frames
    mock.dll.mock_reset()  # the cause is gone: the next attempt works
    live.do("start")
    assert live.status.state is State.STREAMING


def test_newer_api_only_when_allowed(mock, bench):
    mock.dll.mock_version(3.16)
    b = bench(library=mock.path, allow_untested_api=True)
    b.do("set_source", Source.LIVE_RF, None).do("start")
    assert b.status.driver.api_version == "3.16"


def test_chosen_serial_number_is_respected(live, mock):
    live.do("set_source", Source.LIVE_RF, "OTHER").do("start")
    assert live.codes == ["DEVICE_NOT_FOUND"]
    live.do("set_source", Source.LIVE_RF, "MOCK000001").do("start")
    assert live.status.state is State.STREAMING


# ---- measuring
def test_streaming_measures_the_tone(live, mock):
    live.do("start")
    f = live.fresh(12)[-1]
    m = f.meta
    assert (m.source, m.origin, m.device, m.measured, m.calibrated) == (Source.LIVE_RF, Source.LIVE_RF, "RSP1B MOCK000001", True, False)
    assert f.measurements.peak_hz == pytest.approx(TONE, abs=5) and f.measurements.peak_db == pytest.approx(-20, abs=0.1)
    assert abs(m.time_utc - time.time()) < 0.5 and m.system_gain_db == 40
    assert mock.state("bias_t") == 0  # the stand-in starts with 1
    assert live.performance.lost == 0


def test_life_cycle_is_repeatable_and_releases_everything(live, mock):
    for n in range(1, 6):
        live.do("start").do("start")  # the second start changes nothing
        live.fresh(2)
        live.do("stop").do("stop")
        assert not any(mock.state(s) for s in ("opened", "selected", "running", "locked"))
        assert [mock.calls(c) for c in ("Open", "Select", "Init", "Uninit", "Release", "Close")] == [n] * 6
    live.frames.clear()
    time.sleep(0.1)
    live.pump()
    assert not live.frames and live.status.state is State.STOPPED and not live.codes


def test_frequency_change_is_applied_and_labels_are_right(live, mock):
    live.do("start").fresh(3)
    for center in (100.6e6, 99.7e6, 100.1e6):
        live.do("set_receiver", ReceiverConfig(center_hz=center))
        assert mock.dll.mock_tuned() == center
        for f in live.fresh(4, lambda f, c=center: f.meta.center_hz == c):
            assert f.measurements.peak_hz == pytest.approx(TONE, abs=30)  # not one frame has old samples under the new label
    assert mock.calls("Init") == 1 and live.status.receiver.center_hz == 100.1e6


def test_frequency_change_without_the_flag_of_the_driver(live, mock):
    mock.dll.mock_counting(0, 1)
    live.do("start").fresh(2)
    live.do("set_receiver", ReceiverConfig(center_hz=100.5e6))
    f = live.fresh(3, lambda f: f.meta.center_hz == 100.5e6)[0]
    assert f.measurements.peak_hz == pytest.approx(TONE, abs=30)
    live.until(lambda: live.performance.discarded_settling > 0.2 * 2e6)


def test_gain_changes(live, mock):
    live.do("start")
    before = live.fresh(4)[-1].measurements.peak_db
    live.do("set_receiver", ReceiverConfig(if_gain_reduction_db=50))
    f = live.fresh(12)[-1]
    assert f.measurements.peak_db == pytest.approx(before - 10, abs=0.2) and f.meta.gain_reduction_db == 50
    assert mock.state("flags") == sdrplay_api.UPDATE_GAIN
    live.do("set_receiver", ReceiverConfig(if_gain_reduction_db=50, lna_state=6))
    f = live.fresh(12)[-1]
    assert f.measurements.peak_db == pytest.approx(before - 22, abs=0.2) and (f.meta.lna_state, mock.state("lna")) == (6, 6)


def test_agc(live, mock):
    live.do("start").do("set_receiver", ReceiverConfig(agc="50HZ", agc_setpoint_dbfs=-35))
    assert mock.state("agc") == 2 and mock.state("flags") & sdrplay_api.UPDATE_AGC
    mock.dll.mock_event(sdrplay_api.EVENT_GAIN, 0)
    live.until(lambda: any(f.meta.gain_reduction_db == 45 and f.meta.system_gain_db == 33.5 for f in live.frames))
    live.do("set_receiver", ReceiverConfig(agc="OFF", if_gain_reduction_db=40))
    assert (mock.state("agc"), mock.state("gain_reduction")) == (0, 40) and mock.state("flags") & sdrplay_api.UPDATE_GAIN


def test_rate_filter_and_notch(live, mock):
    live.do("start").fresh(2)
    for rate, bandwidth, decimation in ((250e3, 200, 8), (5e6, 5000, 1), (2e6, 1536, 1)):
        live.do("set_receiver", ReceiverConfig(sample_rate=rate, center_hz=100.2e6))
        f = live.fresh(3, lambda f, r=rate: f.meta.sample_rate == r)[-1]
        assert f.measurements.peak_hz == pytest.approx(TONE, abs=30)
        assert (mock.state("bandwidth"), mock.state("decimation"), f.meta.bandwidth_khz) == (bandwidth, decimation, bandwidth)
    live.do("set_receiver", ReceiverConfig(center_hz=100.2e6, bandwidth_khz=600, rf_notch=True))
    assert (mock.state("bandwidth"), mock.state("rf_notch")) == (600, 1)
    live.do("set_receiver", ReceiverConfig(center_hz=100.2e6, bandwidth_khz=600, rf_notch=False))
    assert mock.state("flags") == sdrplay_api.UPDATE_RF_NOTCH


def test_refused_change_keeps_the_earlier_setting(live, mock):
    live.do("start").fresh(2)
    mock.fail("Update", 5)
    live.do("set_receiver", ReceiverConfig(center_hz=100.5e6))
    assert live.codes == ["UPDATE_FAILED"] and live.status.receiver.center_hz == 100e6
    assert all(f.meta.center_hz == 100e6 for f in live.fresh(4))


def test_adjusted_settings_are_reported(live):
    live.do("start").do("set_receiver", ReceiverConfig(center_hz=10e6, lna_state=9))
    assert live.codes == ["SETTINGS_ADJUSTED"] and live.notes[-1].params == {"settings": "lna_state"} and live.status.receiver.lna_state == 6


# ---- lost samples
@pytest.mark.parametrize("before_decimation", [0, 1])
@pytest.mark.parametrize("rate", [2e6, 500e3])
def test_samples_lost_before_the_callback_are_counted(live, mock, before_decimation, rate):
    mock.dll.mock_counting(before_decimation, 0)
    live.do("set_receiver", ReceiverConfig(sample_rate=rate)).do("start").fresh(3)
    live.until(lambda: live.performance and live.performance.samples_received > 20_000)
    assert live.performance.lost_before_host == 0
    mock.dll.mock_skip(12_345)
    live.until(lambda: live.performance.lost_before_host)
    assert live.performance.lost_before_host == 12_345
    assert any(f.meta.incomplete for f in live.frames)


def test_full_buffer_is_counted_reported_and_recovers(mock, bench):
    b = bench(library=mock.path, ring_samples=1 << 17)
    b.do("set_source", Source.LIVE_RF, None).do("start").fresh(3)
    with b.engine._processor_lock:  # the analysis stands still
        time.sleep(0.5)
    b.until(lambda: "BUFFER_OVERFLOW" in b.codes)
    b.until(lambda: b.performance and b.performance.lost_buffer_full > 100_000)
    assert any(f.meta.incomplete for f in b.until(lambda: b.frames))
    f = b.fresh(12)[-1]
    assert not f.meta.incomplete and f.measurements.peak_hz == pytest.approx(TONE, abs=30)
    assert b.status.state is State.STREAMING and b.performance.buffer_peak <= 1


def test_overload_is_shown_and_acknowledged(live, mock):
    live.do("start").fresh(1)
    mock.dll.mock_event(sdrplay_api.EVENT_OVERLOAD, 0)
    live.until(lambda: "OVERLOAD" in live.codes)
    assert mock.state("flags") == sdrplay_api.UPDATE_OVERLOAD_ACK and live.fresh(2)[-1].meta.overload
    mock.dll.mock_event(sdrplay_api.EVENT_OVERLOAD, 1)
    live.until(lambda: "OVERLOAD_ENDED" in live.codes)
    assert not live.fresh(3)[-1].meta.overload


# ---- disconnect
@pytest.mark.parametrize("how", ["removed", "failure", "silence"])
def test_disconnect_and_reconnect(live, mock, how):
    live.do("start").fresh(2)
    if how == "silence":
        mock.dll.mock_mute(1)
    else:
        mock.dll.mock_event(sdrplay_api.EVENT_REMOVED if how == "removed" else sdrplay_api.EVENT_FAILURE, 0)
    mock.dll.mock_plug(0)
    live.until(lambda: live.status.state is State.RECONNECTING)
    assert live.codes == ["DEVICE_LOST"] and live.notes[0].severity is Severity.ERROR and live.status.source is Source.LIVE_RF
    assert not mock.state("selected")
    live.frames.clear()
    live.until(lambda: live.status.reconnect_attempts >= 1)
    assert not live.frames  # nothing is shown in place of the lost device
    mock.dll.mock_mute(0)
    mock.dll.mock_plug(1)
    live.until(lambda: live.status.state is State.STREAMING)
    f = live.fresh(3)[-1]
    assert f.meta.origin is Source.LIVE_RF and f.measurements.peak_hz == pytest.approx(TONE, abs=30) and "RECONNECTED" in live.codes


def test_stop_while_waiting_for_the_device(live, mock):
    live.do("start").fresh(1)
    mock.dll.mock_event(sdrplay_api.EVENT_REMOVED, 0)
    mock.dll.mock_plug(0)
    live.until(lambda: live.status.state is State.RECONNECTING)
    live.do("stop")
    mock.dll.mock_plug(1)
    time.sleep(1.2)
    live.pump()
    assert live.status.state is State.STOPPED and not mock.state("opened")


def test_disconnect_while_rate_changes(live, mock):
    live.do("start").fresh(1)
    mock.fail("Init", 7)
    live.do("set_receiver", ReceiverConfig(sample_rate=5e6))
    assert live.status.state is State.RECONNECTING and "DEVICE_LOST" in live.codes
    mock.fail("Init", 0)
    live.until(lambda: live.status.state is State.STREAMING)


def test_shutdown_with_errors_from_the_library(live, mock):
    live.do("start").fresh(1)
    for name in ("Uninit", "Release", "Close"):
        mock.fail(name)
    live.engine.close()
    assert not mock.state("running") and live.engine.state is State.STOPPED


# ---- load
def test_shutdown_leaves_no_threads(live):
    before = threading.active_count()
    live.do("start").fresh(2)
    live.do("stop")
    wait_for(lambda: threading.active_count() <= before, what="threads")


def test_a_crash_of_the_library_does_not_reach_the_application(mock):
    """The engine process is killed in the middle of a stream. The application continues."""
    from gsmr_rf.client import RfClient

    c = RfClient(library=mock.path)
    try:
        c.set_source(Source.LIVE_RF)
        c.start()
        wait_for(lambda: c.poll().spectrum, 20, "frame")
        c._worker.kill()
        wait_for(lambda: any(n.code == "ENGINE_LOST" for n in c.poll().notifications), 20, "report")
        assert c.status.source is Source.LIVE_RF and c.status.state is State.ERROR
        c.start()
        assert wait_for(lambda: c.poll().spectrum, 20, "frame").meta.origin is Source.LIVE_RF
    finally:
        assert c.close()


def test_memory_stays_constant(mock):
    """A short form of tools/soak.py: 5 MS/s, faster than real time, with changes of settings."""
    from gsmr_rf.client import RfClient

    mock.dll.mock_reset()
    c = RfClient(library=mock.path)
    used = []
    try:
        c.set_source(Source.LIVE_RF)
        c.set_receiver(ReceiverConfig(sample_rate=5e6))
        c.start()
        begun = time.perf_counter()
        step = 0
        while (t := time.perf_counter() - begun) < 14:
            u = c.poll()
            if u.performance:
                used.append((t, u.performance.engine_memory_mb))
            if t > step:
                step += 1
                c.set_receiver(ReceiverConfig(sample_rate=5e6, center_hz=100e6 + step * 1e4))
                c.set_analysis(AnalysisConfig(fft_size=(1024, 65536, 4096)[step % 3]))
            time.sleep(0.02)
    finally:
        assert c.close()
    early = [m for t, m in used if 5 < t < 9.5]
    late = [m for t, m in used if t >= 9.5]
    assert max(late) < max(early) + 8


def test_error_type():
    e = RfError("X", "why", a=1)
    assert str(e) == "X: why" and e.params == {"a": 1}


def test_gain_and_frequency_in_one_change(live, mock):
    live.do("start").fresh(3)
    for n in range(4):
        center, reduction = (100.5e6, 50) if n % 2 == 0 else (100e6, 40)
        live.do("set_receiver", ReceiverConfig(center_hz=center, if_gain_reduction_db=reduction))
        for f in live.fresh(4, lambda f, c=center: f.meta.center_hz == c):
            assert f.measurements.peak_hz == pytest.approx(TONE, abs=30)
            assert f.measurements.peak_db == pytest.approx(20 - reduction, abs=0.2) and f.meta.gain_reduction_db == reduction


def test_a_temporary_update_error_is_not_shown_to_the_user(live, mock):
    live.do("start").fresh(2)
    mock.fail("Update", 5, times=2)
    live.do("set_receiver", ReceiverConfig(center_hz=100.5e6))
    assert live.codes == [] and mock.dll.mock_tuned() == 100.5e6 and live.status.receiver.center_hz == 100.5e6


def test_a_lasting_hardware_error_is_reported_at_once(live, mock):
    live.do("start").fresh(2)
    before = mock.calls("Update")
    mock.fail("Update", 7)
    live.do("set_receiver", ReceiverConfig(if_gain_reduction_db=50))
    assert live.codes == ["UPDATE_FAILED"] and mock.calls("Update") == before + 1 and live.status.receiver.if_gain_reduction_db == 40


def test_a_failed_acknowledgement_does_not_stop_the_measurement(live, mock):
    live.do("start").fresh(1)
    mock.fail("Update", 1)
    mock.dll.mock_event(sdrplay_api.EVENT_OVERLOAD, 0)
    live.until(lambda: "OVERLOAD" in live.codes)
    live.fresh(3)
    assert live.status.state is State.STREAMING
    mock.fail("Update", 0)
    live.until(lambda: mock.state("flags") == sdrplay_api.UPDATE_OVERLOAD_ACK)  # it was repeated


def test_no_object_stays_behind_for_a_frame_or_a_block_of_samples(live, mock):
    """Counting objects finds a leak that the size of the process would hide: one per frame would be more than 500 here."""
    mock.dll.mock_speed(4)
    live.do("set_analysis", AnalysisConfig(fft_size=1024, frame_rate=60)).do("start")

    def count(frames):
        end = live.engine.frames + frames
        while live.engine.frames < end:
            live.pump()
            for collected in (live.frames, live.rows, live.notes):
                collected.clear()
            time.sleep(0.002)
        gc.collect()
        return sys.getallocatedblocks()

    before = count(1000)  # caches and queues fill first
    assert count(600) - before < 300
