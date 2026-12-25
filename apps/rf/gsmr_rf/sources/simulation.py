"""A generator of test signals: tones, a band of noise and a noise floor. Nothing in it imitates a real transmission.

It is used only when the source SIMULATION was chosen, and every frame says so.
"""

from __future__ import annotations

import threading
import time

import numpy as np

from ..api import DeviceInfo, DriverInfo, ReceiverConfig, RfError, Severity, Source
from ..processor import DeviceState, StreamInfo
from ..ring import Ring
from .sdrplay import lna_steps, normalise

LENGTH = 1 << 19
NOISE_DB = -62.0  # total noise in the sampled band at nominal gain, dBFS
TONE_STEP_HZ = 500e3
REFERENCE_REDUCTION = 60  # IF 40 dB and LNA state 4


def test_signal(center_hz: float, rate: float, gain_db: float = 0.0, seed: int = 1, length: int = LENGTH) -> tuple[np.ndarray, np.ndarray]:
    """A block that can be repeated without a phase step. Tones stand at multiples of 500 kHz, or closer in a narrow band."""
    rng = np.random.default_rng(seed)
    z = 10 ** (NOISE_DB / 20) * (rng.standard_normal(length) + 1j * rng.standard_normal(length)) / np.sqrt(2)
    spectrum = np.zeros(length, complex)
    step = TONE_STEP_HZ if rate >= 2e6 else rate / 5
    for m in range(int(np.ceil((center_hz - 0.45 * rate) / step)), int(np.floor((center_hz + 0.45 * rate) / step)) + 1):
        level = -25.0 - 7.0 * (m % 5)
        spectrum[round((m * step - center_hz) / rate * length) % length] += length * 10 ** (level / 20)
    width = max(1, int(0.08 * length))  # a flat band of noise, 8 % of the rate wide, at one fifth of the rate above the centre
    first = int(0.2 * length)
    band = rng.standard_normal(width) + 1j * rng.standard_normal(width)
    spectrum[first : first + width] += band * length * 10 ** (-38 / 20) / np.sqrt(2 * width)
    z += np.fft.ifft(spectrum)
    z *= 32768 * 10 ** (gain_db / 20)
    return tuple(np.clip(np.round(x), -32768, 32767).astype(np.int16) for x in (z.real, z.imag))


class SimulationSource:
    device = DeviceInfo("SYNTHETIC", "Test signal generator", 0, True, True)
    driver = DriverInfo("built-in generator", "1", "")

    def __init__(self, ring: Ring, state: DeviceState):
        self.ring, self.state = ring, state
        self.bandwidth_khz = 0
        self.received = 0
        self._thread: threading.Thread | None = None
        self._halt = threading.Event()

    @property
    def streaming(self) -> bool:
        return self._thread is not None

    def start(self, config: ReceiverConfig) -> ReceiverConfig:
        self.stop()
        config, self.bandwidth_khz = normalise(config)
        reduction = config.if_gain_reduction_db + lna_steps(config.center_hz)[config.lna_state] if config.agc == "OFF" else REFERENCE_REDUCTION
        self.state.agc, self.state.lna_state, self.state.overload = config.agc, config.lna_state, False
        self.state.gain_reduction_db, self.state.system_gain_db = config.if_gain_reduction_db if config.agc == "OFF" else None, None
        try:
            block = test_signal(config.center_hz, config.sample_rate, REFERENCE_REDUCTION - reduction)
        except MemoryError as e:
            raise RfError("INIT_FAILED", repr(e)) from e
        self.ring.mark(StreamInfo(Source.SIMULATION, "Test signal generator", config.center_hz, config.sample_rate, self.bandwidth_khz))
        self._halt.clear()
        self._thread = threading.Thread(target=self._run, args=(*block, config.sample_rate), name="rf-simulation", daemon=True)
        self._thread.start()
        return config

    apply = start

    def _run(self, i: np.ndarray, q: np.ndarray, rate: float) -> None:
        begun, sent, at = time.perf_counter(), 0, 0
        while not self._halt.wait(0.004):
            due = int((time.perf_counter() - begun) * rate) - sent
            if due > rate / 4:  # the computer slept
                begun, sent, due = time.perf_counter(), 0, 0
                self.ring.gap()
            while due > 0:
                n = min(due, 16384, len(i) - at)
                self.ring.push_address(i.ctypes.data + 2 * at, q.ctypes.data + 2 * at, n)
                at = (at + n) % len(i)
                due -= n
                sent += n
                self.received += n

    def poll(self) -> list[tuple[str, Severity, dict]]:
        return []

    def stop(self) -> None:
        if self._thread:
            self._halt.set()
            self._thread.join(2)
            self._thread = None

    def counters(self) -> dict:
        return {"received": self.received, "lost": 0, "settling": 0, "calls": 0, "busy_us": 0.0, "max_us": 0.0}
