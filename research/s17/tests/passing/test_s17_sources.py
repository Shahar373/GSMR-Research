"""LAB LIVE feed, recordings and replay of the main window: loss, duplicates, partial writes, recovery after a kill."""

import json
import random
import signal
import subprocess
import sys
import textwrap
import time

import pytest
import s17lib as lib


def test_a_feed_in_random_pieces_arrives_complete(tmp_path, feed_line):
    from gsmr_analyzer.sources.base import SourceLost
    from gsmr_analyzer.sources.lab import LabFeedSource

    data = (feed_line.header() + "".join(feed_line.event(i) for i in range(1, 2001))).encode()
    rng, path = random.Random(17), tmp_path / "f.jsonl"
    source = LabFeedSource(path)
    with pytest.raises(SourceLost):
        source.open()
    position = data.index(b"\n") + 1
    path.write_bytes(data[:position])
    source.open()
    got, missing, rejected = [], 0, 0
    while position < len(data) or source._position < len(data):
        size = rng.choice((1, 40, 999, 30_000))
        with path.open("ab") as f:
            f.write(data[position : position + size])
        position += size
        batch = source.read(0)
        got += [e.raw for e in batch.events]
        missing, rejected = missing + batch.missing, rejected + batch.rejected
    source.close()
    assert got == [feed_line.raw[i % len(feed_line.raw)] for i in range(1, 2001)] and (missing, rejected) == (0, 0)


def test_a_gap_in_the_numbers_is_counted_exactly(feed_line, read_feed):
    _, batch = read_feed(feed_line.header() + "".join(feed_line.event(i) for i in (1, 2, 5, 6, 10)))
    assert len(batch.events) == 5 and batch.missing == 5 and batch.rejected == 0


@pytest.mark.parametrize("line", ["", "{", "[]", "null", "1", '{"no": 1}', '{"no": true, "utc_us": 1, "frame": ""}', '{"no": 1, "utc_us": 1, "frame": "zz"}',
                                  '{"no": 1, "utc_us": 1.5, "frame": "00"}', '{"no": -1, "utc_us": 1, "frame": "00"}', '{"heartbeat": "x"}', "[" * 9000, "NaN"])  # fmt: skip
def test_one_bad_line_does_not_stop_the_feed(feed_line, read_feed, line):
    _, batch = read_feed(feed_line.header() + feed_line.event(1) + line + "\n" + feed_line.event(2))
    assert len(batch.events) == 2 and batch.rejected == 1


def test_random_frames_never_stop_the_feed(feed_line, read_feed):
    """Changed octets in valid frames. The checksum is wrong, so they are shown as errors or refused."""
    rng, lines = random.Random(5), []
    for i in range(1, 1501):
        raw = bytearray(rng.choice(feed_line.raw[:400]))
        for _ in range(rng.randint(1, 4)):
            raw[rng.randrange(4, len(raw))] = rng.randrange(256)
        lines.append(feed_line.event(i, frame=bytes(raw[: rng.randint(1, len(raw))] if rng.random() < 0.3 else raw)))
    _, batch = read_feed(feed_line.header() + "".join(lines))
    assert len(batch.events) + batch.rejected == 1500 and batch.events and batch.rejected and batch.missing <= 1500
    for e in batch.events:
        e.check()


def test_truncated_feed_is_reported(tmp_path, feed_line, read_feed):
    from gsmr_analyzer.sources.base import SourceLost

    source, _ = read_feed(feed_line.header() + feed_line.event(1) + feed_line.event(2))
    source.path.write_text(feed_line.header(), encoding="utf-8")
    source._file = source.path.open("rb")
    with pytest.raises(SourceLost, match="LAB_CHANGED"):
        source.read(0)
    source.close()


