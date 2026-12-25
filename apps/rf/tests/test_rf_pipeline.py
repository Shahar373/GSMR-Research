"""Buffer, analysis steps, recordings, contract and texts, without a device."""

import ast
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pytest
from rf_bench import APP

from gsmr_rf import api, texts
from gsmr_rf.api import AnalysisConfig, Notification, ReceiverConfig, RfError, Severity, Source, State
from gsmr_rf.processor import Processor, StreamInfo
from gsmr_rf.recording import MAGIC, Recorder, Recording
from gsmr_rf.ring import Ring


def ramp(start, n):
    x = np.arange(start, start + n)
    return (x % 30000).astype(np.int16), (-(x % 30000)).astype(np.int16)


INFO = StreamInfo(Source.SIMULATION, "test", 1e6, 1e6, 600)


# ---- ring
def test_ring_returns_the_samples_in_order_across_its_end():
    ring, read = Ring(1000), 0
    for k in range(50):
        assert ring.push(*ramp(k * 333, 333))
        n, _ = ring.segment()
        i, q = ring.copy(n)
        want = ramp(read, n)
        assert (i == want[0]).all() and (q == want[1]).all()
        ring.advance(n)
        read += n
    assert read == 50 * 333 and ring.overflow == 0


def test_full_ring_drops_the_new_block_counts_it_and_marks_the_gap():
    ring = Ring(1000)
    assert ring.push(*ramp(0, 900))
    assert not ring.push(*ramp(900, 200))
    assert not ring.push(*ramp(1100, 200))
    assert (ring.overflow, ring.overflow_events, ring.available) == (400, 2, 900)
    ring.advance(900)
    ring.push(*ramp(1300, 100))
    assert ring.segment() == (100, [None])  # the reader learns that samples are missing here
    assert ring.copy(1)[0][0] == 1300


def test_reader_does_not_cross_a_mark():
    ring = Ring(1000)
    ring.push(*ramp(0, 100))
    ring.mark("new")
    ring.push(*ramp(0, 50))
    assert ring.segment() == (100, [])
    ring.advance(100)
    assert ring.segment() == (50, ["new"])


def test_ring_with_two_threads():
    ring, total, bad = Ring(50_000), 3_000_000, []

    def write():
        at = 0
        while at < total:
            if ring.capacity - ring.available >= 1008:
                ring.push(*ramp(at, 1008))
                at += 1008

    t = threading.Thread(target=write)
    t.start()
    read = 0
    while read < total:
        n, _ = ring.segment()
        i, _ = ring.copy(n)
        if n and (i != ramp(read, n)[0]).any():
            bad.append(read)
        ring.advance(n)
        read += n
    t.join()
    assert not bad and ring.overflow == 0


# ---- processor
def feed(ring, n, level=1000):
    x = np.full(n, level, np.int16)
    ring.push(x, x)


def drain(p):
    out = []
    for _ in range(1000):
        if r := p.step():
            out.append(r)
        elif p.ring.available < p.config.fft_size:
            break
    return out


def test_a_slow_analysis_leaves_out_old_samples_and_says_so():
    ring = Ring(1 << 20)
    p = Processor(ring, AnalysisConfig(fft_size=1024, frame_rate=60))
    ring.mark(INFO)
    feed(ring, 900_000)
    frames = drain(p)
    assert p.skipped > 700_000
    assert frames[0].spectrum.meta.incomplete and not frames[-1].spectrum.meta.incomplete
    used = sum(f.spectrum.meta.ffts for f in frames) * p.hop
    assert used + p.skipped == pytest.approx(900_000, abs=20_000)


def test_new_tuning_starts_a_new_average_and_frames_never_mix():
    ring = Ring(1 << 20)
    p = Processor(ring, AnalysisConfig(fft_size=1024, averages=50))
    ring.mark(INFO)
    feed(ring, 200_000, 10_000)
    other = StreamInfo(Source.SIMULATION, "test", 5e6, 1e6, 600)
    ring.mark(other)
    feed(ring, 200_000, 100)
    frames = drain(p)
    centers = [f.spectrum.meta.center_hz for f in frames]
    assert centers == sorted(centers) and set(centers) == {1e6, 5e6}
    first = next(f.spectrum for f in frames if f.spectrum.meta.center_hz == 5e6)
    assert first.trace_db.max() == pytest.approx(20 * np.log10(100 * np.sqrt(2) / 32768), abs=0.1)  # nothing of the strong signal
    assert first.peak_hold_db.max() < -40 and first.meta.averages == 1


def test_changes_of_the_analysis_while_running():
    ring = Ring(1 << 20)
    p = Processor(ring, AnalysisConfig(fft_size=1024))
    ring.mark(INFO)
    for config in (AnalysisConfig(fft_size=8192), AnalysisConfig(fft_size=256, overlap=0.75), AnalysisConfig(fft_size=1000, window="nonsense", averages=0, overlap=3)):
        p.configure(config)
        feed(ring, 100_000)
        frames = drain(p)
        assert frames and len(frames[-1].spectrum.trace_db) == p.config.fft_size
    assert (p.config.fft_size, p.config.window, p.config.averages, p.config.overlap) == (1024, "blackman-harris", 1, 0.75)


