"""Data sources: delivery between threads, recovery, provenance, and the rule that nothing replaces a missing source."""

import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from gsmr_analyzer.core.events import Event
from gsmr_analyzer.core.radio import SpectrumFrame
from gsmr_analyzer.core.scenarios import SCENARIOS
from gsmr_analyzer.sources import rf
from gsmr_analyzer.sources.base import Batch, Link, Mode, Origin, SourceInfo, SourceLost, SourceUnavailable
from gsmr_analyzer.sources.lab import LAB_SCENARIO, LabFeedSource, LabFeedWriter
from gsmr_analyzer.sources.queue import MAX_FRAMES, BoundedQueue
from gsmr_analyzer.sources.replay import ReplaySource
from gsmr_analyzer.sources.runner import SourceRunner
from gsmr_analyzer.sources.simulation import SimulationSource
from gsmr_analyzer.storage.store import MIGRATIONS, Store

APP = Path(__file__).resolve().parents[1]
FAST = {"tick_s": 0.002, "backoff_s": (0.005, 0.02)}


def until(condition, limit=10.0):
    end = time.monotonic() + limit
    while not condition():
        assert time.monotonic() < end, "timeout"
        time.sleep(0.002)


class Fake:
    """Delivers ``size`` events per read and fails when told to."""

    def __init__(self, events, size=10, can_wait=True, origin=Origin.SIMULATED, key="simulation"):
        self.info = SourceInfo(key, Mode.SIMULATION, origin, can_wait=can_wait, can_pause=True)
        self.left, self.size = list(events), size
        self.opened = self.closed = 0
        self.fail_read = self.fail_open = None

    def open(self):
        self.opened += 1
        if self.fail_open:
            raise self.fail_open

    def close(self):
        self.closed += 1

    def read(self, _elapsed):
        if self.fail_read:
            error, self.fail_read = self.fail_read, None
            raise error
        part, self.left = self.left[: self.size], self.left[self.size :]
        return Batch(part, t_ms=part[-1].t_ms if part else 0)


@pytest.fixture
def run():
    runners = []

    def start(source, **options):
        runner = SourceRunner(source, **{**FAST, **options})
        runners.append(runner)
        runner.start()
        return runner

    yield start
    for r in runners:
        assert r.stop(), "the thread did not end"


# ---- queue
def test_queue_drops_the_oldest_events_and_counts_them(make_events):
    now = [0.0]
    q, events = BoundedQueue(100, clock=lambda: now[0]), make_events(250)
    for i in range(0, 250, 50):
        q.put(Batch(events[i : i + 50], [i], t_ms=i, missing=1))
        now[0] += 0.010
    got = q.take()
    assert got.events == events[150:] and got.t_ms == 200
    c = got.counters
    assert (c.received, c.delivered, c.dropped, c.missing, c.depth, c.high_water) == (250, 100, 150, 5, 0, 100)
    assert q.latency_ms() == pytest.approx((20.0, 20.0))  # the batches of 30 ms and 40 ms ago; older ones were dropped
    q.put(Batch(events[:1], list(range(20))))
    late = q.take()
    assert late.frames == list(range(20 - MAX_FRAMES, 20)) and late.counters.dropped_frames == 20 - MAX_FRAMES


def test_queue_between_threads_loses_nothing_uncounted(make_events):
    q, events, got, done = BoundedQueue(700), make_events(20_000), [], threading.Event()

    def produce():
        for i in range(0, len(events), 37):
            q.put(Batch(events[i : i + 37]))
        done.set()

    thread = threading.Thread(target=produce)
    thread.start()
    while not done.is_set() or q.counters().depth:
        got += q.take().events
    thread.join()
    c = q.counters()
    assert c.received == len(events) and c.delivered == len(got) == len(events) - c.dropped
    assert [e.no for e in got] == sorted({e.no for e in got}) and c.high_water <= 700


# ---- runner
def test_a_source_that_can_wait_is_not_read_while_the_display_is_behind(run, make_events):
    events = make_events(1000)
    runner = run(Fake(events), capacity=50)
    until(lambda: runner.status().waiting)
    time.sleep(0.03)
    assert runner.status().counters.depth < 60
    got = []
    until(lambda: got.extend(runner.collect().events) or len(got) == 1000)
    assert got == events and runner.status().counters.dropped == 0


