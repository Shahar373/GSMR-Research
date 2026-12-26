#!/usr/bin/env python3
"""Measure the application with large synthetic data sets.

Usage: python apps/desktop/tools/benchmark.py [--counts 10000 100000] [--output result.json]

The longest stall is the longest time in which the main thread did not handle events. It says how long the window can
stop to react. Results hold for the computer and the screen system that the report names.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QTimer, qVersion  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from gsmr_analyzer import __version__  # noqa: E402
from gsmr_analyzer.core.engine import Simulation  # noqa: E402
from gsmr_analyzer.core.export import export_csv  # noqa: E402
from gsmr_analyzer.core.scenarios import SCENARIOS  # noqa: E402
from gsmr_analyzer.i18n import describe  # noqa: E402
from gsmr_analyzer.sources.base import Mode  # noqa: E402
from gsmr_analyzer.sources.lab import LabFeedWriter  # noqa: E402
from gsmr_analyzer.storage.store import SettingsStore  # noqa: E402
from gsmr_analyzer.ui import theme  # noqa: E402
from gsmr_analyzer.ui.event_table import COLUMNS  # noqa: E402
from gsmr_analyzer.ui.main_window import MainWindow, memory_mb  # noqa: E402


class Pulse:
    """A timer in the main thread. A late tick is a stall."""

    def __init__(self):
        self.timer = QTimer(interval=5)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        self.clear()

    def clear(self):
        self.last, self.worst = time.perf_counter(), 0.0

    def tick(self):
        now = time.perf_counter()
        self.worst, self.last = max(self.worst, now - self.last), now


def spin(until, limit=240.0):
    end = time.perf_counter() + limit
    while not until():
        if time.perf_counter() > end:
            raise TimeoutError
        QApplication.processEvents()
        time.sleep(0.0005)


def settle(seconds):
    end = time.perf_counter() + seconds
    spin(lambda: time.perf_counter() > end)


def measure(count: int, folder: Path) -> dict:
    folder.mkdir()
    result: dict = {"events": count}

    begin = time.perf_counter()
    events = Simulation(SCENARIOS["HIGH_ACTIVITY"]).generate(count)
    result["generate_s"] = time.perf_counter() - begin

    window = MainWindow(folder, SettingsStore(folder / "settings.sqlite3"))
    window.showNormal()
    window.resize(1600, 900)
    spin(lambda: window.history_ready)
    session, model, panel = window.session, window.events.model, window.events
    session.limit = max(count, 1000)
    pulse = Pulse()
    settle(0.3)

    def timed(name, action, until):
        pulse.clear()
        begin = time.perf_counter()
        action()
        spin(until)
        settle(0.03)
        result[f"{name}_s"] = time.perf_counter() - begin - 0.03
        result[f"{name}_stall_ms"] = pulse.worst * 1000

    parts = iter([events[i : i + 1000] for i in range(0, count, 1000)])

    def feed():  # like the live simulation, but as fast as the window can take it
        part = next(parts, None)
        if part is not None:
            session._take(part)
            QTimer.singleShot(0, feed)

    before = memory_mb()
    timed("insert", feed, lambda: len(model.rows) == count)
    result["memory_mb"] = memory_mb()
    result["memory_of_events_views_mb"] = result["memory_mb"] - before if before else None
    timed("filter_direction", lambda: panel.combos["direction"].setCurrentIndex(1), lambda: not model.busy)
    panel.combos["direction"].setCurrentIndex(0)
    spin(lambda: not model.busy)
    for name in ("search_first", "search_again"):
        timed(name, lambda: (panel.search.setText("SIM-TRAIN-03"), panel._filter()), lambda: not model.busy)
        panel.search.clear()
        panel._filter()
        spin(lambda: not model.busy)
        settle(0.25)
    timed("sort_endpoint", lambda: panel.view.sortByColumn(COLUMNS.index("endpoint"), panel.view.horizontalHeader().sortIndicatorOrder()),
          lambda: True)  # fmt: skip
    panel.view.sortByColumn(1, theme.Qt.SortOrder.AscendingOrder)
    timed("language", lambda: window.set_language("he"), lambda: not model.busy)
    timed("save", lambda: session.save("Benchmark"), lambda: not window.storage.pending)
    result["file_mb"] = sum(p.stat().st_size for p in folder.glob("history.sqlite3*")) / 1e6
    timed("open", lambda: session.open_experiment(1), lambda: session.mode == "REPLAY" and not model.busy)

    seeks, (first, last) = [], session.span
    for i in range(100):
        t = first + (last - first) * ((i * 37) % 100) / 100
        begin = time.perf_counter()
        session.seek(t)
        QApplication.processEvents()
        seeks.append((time.perf_counter() - begin) * 1000)
    result["seek_median_ms"], result["seek_max_ms"] = sorted(seeks)[50], max(seeks)
    session.seek(first)
    session.set_speed(10.0)
    frames = []
    session.frame.connect(frames.append)
    timed("replay_3s", session.start, lambda t=time.perf_counter(): time.perf_counter() > t + 3)
    session.pause()
    result["replay_pictures_per_s"] = len(frames) / 3
    begin = time.perf_counter()
    export_csv(folder / "out.csv", session.events, lambda e: describe("en", e))
    result["export_csv_s"] = time.perf_counter() - begin
    pulse.timer.stop()
    window.set_language("en")
    window.close()
    window.deleteLater()
    return {k: round(v, 3) if isinstance(v, float) else v for k, v in result.items()}


def live(folder: Path, seconds: float) -> dict:
    """The busiest scenario at 10x with all docks and a recording."""
    folder.mkdir()
    window = MainWindow(folder, SettingsStore(folder / "settings.sqlite3"))
    window.showNormal()
    window.resize(1600, 900)
    spin(lambda: window.history_ready)
    window.choose("HIGH_ACTIVITY")
    window.session.set_speed(10.0)
    window.record()
    settle(1.0)
    pulse, begin, cpu, n, t = Pulse(), time.perf_counter(), time.process_time(), len(window.session.events), window.session.t_ms
    settle(seconds)
    wall = time.perf_counter() - begin
    result = {
        "seconds": wall, "events_per_s": (len(window.session.events) - n) / wall, "speed_reached": (window.session.t_ms - t) / 1000 / wall,
        "longest_stall_ms": pulse.worst * 1000, "cpu_share": (time.process_time() - cpu) / wall,
        "queue_median_ms": window.session.status.latency_ms, "queue_max_ms": window.session.status.latency_max_ms,
        "dropped": window.session.status.counters.dropped,
    }  # fmt: skip
    pulse.timer.stop()
    window.close()
    window.deleteLater()
    return {k: round(v, 3) for k, v in result.items()}


def lab(folder: Path, seconds: float) -> dict:
    """LAB LIVE with 1000 events per second from another thread. The delay runs from the producer's time stamp to the display."""
    folder.mkdir()
    window = MainWindow(folder, SettingsStore(folder / "settings.sqlite3"))
    window.showNormal()
    window.resize(1600, 900)
    spin(lambda: window.history_ready)
    session, delays, frames = window.session, [], [e.raw for e in Simulation(SCENARIOS["MIXED_UL_DL"]).generate(2000)]
    session.added.connect(lambda batch: delays.extend((time.time_ns() // 1000 - e.utc_us) / 1000 for e in batch))
    window.set_mode(Mode.LAB_LIVE)
    writer = LabFeedWriter(session.feed_path, "benchmark", "own demo frames", "benchmark")

    def produce():
        begin, sent = time.perf_counter(), 0
        while time.perf_counter() - begin < seconds:
            due = int((time.perf_counter() - begin) * 1000)
            for i in range(sent, due):
                writer.send(frames[i % len(frames)])
            sent = due
            time.sleep(0.005)
        writer.end()

    window.start()
    spin(lambda: session.status.link == "CONNECTED")
    pulse, thread = Pulse(), threading.Thread(target=produce)
    thread.start()
    spin(lambda: session.state == "STOPPED")
    thread.join()
    delays.sort()
    c = session.status.counters
    result = {"events": len(delays), "events_per_s": len(delays) / seconds, "delay_median_ms": delays[len(delays) // 2],
              "delay_99_percent_ms": delays[int(len(delays) * 0.99)], "delay_max_ms": delays[-1], "missing": c.missing,
              "dropped": c.dropped, "rejected": c.rejected, "longest_stall_ms": pulse.worst * 1000}  # fmt: skip
    pulse.timer.stop()
    window.close()
    window.deleteLater()
    return {k: round(v, 3) for k, v in result.items()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--counts", type=int, nargs="+", default=[10_000, 100_000])
    parser.add_argument("--seconds", type=float, default=6.0, help="duration of the live measurement")
    parser.add_argument("--output")
    args = parser.parse_args()
    app = QApplication(sys.argv[:1])
    theme.apply(app)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name:
        report = {
            "application": __version__, "platform": platform.platform(), "python": platform.python_version(), "qt": qVersion(),
            "qt_platform": app.platformName(), "processors": os.cpu_count(), "processor": platform.processor(),
            "live": live(Path(name) / "live", args.seconds),
            "lab": lab(Path(name) / "lab", args.seconds),
            "sets": [measure(n, Path(name) / str(n)) for n in args.counts],
        }  # fmt: skip
    text = json.dumps(report, indent=1)
    print(text)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