# ---- engine with the generator, and replay
def test_simulation_is_labelled_in_every_frame(bench):
    b = bench()
    b.do("set_source", Source.SIMULATION).do("start")
    frames = b.fresh(5)
    assert b.status.state is State.STREAMING
    assert all(f.meta.source is f.meta.origin is Source.SIMULATION and not f.meta.measured for f in frames)
    assert all(r.meta.source is Source.SIMULATION for r in b.rows)
    b.do("stop")
    assert b.status.state is State.STOPPED


def test_recording_and_replay(bench, tmp_path):
    path = tmp_path / "a.rfrec"
    b = bench()
    b.do("start_recording", str(path))
    assert b.codes == ["RECORDING_FAILED"]  # nothing runs yet
    b.do("start").do("start_recording", str(path))
    b.until(lambda: b.engine.recorder.written >= 8)
    b.do("stop")
    assert b.codes[-1] == "RECORDING_SAVED"
    stored = list(Recording(path))
    assert len(stored) >= 8 and b"contains_samples" in path.read_bytes()[:400]

    b.do("set_source", Source.REPLAY, str(path)).do("start")
    b.frames.clear()
    b.until(lambda: "REPLAY_END" in b.codes)
    assert b.status.state is State.STOPPED
    for f in b.frames:
        assert f.meta.source is Source.REPLAY and f.meta.origin is Source.SIMULATION and not f.meta.measured
        same = next(s for s in stored if s.meta.sequence == f.meta.sequence)
        assert np.array_equal(f.trace_db, same.trace_db) and f.measurements == same.measurements


def test_damaged_recordings(bench, tmp_path):
    path = tmp_path / "a.rfrec"
    b = bench()
    b.do("start").do("start_recording", str(path))
    b.until(lambda: b.engine.recorder.written >= 4)
    b.do("stop")
    data = path.read_bytes()
    whole = len(list(Recording(path)))
    path.write_bytes(data[:-100])
    assert len(list(Recording(path))) == whole - 1  # cut off: the complete part is used
    head = len(MAGIC) + data[len(MAGIC) :].index(b"\n") + 1
    for bad in (b"", b"other file\n", MAGIC, MAGIC + b"{}\n", MAGIC + b"[1]\n", data[:head] + b"\xff" * 5000):
        path.write_bytes(bad)
        b.notes.clear()
        b.do("set_source", Source.REPLAY, str(path)).do("start")
        b.until(lambda: "REPLAY_FILE" in b.codes, what=repr(bad[:20]))
        assert b.status.state is State.ERROR and not b.frames[len(b.frames) :]


def test_recording_stops_at_its_limit_and_never_overwrites(bench, tmp_path):
    b = bench()
    frame = b.do("start").fresh(1)[0]
    r = Recorder(tmp_path / "a.rfrec", Source.SIMULATION, limit=40_000)
    for _ in range(20):
        r.add(frame)
    r.close()
    assert r.error == "limit" and r.path.stat().st_size <= 40_000
    with pytest.raises(RfError):
        Recorder(tmp_path / "a.rfrec", Source.SIMULATION)


def test_missing_replay_file_starts_nothing_else(bench, tmp_path):
    b = bench()
    b.do("set_source", Source.REPLAY, str(tmp_path / "none.rfrec")).do("start")
    assert b.status.state is State.ERROR and b.status.source is Source.REPLAY and not b.frames


# ---- client
@pytest.mark.parametrize("isolated", [False, True])
def test_client(isolated, tmp_path):
    from gsmr_rf.client import RfClient

    c = RfClient(isolated=isolated, log=str(tmp_path / "engine.log"))
    try:
        assert c.poll().spectrum is None and c._worker is None  # nothing starts by itself
        c.set_source(Source.SIMULATION)
        c.set_receiver(ReceiverConfig(center_hz=433e6))
        c.start()
        seen = []
        end = time.perf_counter() + 20
        while len(seen) < 5 and time.perf_counter() < end:
            u = c.poll()
            seen += [u.spectrum] if u.spectrum else []
            time.sleep(0.01)
        assert len(seen) == 5 and seen[-1].meta.center_hz == 433e6 and c.status.state is State.STREAMING
    finally:
        assert c.close()


def test_an_application_that_does_not_read_gets_current_data_later(tmp_path):
    """The engine must not wait for a window that hangs, and memory must stay limited."""
    from gsmr_rf.client import MAX_ROWS, RfClient

    c = RfClient(isolated=True)
    try:
        c.set_analysis(AnalysisConfig(fft_size=65536, frame_rate=60))
        c.set_receiver(ReceiverConfig(sample_rate=8e6))
        c.start()
        while c.poll().spectrum is None:
            time.sleep(0.01)
        time.sleep(3)
        u = c.poll()
        assert len(u.waterfall) <= MAX_ROWS and time.time() - u.spectrum.meta.time_utc < 0.5
        assert c.frames_replaced > 50
        assert u.performance.lost == 0
    finally:
        assert c.close()


