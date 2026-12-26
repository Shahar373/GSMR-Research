"""Independent QA of session S17. Production tests and their fixtures are not used.

Tests that need Qt are left out where Qt is not installed, so the foundation checks of the repository stay independent of it.
"""

import importlib.util
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
MISSING = [m for m in ("PySide6", "pyqtgraph", "pytestqt") if importlib.util.find_spec(m) is None]
if sys.version_info < (3, 12):
    MISSING.append("Python 3.12")
collect_ignore_glob = ["passing/*", "defects/*"] if MISSING else []


def pytest_report_header(config):
    return f"S17 tests NOT collected, missing: {', '.join(MISSING)}" if MISSING else "S17 tests collected"


if not MISSING:
    import s17lib as lib

    @pytest.fixture(scope="session")
    def recs():
        return lib.records()

    @pytest.fixture
    def make(tmp_path, recs):
        """Write a schedule file. ``samples`` become rows with consecutive indices."""

        def write(samples=(), text="", end="", header=lib.HEADER, name="schedule.csv"):
            path = tmp_path / name
            path.write_text(f"{header}\n{lib.rows(recs, samples)}{text}{end}", encoding="utf-8", newline="")
            return path

        return write

    @pytest.fixture
    def warnings_shown(monkeypatch):
        """Warnings of the schedule player, instead of modal boxes."""
        from PySide6.QtWidgets import QMessageBox

        shown = []
        monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *a: shown.append(a[-1])))
        return shown

    @pytest.fixture
    def panel(qtbot, warnings_shown):
        """The fixture window alone, with the style sheet that the application always sets."""
        from PySide6.QtWidgets import QApplication

        from gsmr_analyzer.ui import theme
        from gsmr_analyzer.ui.laboratory import FixtureWindow
        from gsmr_analyzer.ui.lang import tr

        theme.apply(QApplication.instance())
        window = FixtureWindow({})
        qtbot.addWidget(window)
        window.show()
        yield window
        window.run.timer.stop()
        tr.set("en")

    @pytest.fixture
    def run(panel):
        return panel.run

    @pytest.fixture
    def main_window(qtbot, tmp_path):
        from PySide6.QtWidgets import QApplication

        from gsmr_analyzer.storage.store import SettingsStore
        from gsmr_analyzer.ui import theme
        from gsmr_analyzer.ui.lang import tr
        from gsmr_analyzer.ui.main_window import MainWindow

        theme.apply(QApplication.instance())
        folder = tmp_path / "data"
        folder.mkdir()
        window = MainWindow(folder, SettingsStore(folder / "settings.sqlite3"))
        window.showNormal()
        window.resize(1400, 860)
        qtbot.waitUntil(lambda: window.history_ready, timeout=10_000)
        yield window
        window.close()
        window.deleteLater()
        tr.set("en")

    @pytest.fixture
    def feed_line():
        """Header, events and other lines of a laboratory feed."""
        import json
        import time

        from gsmr_analyzer.core.engine import Simulation
        from gsmr_analyzer.core.scenarios import SCENARIOS

        frames = [e.raw for e in Simulation(SCENARIOS["MIXED_UL_DL"]).generate(9000) if e.status != "LOST"]

        class Lines:
            now = time.time_ns() // 1000
            raw = frames

            def header(self, **changes):
                return json.dumps({"format": "gsmr-analyzer-lab-feed", "version": 1, "origin": "LAB_GENERATED", "session": "s17", "producer": "S17 test",
                                   "authorisation": "synthetic", "container": "DEMO-TLV", "start_utc_us": self.now, **changes}) + "\n"  # fmt: skip

            def event(self, no, utc_us=None, frame=None):
                return json.dumps({"no": no, "utc_us": self.now if utc_us is None else utc_us, "frame": (frame or frames[no % len(frames)]).hex()}) + "\n"

        return Lines()

    @pytest.fixture
    def read_feed(tmp_path):
        """Read a complete feed file with the source itself, without a thread. Returns the source and the joined result."""
        from gsmr_analyzer.sources.base import SourceLost
        from gsmr_analyzer.sources.lab import LabFeedSource

        def read(text: str):
            path = tmp_path / "current.jsonl"
            path.unlink(missing_ok=True)
            source = LabFeedSource(path)
            with pytest.raises(SourceLost):
                source.open()  # so that the feed counts as new and is read from its first line
            path.write_text(text, encoding="utf-8")
            source.open()
            batches = [source.read(0)]
            while source._position < path.stat().st_size:
                batches.append(source.read(0))
            source.close()
            first = batches[0]
            for b in batches[1:]:
                first.events += b.events
                first.missing += b.missing
                first.rejected += b.rejected
            return source, first

        return read

    @pytest.fixture
    def make_late(qtbot):
        """Store a laboratory experiment of 20 events. The last one is some days later than the others."""
        from gsmr_analyzer.core.engine import Simulation
        from gsmr_analyzer.core.scenarios import SCENARIOS
        from gsmr_analyzer.sources.lab import LAB_SCENARIO

        def store(storage, days):
            events = Simulation(SCENARIOS["NORMAL"]).generate(20)
            for e in events:
                e.origin, e.source = "LAB_GENERATED", "lab-feed"
            events[-1].t_ms += days * 86_400_000
            made = []

            def work(db):
                number = db.create("late", LAB_SCENARIO, 0, "none", "test", [[0.0, {}]], "LAB_GENERATED")
                db.append(number, events)
                db.finish(number)
                return number

            storage.run(work, made.append)
            qtbot.waitUntil(lambda: bool(made), timeout=5000)
            return made[0]

        return store
