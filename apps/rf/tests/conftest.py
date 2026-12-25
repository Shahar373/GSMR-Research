"""The core tests need NumPy. Tests of the driver also need a C compiler for the stand-in library, and tests of the window
need Qt. What is missing is left out and reported, unless GSMR_RF_REQUIRE_ALL is set, as it is in the workflow."""

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(APP), str(APP / "tests")]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from rf_bench import Bench, Mock  # noqa: E402

STRICT = bool(os.environ.get("GSMR_RF_REQUIRE_ALL"))
NO_QT = [m for m in ("PySide6", "pyqtgraph") if importlib.util.find_spec(m) is None]
if STRICT and NO_QT:
    raise RuntimeError(f"missing: {NO_QT}")
collect_ignore_glob = ["test_rf_ui*.py"] if NO_QT else []
if sys.version_info < (3, 12):
    collect_ignore_glob = ["test_rf_*.py"]


def pytest_report_header(config):
    return f"RF window tests NOT collected, missing: {', '.join(NO_QT)}" if NO_QT else "RF window tests collected"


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