def test_lost_engine_is_reported_and_can_be_started_again():
    from gsmr_rf.client import RfClient

    c = RfClient(isolated=True)

    def until(condition):
        end = time.perf_counter() + 20
        while time.perf_counter() < end:
            if condition(u := c.poll()):
                return u
            time.sleep(0.01)
        raise AssertionError("timeout")

    try:
        c.start()
        until(lambda u: u.spectrum)
        c._worker.kill()
        u = until(lambda u: u.notifications)
        assert u.notifications[-1].code == "ENGINE_LOST" and c.status.state is State.ERROR
        c.start()
        until(lambda u: u.spectrum)
    finally:
        assert c.close()


# ---- rules
def test_importing_the_package_loads_no_radio_library_and_no_qt():
    code = ("import sys, gsmr_rf.client, gsmr_rf.measure, gsmr_rf.texts; import gsmr_rf.sources.sdrplay_api as a; a.Library = None;"
            "sys.exit(any(m.startswith(('PySide6', 'pyqtgraph')) for m in sys.modules))")  # fmt: skip
    assert subprocess.run([sys.executable, "-c", code], cwd=APP).returncode == 0
    if sys.platform.startswith("linux"):
        code = "import gsmr_rf.client; print(open('/proc/self/maps').read())"
        assert "sdrplay" not in subprocess.run([sys.executable, "-c", code], cwd=APP, capture_output=True, text=True).stdout


def test_only_expected_packages_and_no_network():
    allowed = {"numpy", "PySide6", "pyqtgraph", "gsmr_rf"}
    forbidden = {"socket", "ssl", "http", "urllib", "ftplib", "smtplib", "asyncio", "subprocess", "webbrowser"}
    for path in (APP / "gsmr_rf").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) and not node.level else []
            for name in names:
                top = name.split(".")[0]
                assert top in allowed or top in sys.stdlib_module_names and top not in forbidden or top == "winreg", f"{path.name}: {name}"


def test_samples_are_not_written_and_nothing_transmits():
    source = "\n".join(p.read_text(encoding="utf-8") for p in (APP / "gsmr_rf").rglob("*.py")).lower()
    assert not re.search(r"\.(iq|cfile|wav|sigmf)[\"']", source)
    assert "demodul" not in source and "transmit(" not in source and "enable_bias" not in source


def test_every_code_has_both_texts():
    used = set()
    for path in (APP / "gsmr_rf").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        used |= set(re.findall(r'(?:RfError\(|_notify\(|code=|Notification\()\s*"([A-Z_]+)"', text)) | set(re.findall(r'news\.append\(\("([A-Z_]+)"', text))
    assert len(used) > 15 and used <= texts.MESSAGES.keys(), used - texts.MESSAGES.keys()
    for code, (en, he) in texts.MESSAGES.items():
        assert re.search("[א-ת]", he) and set(re.findall(r"{\w+}", en)) == set(re.findall(r"{\w+}", he)), code
        n = Notification(code, Severity.INFO, 0.0, {"serial": "X1"})
        assert texts.explain(n) and texts.explain(n, "he")


def test_unknown_commands_are_refused(bench):
    with pytest.raises(ValueError):
        bench().engine.handle("nonsense")


def test_contract_version_is_documented():
    contract = Path(APP.parents[1] / "docs/rf-measurement/integration-contract.md")
    assert f"contract version {api.CONTRACT_VERSION}" in contract.read_text(encoding="utf-8").lower()


def test_nothing_of_the_earlier_source_arrives_after_a_change(tmp_path):
    from gsmr_rf.client import RfClient

    c = RfClient(isolated=False)
    try:
        for source, argument in ((Source.SIMULATION, None), (Source.REPLAY, str(tmp_path / "none")), (Source.SIMULATION, None)):
            c.set_source(source, argument)
            assert (c.status.source, c.status.state) == (source, State.STOPPED)
            c.start()
            end = time.perf_counter() + 0.6
            while time.perf_counter() < end:
                u = c.poll()
                assert all(f.meta.source is source for f in [*u.waterfall, *([u.spectrum] if u.spectrum else [])])
                assert not u.status or u.status.source is source
                time.sleep(0.002)
    finally:
        assert c.close()


@pytest.mark.filterwarnings("error::pytest.PytestUnhandledThreadExceptionWarning")
def test_closing_waits_for_the_reader():
    from gsmr_rf.client import RfClient

    for _ in range(25):
        c = RfClient(isolated=False)
        c.start()
        reader = c._reader
        while c.poll().spectrum is None:
            time.sleep(0.002)
        assert c.close() and not reader.is_alive()