def test_recording_pause_replay_and_seek_keep_the_order(main_window, qtbot):
    s = main_window.session
    main_window.choose("HIGH_ACTIVITY")
    s.set_speed(10.0)
    s.start_recording("s17")
    qtbot.waitUntil(lambda: len(s.events) > 300, timeout=20_000)
    s.pause()
    count = len(s.events)
    qtbot.wait(200)
    assert len(s.events) == count
    s.start()
    qtbot.waitUntil(lambda: len(s.events) > count + 200, timeout=20_000)
    s.stop()
    qtbot.waitUntil(lambda: not main_window.storage.pending, timeout=10_000)
    live = [(e.no, e.t_ms, e.raw) for e in s.events]
    assert [no for no, _, _ in live] == list(range(1, len(live) + 1)) and [t for _, t, _ in live] == sorted(t for _, t, _ in live)
    s.open_experiment(s.experiment["id"])
    qtbot.waitUntil(lambda: s.mode == "REPLAY", timeout=10_000)
    assert [(e.no, e.t_ms, e.raw) for e in s.events] == live
    for part in (0.7, 0.2, 1.0, 0.0):
        t = s.span[0] + part * (s.span[1] - s.span[0])
        s.seek(t)
        assert s.position == sum(1 for _, x, _ in live if x <= t)


def test_a_killed_recording_is_recovered(tmp_path):
    """SIGKILL in the middle of a recording. Everything that was committed is still there, in order."""
    if sys.platform == "win32":
        pytest.skip("uses a POSIX signal")
    script = textwrap.dedent(f"""
        import sys; sys.path.insert(0, {str(lib.ROOT / "apps/desktop")!r})
        from gsmr_analyzer.core.engine import Simulation
        from gsmr_analyzer.core.scenarios import SCENARIOS
        from gsmr_analyzer.storage.store import Store
        events = Simulation(SCENARIOS["HIGH_ACTIVITY"]).generate(20000)
        store = Store({str(tmp_path / "h.sqlite3")!r})
        n = store.create("killed", "HIGH_ACTIVITY", 1, "illustrative", "test", [[0.0, {{}}]])
        for i in range(0, 20000, 50):
            store.append(n, events[i:i + 50]); print(i + 50, flush=True)
    """)
    p = subprocess.Popen([sys.executable, "-c", script], stdout=subprocess.PIPE, text=True)
    confirmed = 0
    while confirmed < 1000:
        confirmed = int(p.stdout.readline())
    p.send_signal(signal.SIGKILL)
    confirmed = max([confirmed, *map(int, p.stdout.read().split())])
    p.wait()
    from gsmr_analyzer.storage.store import Store

    store = Store(tmp_path / "h.sqlite3")
    meta = store.experiments()[0]
    _, events, _ = store.load(meta["id"])
    store.close()
    assert meta["state"] == "RECOVERED" and store.recovered == 1 and store.set_aside is None
    assert confirmed <= len(events) <= confirmed + 50 and [e.no for e in events] == list(range(1, len(events) + 1))


def test_main_export_leaves_the_old_file_when_it_fails(tmp_path, feed_line, read_feed):
    from gsmr_analyzer.core.export import export_csv

    _, batch = read_feed(feed_line.header() + feed_line.event(1) + feed_line.event(2))
    path = tmp_path / "e.csv"
    path.write_text("old")

    def fail(event):
        raise OSError("disk")

    with pytest.raises(OSError):
        export_csv(path, batch.events, fail)
    assert path.read_text() == "old" and not list(tmp_path.glob("*.part"))


def test_live_feed_through_the_window_without_loss(main_window, qtbot, feed_line):
    from gsmr_analyzer.sources.base import Mode

    s = main_window.session
    s.feed_path.parent.mkdir(parents=True, exist_ok=True)
    s.set_mode(Mode.LAB_LIVE)
    s.start()
    qtbot.waitUntil(lambda: s.status.reason == "LAB_MISSING", timeout=5000)
    with s.feed_path.open("w", encoding="utf-8") as f:
        f.write(feed_line.header())
        for i in range(1, 5001):
            f.write(feed_line.event(i, time.time_ns() // 1000))
        f.write(json.dumps({"end": True}) + "\n")
    qtbot.waitUntil(lambda: s.status.link == "ENDED", timeout=20_000)
    c = s.status.counters
    assert (c.received, c.delivered, c.dropped, c.missing, c.rejected) == (5000, 5000, 0, 0, 0)
    assert [e.no for e in s.events] == list(range(1, 5001)) and [e.raw for e in s.events] == [feed_line.raw[i % len(feed_line.raw)] for i in range(1, 5001)]
