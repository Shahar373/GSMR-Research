#!/usr/bin/env python3
"""Long run of the integrated application in real time.

Usage: python research/s17/tools/soak.py [--minutes 17] [--rows 10000]

In one process: the main window with the built-in simulation, the RF window with its SIMULATION source, and the fixture
window that plays a schedule at 10 events per second. A producer thread appends that schedule at the same average speed, in
random pieces that also cut rows. No radio library, no network, only temporary files.
"""

import argparse
import random
import sys
import tempfile
import threading
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s17lib as lib  # noqa: E402

HERE = Path(__file__).resolve().parents[1]


def produce(path: Path, data: bytes, bytes_per_s: float, stop: threading.Event) -> None:
    rng, position, begin = random.Random(17), 0, time.perf_counter()
    while position < len(data) and not stop.is_set():
        due = int((time.perf_counter() - begin) * bytes_per_s) - position
        size = min(max(due, 1), rng.choice((3, 25, 80, 400, 1500)))
        with path.open("ab") as f:
            f.write(data[position : position + size])
        position += size
        stop.wait(rng.uniform(0.01, 0.2))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--minutes", type=float, default=17)
    p.add_argument("--rows", type=int, default=10_000)
    p.add_argument("--name", default="soak")
    a = p.parse_args()
    import psutil
    from PySide6.QtWidgets import QApplication, QMessageBox

    from gsmr_analyzer.storage.store import SettingsStore
    from gsmr_analyzer.ui import theme
    from gsmr_analyzer.ui.main_window import MainWindow
    from gsmr_rf.api import Source

    app = QApplication([])
    theme.apply(app)
    problems, warnings = [], []
    sys.excepthook = lambda kind, value, trace: problems.append(f"{kind.__name__}: {value}")
    QMessageBox.warning = staticmethod(lambda *x: warnings.append(x[-1]))
    process, stop = psutil.Process(), threading.Event()
    with tempfile.TemporaryDirectory() as t:
        folder = Path(t)
        window = MainWindow(folder, SettingsStore(folder / "settings.sqlite3"))
        window.show()
        lib.spin(app, lambda: window.history_ready)
        window.choose("NORMAL")
        window.start()
        rf = window.open_lab("rf")
        rf.panel.choose_source(Source.SIMULATION)
        rf.panel.toggle()
        lib.spin(app, lambda: rf.panel.frame is not None, 20)
        run = window.open_lab("etcs").run
        run.rate.setCurrentIndex(3)
        wanted = [i % len(run.records) for i in range(a.rows)]
        path = folder / "growing.csv"
        path.write_text(lib.HEADER + "\n", encoding="utf-8")
        data = (lib.rows(run.records, wanted) + "END\n").encode()
        producer = threading.Thread(target=produce, args=(path, data, len(data) / a.rows * 10, stop), daemon=True)
        lib.attach(run, path)
        producer.start()
        pulse, points, seen, last, intervals = lib.Pulse(), [], 0, None, []
        begin = mark = time.perf_counter()
        cpu = sum(process.cpu_times()[:2])
        while time.perf_counter() - begin < a.minutes * 60 and not run.finished:
            app.processEvents()
            now = time.perf_counter()
            if len(run.rows) != seen:
                seen = len(run.rows)
                if last is not None:
                    intervals.append((now - last) * 1000)
                last = now
            if now - mark >= 30:
                used = sum(process.cpu_times()[:2])
                points.append({"s": now - begin, "rows": seen, "memory_mb": lib.rss_mb(), "memory_of_rf_process_mb": sum(c.memory_info().rss for c in process.children(True)) / 1e6,
                               "cpu_share_of_one_processor": (used - cpu) / (now - mark), "events_per_s": len(intervals) / (now - mark), "interval_ms": lib.percentiles(intervals),
                               "event_loop_gap_ms": lib.percentiles(pulse.gaps), "simulation_events": len(window.session.events), "rf_state": str(rf.session.status.state)})  # fmt: skip
                pulse.clear()
                intervals, mark, cpu = [], now, used
                print({k: lib.rounded(v, 1) for k, v in points[-1].items() if k in ("s", "rows", "memory_mb", "events_per_s", "cpu_share_of_one_processor")}, flush=True)
            time.sleep(0.0005)
        stop.set()
        got = [r["sample"] for r in run.rows]
        result = {"environment": lib.environment(), "asked": {"minutes": a.minutes, "rows": a.rows}, "duration_s": time.perf_counter() - begin,
                  "schedule": {"rows_played": len(got), "finished": run.finished, "prefix_of_the_input": got == wanted[: len(got)],
                               "repeated_indices": sum(c - 1 for c in Counter(r["index"] for r in run.rows).values()), "rf_values": run.quality["rf"], "warnings": warnings},
                  "main_simulation": {"events": window.session.stats.total, "dropped": window.session.status.counters.dropped, "state": window.session.state},
                  "unhandled_errors": problems[:20], "points": points}  # fmt: skip
        window.close()
    lib.write_result(HERE / f"results/{a.name}.json", result)
    return 0 if result["schedule"]["prefix_of_the_input"] and not problems else 1


if __name__ == "__main__":
    sys.exit(main())
