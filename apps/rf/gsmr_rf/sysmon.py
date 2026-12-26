"""Processor time and memory of this process, with the standard library only."""

from __future__ import annotations

import ctypes
import os
import sys
import time


class CpuMeter:
    """Processor time since the last call. 100 % is one logical processor."""

    def __init__(self):
        self._wall, self._cpu = time.perf_counter(), time.process_time()

    def percent(self) -> float:
        wall, cpu = time.perf_counter(), time.process_time()
        spent = 100 * (cpu - self._cpu) / max(wall - self._wall, 1e-6)
        self._wall, self._cpu = wall, cpu
        return spent


if sys.platform == "win32":

    class _Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_uint32), ("faults", ctypes.c_uint32), ("peak", ctypes.c_size_t), ("working_set", ctypes.c_size_t),
                    ("rest", ctypes.c_size_t * 6)]  # fmt: skip

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel.GetCurrentProcess.restype = ctypes.c_void_p
    _kernel.K32GetProcessMemoryInfo.argtypes = (ctypes.c_void_p, ctypes.POINTER(_Counters), ctypes.c_uint32)
    _kernel.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_uint32)

    def memory_mb() -> float:
        c = _Counters(cb=ctypes.sizeof(_Counters))
        _kernel.K32GetProcessMemoryInfo(_kernel.GetCurrentProcess(), ctypes.byref(c), c.cb)
        return c.working_set / 1e6

    def raise_priority() -> None:
        """Above normal, so that ordinary programs do not delay the samples."""
        _kernel.SetPriorityClass(_kernel.GetCurrentProcess(), 0x8000)

else:

    def memory_mb() -> float:
        try:
            with open("/proc/self/statm") as f:
                return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1e6
        except OSError:
            return 0.0

    def raise_priority() -> None:
        pass
