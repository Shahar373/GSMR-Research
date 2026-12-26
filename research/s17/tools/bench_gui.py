#!/usr/bin/env python3
"""Cost and cadence of schedule playback in the real fixture window. Reader cost alone is measured by bench_reader.py.

Usage: python research/s17/tools/bench_gui.py [--rows 10000] [--seconds 12]

"cadence": the application's own timer at 1, 2, 5 and 10 events per second, with an almost empty table.
"delivered": cost of one row, and cadence at 10 events per second, while the table grows to all rows.
"with_uniform_row_heights": the same with one Qt property changed by this script, to test the proposed correction.
"""

import argparse
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s17lib as lib  # noqa: E402

from PySide6.QtWidgets import QApplication  # noqa: E402

HERE = Path(__file__).resolve().parents[1]


def by_table_size(app, window, path: Path, wanted: list[int], uniform: bool, seconds: float) -> dict:
    """Fill the table with every row of the schedule. At several sizes measure single rows with their painting, and at three
    sizes let the application's own timer play at 10 events per second. Between these points rows are added without painting,
    because painting all of them takes about half an hour."""
    run = window.run
    run.reset()
    run.events.setUniformRowHeights(uniform)  # False is the delivered state; True is the proposed correction
    run.rate.setCurrentIndex(3)
    lib.attach(run, path)
    run.timer.stop()
    run.advance()  # the header
    app.processEvents()
    add_ms, points, played, memory = [], [], [], lib.rss_mb()
    total = len(wanted)
    marks = {round(total * i / 10) for i in range(10)}
    live = {round(total * i / 100) for i in (1, 51, 98)}
    while not run.finished:
        n = len(run.rows)
        if n in live and not uniform:
            live.discard(n)
            played.append({"rows_before": n, **play(app, run, seconds)})
        elif n in marks or n == total - 25:
            marks.discard(n)
            parts = []
            for _ in range(20):
                t0 = time.perf_counter()
                run.advance()
                t1 = time.perf_counter()
                app.processEvents()
                parts.append(((t1 - t0) * 1000, (time.perf_counter() - t1) * 1000))
            points.append({"rows": n, "memory_mb": lib.rss_mb(), "row_ms": lib.percentiles([a for a, _ in parts]), "paint_ms": lib.percentiles([b for _, b in parts])})
        else:
            t = time.perf_counter()
            run.advance()
            add_ms.append((time.perf_counter() - t) * 1000)
    begin = time.perf_counter()
    app.processEvents()
    return {"uniform_row_heights": uniform, "events": len(run.rows), "same_order_and_content": [r["sample"] for r in run.rows] == wanted,
            "table_rows": run.events.topLevelItemCount(), "memory_growth_mb": lib.rss_mb() - memory, "row_without_painting_ms": lib.percentiles(add_ms),
            "rows_without_painting_per_s": 1000 * len(add_ms) / sum(add_ms), "final_paint_ms": (time.perf_counter() - begin) * 1000, "by_rows": points, "played_at_10_per_s": played}  # fmt: skip


def play(app, run, seconds: float) -> dict:
    """The timer of the application, for some seconds."""
    rate = 1000 / run.timer.interval()
    run.timer.start()
    pulse, seen, stamps = lib.Pulse(), len(run.rows), []
    cpu, begin = time.process_time(), time.perf_counter()
    while time.perf_counter() - begin < seconds:
        app.processEvents()
        if len(run.rows) != seen:
            assert len(run.rows) == seen + 1
            seen = len(run.rows)
            stamps.append(time.perf_counter())
        time.sleep(0.0005)
    wall, cpu = time.perf_counter() - begin, time.process_time() - cpu
    run.timer.stop()
    pulse.timer.stop()
    return {"requested_per_s": rate, "events": len(stamps), "events_per_s": (len(stamps) - 1) / (stamps[-1] - stamps[0]),
            "interval_ms": lib.percentiles([(b - a) * 1000 for a, b in zip(stamps, stamps[1:])]), "event_loop_gap_ms": lib.percentiles(pulse.gaps),
            "cpu_share_of_one_processor": cpu / wall}  # fmt: skip


def cadence(app, window, path: Path, index: int, seconds: float) -> dict:
    run = window.run
    run.reset()
    run.rate.setCurrentIndex(index)
    lib.attach(run, path)
    lib.spin(app, lambda: len(run.rows) >= 1, 5)
    return play(app, run, seconds)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--rows", type=int, default=10_000)
    p.add_argument("--seconds", type=float, default=8)
    a = p.parse_args()
    app = QApplication([])
    from gsmr_analyzer.ui import theme
    from gsmr_analyzer.ui.laboratory import FixtureWindow

    theme.apply(app)
    window = FixtureWindow({})
    window.show()
    app.processEvents()
    recs = window.run.records
    wanted = [i % len(recs) for i in range(a.rows)]
    with tempfile.TemporaryDirectory() as t:
        path = Path(t) / "schedule.csv"
        path.write_text(f"{lib.HEADER}\n{lib.rows(recs, wanted)}END\n", encoding="utf-8")
        result = {"environment": lib.environment(), "schedule_rows": a.rows, "window": [window.width(), window.height()],
                  "cadence": [cadence(app, window, path, i, a.seconds) for i in range(4)]}  # fmt: skip
        for name, uniform in (("delivered", False), ("with_uniform_row_heights", True)):
            result[name] = by_table_size(app, window, path, wanted, uniform, a.seconds)
            begin = time.perf_counter()
            window.run.reset()
            app.processEvents()
            result[name]["reset_ms"] = (time.perf_counter() - begin) * 1000
    lib.write_result(HERE / "results/gui.json", result)
    return 0 if result["delivered"]["same_order_and_content"] else 1


if __name__ == "__main__":
    sys.exit(main())