def test_a_source_that_cannot_wait_loses_events_visibly(run, make_events):
    runner = run(Fake(make_events(1000), can_wait=False), capacity=50)
    until(lambda: runner.status().counters.received == 1000)
    c = runner.status().counters
    assert c.dropped == 950 and c.depth == 50 and len(runner.collect().events) == 50


def test_recovery_after_a_lost_connection(run, make_events):
    source, got = Fake(make_events(300), size=1), []
    runner = run(source)
    until(lambda: runner.status().counters.received > 5)
    source.fail_open = SourceLost("IO", "unplugged")
    source.fail_read = SourceLost("IO", "unplugged")
    until(lambda: runner.status().attempts >= 3)
    s = runner.status()
    assert (s.link, s.reason, s.detail, s.losses) == (Link.RECONNECTING, "IO", "unplugged", 1)
    before = s.counters.received
    time.sleep(0.03)
    assert runner.status().counters.received == before  # nothing arrives while the connection is down
    source.fail_open = None
    until(lambda: runner.status().counters.received > before + 5)
    s = runner.status()
    assert s.link == Link.CONNECTED and s.reason == "" and s.attempts == 0 and s.losses == 1
    source.fail_read = OSError("device error")  # errors of the system are treated as a loss as well
    until(lambda: runner.status().losses == 2 and runner.status().link == Link.CONNECTED)
    got = runner.collect().events
    assert [e.no for e in got] == list(range(1, len(got) + 1))
    assert source.opened - 1 <= source.closed <= source.opened


@pytest.mark.parametrize(("error", "link", "reason"), [
    (SourceUnavailable("RF_NO_DRIVER"), Link.UNAVAILABLE, "RF_NO_DRIVER"), (ZeroDivisionError("bug"), Link.FAILED, "ERROR")])  # fmt: skip
def test_final_failures_end_the_source_without_data(run, make_events, error, link, reason):
    source = Fake(make_events(100))
    source.fail_open = error
    runner = run(source)
    until(lambda: not runner.alive)
    s = runner.status()
    assert (s.link, s.reason) == (link, reason) and source.opened == source.closed == 1
    got = runner.collect()
    assert got.events == [] and got.frames == [] and got.terminals is None


def test_data_with_a_false_origin_is_refused(run, make_events):
    """A source cannot pass off simulated data as laboratory data or as a measurement."""
    runner = run(Fake(make_events(100), origin=Origin.LAB_GENERATED, key="lab-feed"))
    until(lambda: not runner.alive)
    assert runner.status().link == Link.FAILED and runner.collect().events == []

    class Pretender(Fake):
        def read(self, _elapsed):
            return Batch(frames=[SpectrumFrame(0, np.zeros(8), -90.0)])

    runner = run(Pretender([], origin=Origin.MEASURED, key="rf"))
    until(lambda: not runner.alive)
    assert runner.status().link == Link.FAILED and runner.collect().frames == []


def test_simulation_is_an_ordinary_source(run):
    source = SimulationSource("HIGH_ACTIVITY", 7, SCENARIOS["HIGH_ACTIVITY"].params, speed=10.0)
    runner = run(source)
    until(lambda: runner.status().counters.received > 100)
    runner.pause(True)
    time.sleep(0.05)
    n = runner.status().counters.received
    time.sleep(0.05)
    assert runner.status().counters.received == n
    got, now = runner.collect(), time.time_ns() // 1000
    assert {(e.origin, e.source) for e in got.events} == {("SIMULATED", "simulation")}
    assert all(0 <= now - e.utc_us < 60e6 for e in got.events)
    assert got.terminals and got.frames[-1].origin == "SIMULATED"


# ---- LAB LIVE
@pytest.fixture
def feed(tmp_path):
    writers = []

    def make(session="S1", path=tmp_path / "current.jsonl", **changes):
        w = LabFeedWriter(path, "test bench", "own fixtures", session, **changes)
        writers.append(w)
        return w

    make.path = tmp_path / "current.jsonl"
    yield make
    for w in writers:
        w.close()


