"""The engine and database tests need only NumPy. The interface tests are left out where Qt is not installed, so that the
checks of the research foundation do not depend on it."""

import importlib.util
import os
import sys
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
MISSING = [m for m in ("PySide6", "pyqtgraph", "pytestqt") if importlib.util.find_spec(m) is None]
collect_ignore_glob = ["test_desktop_ui_*.py"] if MISSING else []
if sys.version_info < (3, 12):
    MISSING.append("Python 3.12")
    collect_ignore_glob = ["test_desktop_*.py"]


def pytest_report_header(config):
    return f"desktop interface tests NOT collected, missing: {', '.join(MISSING)}" if MISSING else "desktop interface tests collected"


@pytest.fixture
def make_events():
    from gsmr_analyzer.core.engine import Simulation
    from gsmr_analyzer.core.scenarios import SCENARIOS

    return lambda count, scenario="HIGH_ACTIVITY", seed=None: Simulation(SCENARIOS[scenario], seed).generate(count)


if not MISSING:

    @pytest.fixture
    def make_window(qtbot, tmp_path):
        """Main windows on a temporary data folder. The language is set back afterwards, because it is shared."""
        from PySide6.QtWidgets import QApplication

        from gsmr_analyzer.storage.store import SettingsStore
        from gsmr_analyzer.ui import theme
        from gsmr_analyzer.ui.lang import tr
        from gsmr_analyzer.ui.main_window import MainWindow

        theme.apply(QApplication.instance())
        windows = []

        def make(folder=tmp_path, size=(1600, 900)):
            window = MainWindow(folder, SettingsStore(folder / "settings.sqlite3"))
            windows.append(window)
            window.showNormal()  # a small test screen makes the application start maximised
            window.resize(*size)
            qtbot.waitUntil(lambda: window.history_ready, timeout=10_000)
            return window

        yield make
        for window in windows:
            window.close()
            window.deleteLater()
        tr.set("en")

    @pytest.fixture
    def window(make_window):
        return make_window()

    @pytest.fixture
    def fill():
        """Put events into the live buffer as the simulation thread would."""
        from gsmr_analyzer.ui.event_table import wait_for_filter

        def put(window, events):
            window.session._take(list(events))
            wait_for_filter(window.events)

        return put
