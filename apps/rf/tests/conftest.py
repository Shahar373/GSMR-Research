"""The core tests need NumPy. Tests of the driver also need a C compiler for the stand-in library, and tests of the window
need Qt. What is missing is left out and reported, unless GSMR_RF_REQUIRE_ALL is set, as it is in the workflow."""

import ctypes
import importlib.util
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
STRICT = bool(os.environ.get("GSMR_RF_REQUIRE_ALL"))
NO_QT = [m for m in ("PySide6", "pyqtgraph") if importlib.util.find_spec(m) is None]
if STRICT and NO_QT:
    raise RuntimeError(f"missing: {NO_QT}")
collect_ignore_glob = ["test_rf_ui*.py"] if NO_QT else []
if sys.version_info < (3, 12):
    collect_ignore_glob = ["test_rf_*.py"]


def pytest_report_header(config):
    return f"RF window tests NOT collected, missing: {', '.join(NO_QT)}" if NO_QT else "RF window tests collected"


class Mock:
    """Control of the stand-in library."""

    CALLS = ("Open", "Close", "Lock", "Unlock", "List", "Select", "Release", "Params", "Init", "Uninit", "Update")
    STATE = ("opened", "selected", "running", "locked", "bias_t", "flags", "agc", "gain_reduction", "lna", "bandwidth", "decimation", "rf_notch")

    def __init__(self, path):
        self.path = str(path)
        self.dll = ctypes.CDLL(self.path)
        self.dll.mock_version.argtypes = [ctypes.c_float]
        self.dll.mock_signal.argtypes = [ctypes.c_double] * 3
        self.dll.mock_speed.argtypes = [ctypes.c_double]
        self.dll.mock_tuned.restype = ctypes.c_double

    def fail(self, name, error=1, times=-1):
        self.dll.mock_fail(self.CALLS.index(name), error, times)

    def calls(self, name):
        return self.dll.mock_calls(self.CALLS.index(name))

    def state(self, name):
        return self.dll.mock_state(self.STATE.index(name))


@pytest.fixture(scope="session")
def mock_path(tmp_path_factory):
    compiler = next((c for c in ("gcc", "clang") if shutil.which(c)), None)
    if compiler is None:
        if STRICT:
            pytest.fail("no C compiler")
        pytest.skip("no C compiler for the stand-in library")
    out = tmp_path_factory.mktemp("mock") / ("sdrplay_api.dll" if sys.platform == "win32" else "libsdrplay_api.so")
    extra = ["-static"] if sys.platform == "win32" else ["-fPIC", "-lpthread"]
    subprocess.run([compiler, "-O2", "-shared", "-o", str(out), str(APP / "tests/mock/mock_sdrplay.c"), "-lm", *extra], check=True)
    return out


@pytest.fixture
def mock(mock_path):
    m = Mock(mock_path)
    m.dll.mock_reset()
    yield m
    assert not m.state("running"), "a test left the stream running"
    m.dll.mock_reset()


def wait_for(condition, timeout=8.0, what="condition"):
    end = time.perf_counter() + timeout
    while time.perf_counter() < end:
        if result := condition():
            return result
        time.sleep(0.01)
    raise AssertionError(f"timeout: {what}")


class Bench:
    """An engine driven by the test itself, so every step is visible."""

    def __init__(self, **options):
        from gsmr_rf.engine import Engine

        self.engine = Engine(**options)
        self.notes, self.frames, self.rows, self.devices, self.status, self.performance = [], [], [], None, None, None

    def pump(self):
        from gsmr_rf import api

        self.engine.tick()
        for item in self.engine.outbox.take():
            if isinstance(item, api.SpectrumFrame):
                self.frames.append(item)
            elif isinstance(item, api.WaterfallFrame):
                self.rows.append(item)
            elif isinstance(item, api.Notification):
                self.notes.append(item)
            elif isinstance(item, api.Status):
                self.status = item
            elif isinstance(item, api.Performance):
                self.performance = item
            elif isinstance(item, list):
                self.devices = item

    def do(self, *command):
        self.engine.handle(*command)
        self.pump()
        return self

    def until(self, condition, timeout=8.0, what="condition"):
        return wait_for(lambda: self.pump() or condition(), timeout, what)

    def fresh(self, count=3, accept=lambda f: True):
        """Frames that arrive from now on."""
        self.frames.clear()
        self.until(lambda: sum(map(accept, self.frames)) >= count, what="frames")
        return [f for f in self.frames if accept(f)]

    @property
    def codes(self):
        return [n.code for n in self.notes]


@pytest.fixture
def bench(request):
    made = []

    def make(**options):
        made.append(Bench(**options))
        return made[-1]

    yield make
    for b in made:
        b.engine.close()


@pytest.fixture
def live(mock, bench):  # in this order, so that the engine is closed before the stand-in is checked
    """An engine that measures with the stand-in device."""
    from gsmr_rf.api import Source

    b = bench(library=mock.path)
    b.do("set_source", Source.LIVE_RF, None)
    return b