def test_lab_feed_from_start_to_end(run, feed, make_events):
    frames = [e for e in make_events(400, "VALIDATION_ERRORS") if e.status != "LOST"]
    runner = run(LabFeedSource(feed.path, silence_s=5))
    until(lambda: runner.status().reason == "LAB_MISSING")
    writer, got = feed(), []
    for e in frames[:100]:
        writer.send(e.raw)
    writer.skip(7)
    for e in frames[100:]:
        writer.send(e.raw)
    writer.heartbeat()
    writer.end()
    until(lambda: not runner.alive)
    got = runner.collect().events
    s = runner.status()
    assert s.link == Link.ENDED and s.reason == "LAB_END" and s.counters.missing == 7 and s.counters.dropped == 0
    readable = [e for e in frames if e.raw[:4] == b"DEMO" and any(f.key == "code" and f.valid for f in e.decoded().walk())]
    assert s.counters.rejected == len(frames) - len(got) > 0  # frames whose message is unknown
    assert [e.raw for e in got] == [e.raw for e in readable]
    clean = [(a, b) for a, b in zip(got, readable, strict=True) if b.status in ("OK", "WARNING")]
    for a, b in clean:
        assert (a.msg, a.direction, a.layer, a.category, a.endpoint) == (b.msg, b.direction, b.layer, b.category, b.endpoint)
        for k, v in a.args.items():
            assert v == pytest.approx(b.args[k], abs=0.051) if k == "level" else str(v).casefold() == str(b.args[k]).casefold()
    assert any(a.status == "ERROR" for a in got)
    assert [e.no for e in got] == list(range(1, len(got) + 1)) and all(x.t_ms <= y.t_ms for x, y in zip(got, got[1:]))
    for e in got:
        e.check()
        assert e.origin == "LAB_GENERATED" and e.source == "lab-feed" and e.uid.startswith("LAB-")
        assert 0 <= s.delay_ms < 60_000 and abs(e.utc_us - time.time_ns() / 1000) < 60e6


def test_lab_feed_survives_silence_and_a_restart_of_the_producer(run, feed, make_events):
    raw = [e.raw for e in make_events(30, "NORMAL")]
    first = feed("A")
    runner = run(LabFeedSource(feed.path, silence_s=0.15))
    until(lambda: runner.status().link == Link.CONNECTED)
    first.send(raw[0])
    until(lambda: runner.status().reason == "LAB_SILENT")
    first.send(raw[1])  # the same producer comes back
    until(lambda: runner.status().counters.received == 2 and runner.status().link == Link.CONNECTED)
    second = feed("B")  # a new producer writes the file anew
    for r in raw[2:5]:
        second.send(r)
    until(lambda: runner.status().counters.received == 5)
    assert [s["session"] for s in runner.source.sessions] == ["A", "B"]
    assert [e.raw for e in runner.collect().events] == raw[:5] and runner.status().losses >= 2


def test_a_restart_under_the_same_session_name_is_read_from_its_first_line(feed, make_events):
    raw = [e.raw for e in make_events(20, "NORMAL")]
    source = LabFeedSource(feed.path)
    with pytest.raises(SourceLost):
        source.open()
    writer = feed("S1")
    for r in raw[:5]:
        writer.send(r)
    source.open()
    assert [e.raw for e in source.read(0).events] == raw[:5]
    source.close()
    writer.close()
    writer = feed("S1")
    for r in raw[5:]:  # longer than the old file, so its length does not show the change
        writer.send(r)
    source.open()
    batch = source.read(0)
    source.close()
    assert [e.raw for e in batch.events] == raw[5:] and batch.missing == batch.rejected == 0


def test_lines_written_before_the_connection_are_not_live(run, feed, make_events):
    raw = [e.raw for e in make_events(10, "NORMAL")]
    writer = feed()
    for r in raw[:6]:
        writer.send(r)
    runner = run(LabFeedSource(feed.path))
    until(lambda: runner.status().link == Link.CONNECTED)
    for r in raw[6:]:
        writer.send(r)
    until(lambda: runner.status().counters.received == 4)
    assert [e.raw for e in runner.collect().events] == raw[6:]


