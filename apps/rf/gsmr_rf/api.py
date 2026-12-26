"""The contract between the measurement engine and an application. Plain data, no Qt, no radio library.

An application talks to the engine only through ``gsmr_rf.client.RfClient`` and receives the objects defined here.
``CONTRACT_VERSION`` changes when a field is removed or changes its meaning. New fields may be added within a version.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum

import numpy as np

CONTRACT_VERSION = 1


class Source(StrEnum):
    LIVE_RF = "LIVE RF"
    SIMULATION = "SIMULATION"
    REPLAY = "REPLAY"


class State(StrEnum):
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    STREAMING = "STREAMING"
    RECONNECTING = "RECONNECTING"  # the device was lost; the engine keeps looking for the same device
    ERROR = "ERROR"  # start failed; nothing runs until the next start command


class Severity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


AGC_MODES = ("OFF", "5HZ", "50HZ", "100HZ")


@dataclass(frozen=True, slots=True)
class DeviceInfo:
    serial: str
    model: str
    hw_version: int
    supported: bool  # this version of the adapter can configure the model
    in_use: bool = False  # selected by this engine


@dataclass(frozen=True, slots=True)
class DriverInfo:
    name: str
    api_version: str
    library: str


@dataclass(frozen=True, slots=True)
class ReceiverConfig:
    center_hz: float = 100e6
    sample_rate: float = 2e6
    bandwidth_khz: int = 0  # 0: the widest filter that fits the sample rate
    lna_state: int = 4  # 0 is the highest gain; the number of states depends on the frequency
    if_gain_reduction_db: int = 40  # 20 to 59; used while the AGC is off
    agc: str = "OFF"
    agc_setpoint_dbfs: int = -30
    rf_notch: bool = False
    dab_notch: bool = False
    ppm: float = 0.0


@dataclass(frozen=True, slots=True)
class AnalysisConfig:
    fft_size: int = 4096
    window: str = "blackman-harris"
    averages: int = 8  # exponential averaging over frames; 1 switches it off
    overlap: float = 0.5
    frame_rate: float = 25.0
    obw_percent: float = 99.0
    span_hz: tuple[float, float] | None = None  # limits peak and occupied bandwidth to this range


@dataclass(frozen=True, slots=True)
class Status:
    source: Source
    state: State
    since: float  # time.time() of the last change of state
    device: DeviceInfo | None = None
    driver: DriverInfo | None = None
    receiver: ReceiverConfig | None = None
    analysis: AnalysisConfig | None = None
    bandwidth_khz: int = 0  # the filter in use, also when "automatic" was requested
    recording: str | None = None
    replay_origin: str | None = None  # where the data of a replay came from
    reconnect_attempts: int = 0


@dataclass(frozen=True, slots=True)
class Measurements:
    noise_floor_db: float  # level per FFT bin, dBFS
    noise_density_db: float  # dBFS in 1 Hz
    total_power_db: float  # all of the sampled band, dBFS
    peak_hz: float
    peak_db: float
    obw_hz: float | None  # None: no signal stands clear of the noise
    obw_low_hz: float | None
    obw_high_hz: float | None


@dataclass(frozen=True, slots=True)
class FrameMeta:
    source: Source
    origin: Source  # differs from ``source`` only in a replay
    device: str  # model and serial number, or the name of the generator
    sequence: int
    time_utc: float  # host clock when the last sample arrived; not a hardware time stamp
    center_hz: float
    sample_rate: float
    bandwidth_khz: int
    fft_size: int
    window: str
    enbw_bins: float
    rbw_hz: float
    ffts: int  # transforms in this frame
    averages: int
    gain_reduction_db: float | None = None  # IF part, as the device reported it
    lna_state: int | None = None
    system_gain_db: float | None = None  # as the API reported it; not a calibration
    agc: str = "OFF"
    overload: bool = False  # reported by the device
    clipping: bool = False  # samples at full scale
    incomplete: bool = False  # samples are missing before or inside this frame
    unit: str = "dBFS"
    calibrated: bool = False  # no source of this version is calibrated

    @property
    def bin_hz(self) -> float:
        return self.sample_rate / self.fft_size

    @property
    def measured(self) -> bool:
        """True for data that came from physical hardware, now or when it was recorded."""
        return self.origin is Source.LIVE_RF

    def frequencies(self) -> np.ndarray:
        return self.center_hz + (np.arange(self.fft_size) - self.fft_size // 2) * self.bin_hz


@dataclass(frozen=True, slots=True)
class SpectrumFrame:
    meta: FrameMeta
    trace_db: np.ndarray  # averaged
    peak_hold_db: np.ndarray
    measurements: Measurements


@dataclass(frozen=True, slots=True)
class WaterfallFrame:
    """One line, not averaged over frames. At most ``WATERFALL_COLUMNS`` wide; each column keeps its highest bin."""

    meta: FrameMeta
    row_db: np.ndarray


WATERFALL_COLUMNS = 2048


@dataclass(frozen=True, slots=True)
class Performance:
    time_utc: float = 0.0
    running_s: float = 0.0
    samples_received: int = 0
    measured_rate: float = 0.0  # samples per second by the host clock
    lost_before_host: int = 0  # gaps in the numbering of the driver
    lost_buffer_full: int = 0  # arrived, but our buffer was full
    skipped_analysis: int = 0  # left out on purpose, because the analysis was too slow
    discarded_settling: int = 0  # not used while the tuner changed
    buffer_fill: float = 0.0  # 0 to 1, now
    buffer_peak: float = 0.0  # 0 to 1, highest since the last report
    callback_mean_us: float = 0.0
    callback_max_us: float = 0.0
    frames: int = 0
    frame_rate: float = 0.0
    frames_replaced: int = 0  # newer frame came before the application took the old one
    processing_mean_ms: float = 0.0  # work for one frame
    processing_p95_ms: float = 0.0
    processing_max_ms: float = 0.0
    latency_mean_ms: float = 0.0  # arrival of the last sample to finished frame
    latency_max_ms: float = 0.0
    engine_cpu_percent: float = 0.0  # 100 is one logical processor
    engine_memory_mb: float = 0.0

    @property
    def lost(self) -> int:
        return self.lost_before_host + self.lost_buffer_full


@dataclass(frozen=True, slots=True)
class Notification:
    code: str  # see gsmr_rf.texts for the codes and their sentences
    severity: Severity
    time_utc: float
    params: dict = field(default_factory=dict)
    detail: str = ""  # technical text for the log


class RfError(Exception):
    """An error with a code that the application can explain to the user."""

    def __init__(self, code: str, detail: str = "", **params):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code, self.detail, self.params = code, detail, params


def to_dict(obj) -> dict:
    return asdict(obj)
