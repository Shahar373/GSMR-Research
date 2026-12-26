"""Helpers of the tests. Not in conftest.py, because the tests of the foundation have a module of that name as well."""

import ctypes
import time
from pathlib import Path

APP = Path(__file__).resolve().parents[1]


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
