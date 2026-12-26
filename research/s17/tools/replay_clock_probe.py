#!/usr/bin/env python3
"""Open a stored laboratory experiment whose events are far from time zero, and measure how long the window stops.

Usage: python research/s17/tools/replay_clock_probe.py [--days 0 1 10 40] [--zero]

--zero adds the case ``start_utc_us: 0``. The address space of this process is limited to 6 GiB before it, because the
application asks for more than 13 GiB there.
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


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--days", type=float, nargs="*", default=[0, 1, 10, 40])
    p.add_argument("--zero", action="store_true")
    a = p.parse_args()
    from gsmr_analyzer.core.engine import Simulation
    from gsmr_analyzer.core.scenarios import SCENARIOS
    from gsmr_analyzer.sources.lab import LAB_SCENARIO
    from gsmr_analyzer.storage.store import SettingsStore, Store
    from gsmr_analyzer.ui import theme
    from gsmr_analyzer.ui.main_window import MainWindow

    app = QApplication([])
    theme.apply(app)
    errors = []
    sys.excepthook = lambda kind, value, trace: errors.append(f"{kind.__name__}: {value}")
    cases = [(f"{d:g} days", int(d * 86_400_000)) for d in a.days] + ([("start_utc_us = 0", time.time_ns() // 1_000_000)] if a.zero else [])
    result = {"environment": lib.environment(), "cases": []}
    with tempfile.TemporaryDirectory() as t:
        folder = Path(t)
        store, numbers = Store(folder / "history.sqlite3"), []
        for name, offset in cases:
            events = Simulation(SCENARIOS["NORMAL"]).generate(20)
            for e in events:
                e.origin, e.source = "LAB_GENERATED", "lab-feed"
            events[-1].t_ms += offset
            numbers.append(store.create(name, LAB_SCENARIO, 0, "none", "probe", [[0.0, {}]], "LAB_GENERATED"))
            store.append(numbers[-1], events)
            store.finish(numbers[-1])
        store.close()
        window = MainWindow(folder, SettingsStore(folder / "settings.sqlite3"))
        window.show()
        window.docks["statistics"].raise_()
        lib.spin(app, lambda: window.history_ready)
        pulse = lib.Pulse()
        for (name, offset), number in zip(cases, numbers):
            if name.startswith("start"):
                import resource

                resource.setrlimit(resource.RLIMIT_AS, (6 << 30, 6 << 30))
            window.session.leave_replay()
            lib.spin(app, limit=0.6)
            errors.clear()
            pulse.clear()
            begin = time.perf_counter()
            window.session.open_experiment(number)
            lib.spin(app, lambda: window.session.mode == "REPLAY", 120)
            lib.spin(app, limit=1.2)
            result["cases"].append({"last_event": name, "seconds_on_the_axis": offset // 1000, "longest_stop_ms": max(pulse.gaps, default=0),
                                    "measured_s": time.perf_counter() - begin, "errors": errors[:2], "number_of_errors": len(errors)})  # fmt: skip
        window.session.leave_replay()
        window.close()
    lib.write_result(HERE / "results/replay-clock.json", result)


if __name__ == "__main__":
    main()