def test_a_feed_that_is_empty_at_first_loses_nothing(run, feed, make_events):
    feed.path.write_text("")
    runner = run(LabFeedSource(feed.path))
    until(lambda: runner.status().reason == "LAB_HEADER")
    raw = [e.raw for e in make_events(5, "NORMAL")]
    writer = feed()
    for r in raw:
        writer.send(r)
    until(lambda: runner.status().counters.received == 5)
    assert [e.raw for e in runner.collect().events] == raw


def test_bad_lines_are_counted_and_do_no_harm(run, feed, make_events):
    good = make_events(3, "NORMAL")
    writer = feed()
    runner = run(LabFeedSource(feed.path))
    until(lambda: runner.status().link == Link.CONNECTED)
    lines = ["{", "[]", "null", '{"no": 1}', '{"no": "1", "utc_us": 1, "frame": "00"}', '{"no": 1, "utc_us": 1, "frame": "zz"}',
             '{"no": 1, "utc_us": 1, "frame": "00112233"}', '{"no": 1, "utc_us": -5, "frame": "' + good[0].raw.hex() + '"}', "[" * 5000,
             "x" * 20_000]  # fmt: skip
    for line in lines:
        writer._file.write(line + "\n")
    writer._file.flush()
    writer.send(good[0].raw)
    until(lambda: runner.status().counters.received == 1)
    s = runner.status()
    assert s.counters.rejected == len(lines) and s.link == Link.CONNECTED
    writer._file.write('{"no": 2, "utc_us": 5, "fra')  # half a line waits for its end
    writer._file.flush()
    time.sleep(0.05)
    assert runner.status().counters.rejected == len(lines)
    writer._file.write(f'me": "{good[1].raw.hex()}"}}\n')
    writer._file.flush()
    until(lambda: runner.status().counters.received == 2)


@pytest.mark.parametrize(("change", "reason"), [
    ({"origin": "MEASURED"}, "LAB_DECLARATION"), ({"authorisation": " "}, "LAB_DECLARATION"), ({"producer": None}, "LAB_DECLARATION"),
    ({"version": 9}, "LAB_DECLARATION"), ({"container": "GSM-LAPDm"}, "LAB_CONTAINER")])  # fmt: skip
def test_feed_without_a_proper_declaration_is_refused(run, feed, change, reason):
    feed().close()
    header = json.loads(feed.path.read_text())
    feed.path.write_text(json.dumps({**header, **change}) + "\n")
    runner = run(LabFeedSource(feed.path))
    until(lambda: not runner.alive)
    assert (runner.status().link, runner.status().reason) == (Link.UNAVAILABLE, reason)


def test_producer_as_its_own_process(run, tmp_path):
    path = tmp_path / "lab-feed" / "current.jsonl"
    runner = run(LabFeedSource(path))
    command = [sys.executable, "-m", "gsmr_analyzer", "--lab-producer", "1.5", "--data-dir", str(tmp_path)]
    pytest.importorskip("PySide6")
    assert subprocess.run(command, cwd=APP, timeout=60).returncode == 0
    until(lambda: not runner.alive)
    assert runner.status().link == Link.ENDED and runner.status().counters.received > 5
    assert "test producer" in runner.source.header["producer"]


# ---- LIVE RF
def test_no_radio_driver_is_included(run):
    """ADR-0002 excludes one until the owner accepts ADR-0007."""
    assert rf.DEVICES == {}
    runner = run(rf.LiveRfSource())
    until(lambda: not runner.alive)
    assert (runner.status().link, runner.status().reason) == (Link.UNAVAILABLE, "RF_NO_DRIVER")
    assert runner.collect().frames == []


def test_power_spectrum_and_quality_of_a_known_tone():
    rng, bins, rate = np.random.default_rng(1), 1024, 1.024e6
    t = np.arange(bins * 64) / rate
    noise = (rng.normal(size=t.size) + 1j * rng.normal(size=t.size)) * 0.01 / np.sqrt(2)
    power = rf.power_spectrum(0.5 * np.exp(2j * np.pi * 100e3 * t) + noise, bins)
    q = rf.quality(power, rate)
    assert q.peak_db == pytest.approx(-6.02, abs=0.2) and q.peak_offset_hz == pytest.approx(100e3, abs=2 * rate / bins)
    expected = 10 * np.log10(1e-4 * 1.5 / bins)  # noise power per bin of a Hann window
    assert q.noise_db == pytest.approx(expected, abs=1.0) and q.occupied_hz < 6 * rate / bins
    with pytest.raises(ValueError):
        rf.power_spectrum(np.zeros(10, complex), bins)
    assert rf.quality(np.full(64, -90.0), 1e6).occupied_hz == 0


class FakeDevice:
    label = "test device"

    def __init__(self):
        self.lost = False

    def open(self):
        if self.lost:
            raise SourceLost("IO", "no device")

    def close(self): ...

    def read(self):
        if self.lost:
            raise SourceLost("IO", "no device")
        power = np.full(256, -100.0)
        power[200] = -40.0
        return [rf.PowerSpectrum(time.time_ns() // 1000, 100e6, 2e6, power, lost=1)]


def test_measured_spectra_and_loss_of_the_device(run):
    device = FakeDevice()
    runner = run(rf.LiveRfSource(device))
    until(lambda: runner.status().counters.missing > 3)
    got = runner.collect()
    assert got.events == [] and got.frames and all(f.origin == "MEASURED" and f.unit == "dBFS" for f in got.frames)
    assert got.frames[0].quality.peak_to_noise_db == 60.0
    device.lost = True
    until(lambda: runner.status().link == Link.RECONNECTING)
    runner.collect()
    time.sleep(0.05)
    assert runner.collect().frames == []
    device.lost = False
    until(lambda: runner.status().link == Link.CONNECTED)
    until(lambda: runner.collect().frames)


# ---- storage and replay
def test_provenance_is_stored(tmp_path, make_events):
    store = Store(tmp_path / "h.sqlite3")
    base = make_events(20, "NORMAL")
    events = [Event(e.no, e.t_ms, e.direction, e.layer, e.category, e.msg, e.endpoint, e.status, e.channel, e.level_db, 0, e.raw, e.args,
                    "LAB_GENERATED", "lab-feed", 1_700_000_000_000_000 + e.no) for e in base]  # fmt: skip
    said = [{"session": "S", "producer": "P", "authorisation": "A"}]
    i = store.create("Lab", LAB_SCENARIO, 0, "none", "x", [(0.0, {})], "LAB_GENERATED", said)
    store.append(i, events)
    store.finish(i)
    replay = ReplaySource.load(store, i)
    assert replay.events == events and replay.events[3].utc_us == events[3].utc_us and replay.meta["origin"] == "LAB_GENERATED"
    assert replay.meta["declaration"] == said and replay.info.origin == "REPLAYED"
    assert replay.frame(0, 0) is None and replay.terminals(0) == []  # no spectrum is invented for a feed
    with pytest.raises(Exception, match="CHECK"):
        store.create("RF", "x", 0, "none", "x", [], "MEASURED")
    store.close()


def test_experiments_of_the_first_version_are_marked_as_simulated(tmp_path, make_events, monkeypatch):
    import sqlite3

    path, e = tmp_path / "h.sqlite3", make_events(1, "NORMAL")[0]
    db = sqlite3.connect(path)
    db.executescript(MIGRATIONS[0] + "PRAGMA user_version = 1;")
    db.execute("INSERT INTO experiments (id, name, created_utc, state, scenario, seed, adapter, app_version, params_log) VALUES"
               " (1, 'old', '2026-01-01T00:00:00+00:00', 'COMPLETE', 'NORMAL', 1, 'illustrative', '0.1.0', ?)",
               (json.dumps([(0.0, SCENARIOS["NORMAL"].params.as_dict())]),))  # fmt: skip
    db.execute("INSERT INTO events VALUES (1,?,?,?,?,?,?,?,?,?,?,?,?,?)", (e.no, e.t_ms, e.direction, e.layer, e.category, e.msg, e.endpoint,
               e.status, e.channel, e.level_db, e.txn, e.raw, json.dumps(e.args)))  # fmt: skip
    db.commit()
    db.close()
    store = Store(path)
    meta, events, _ = store.load(1)
    assert meta["origin"] == "SIMULATED" and events == [e] and events[0].origin == "SIMULATED" and events[0].utc_us == 0
    store.close()
