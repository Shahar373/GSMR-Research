"""SDRplay RSP1B as a source of samples. Receive only: the hardware has no transmitter.

Life cycle: Open, version check, lock, enumerate, select, unlock, parameters, Init (streams), Update ..., Uninit, Release, Close.
All API calls come from the control thread of the engine. The API calls back from its own thread; that code only copies.
"""

from __future__ import annotations

import ctypes as C
import logging
import time
from collections import deque
from dataclasses import replace

from ..api import AGC_MODES, DeviceInfo, DriverInfo, ReceiverConfig, RfError, Severity, Source
from ..processor import DeviceState, StreamInfo
from ..ring import Ring
from . import sdrplay_api as api

log = logging.getLogger(__name__)

MIN_HZ, MAX_HZ = 1e3, 2e9  # RSP1B datasheet
ADC_MIN, ADC_MAX = 2e6, 10.66e6
DECIMATIONS = (2, 4, 8, 16, 32)
SAMPLE_RATES = (62_500, 125_000, 250_000, 500_000, 1_000_000, 2_000_000, 3_000_000, 4_000_000, 5_000_000, 6_000_000, 7_000_000, 8_000_000,
                9_000_000, 10_000_000)  # fmt: skip
SUPPORTED = {api.RSP1B_ID, api.RSP1A_ID}  # both are configured through the RSP1A structures
STALL_S = 2.0
SETTLE_S = 0.3
UPDATE_ATTEMPTS = 5

# Gain reduction in dB of each LNA state, from the tables in section 5 of the API specification: (below MHz, values).
_LNA = {
    api.RSP1B_ID: ((50, (0, 6, 12, 18, 37, 42, 61)), (420, (0, 6, 12, 18, 20, 26, 32, 38, 57, 62)),
                   (1000, (0, 7, 13, 19, 20, 27, 33, 39, 45, 64)), (2001, (0, 6, 12, 20, 26, 32, 38, 43, 62))),
    api.RSP1A_ID: ((60, (0, 6, 12, 18, 37, 42, 61)), (420, (0, 6, 12, 18, 20, 26, 32, 38, 57, 62)),
                   (1000, (0, 7, 13, 19, 20, 27, 33, 39, 45, 64)), (2001, (0, 6, 12, 20, 26, 32, 38, 43, 62))),
}  # fmt: skip


def lna_steps(center_hz: float, hw_version: int = api.RSP1B_ID) -> tuple[int, ...]:
    table = _LNA.get(hw_version, _LNA[api.RSP1B_ID])
    return next(values for limit, values in table if center_hz / 1e6 < limit)


def adc_plan(sample_rate: float) -> tuple[float, int]:
    """Rate of the converter and decimation for a rate of the delivered samples."""
    if ADC_MIN <= sample_rate <= ADC_MAX:
        return float(sample_rate), 1
    for d in DECIMATIONS:
        if ADC_MIN <= sample_rate * d <= ADC_MAX:
            return float(sample_rate * d), d
    raise RfError("BAD_SETTING", f"sample rate {sample_rate}", setting="sample_rate", value=sample_rate)


def adc_bits(adc_rate: float) -> int:
    """Resolution of the converter, from the datasheet."""
    return 14 if adc_rate <= 6.048e6 else 12 if adc_rate <= 8.064e6 else 10 if adc_rate <= 9.216e6 else 8


def bandwidth_choices(sample_rate: float) -> tuple[int, ...]:
    """Filters that are not wider than the delivered band. The narrowest is always possible, because decimation filters too."""
    return tuple(b for b in api.BANDWIDTHS_KHZ if b * 1e3 <= sample_rate) or api.BANDWIDTHS_KHZ[:1]


def setpoint_range(adc_rate: float) -> tuple[int, int]:
    return (-72 if adc_rate < 8.064e6 else -60 if adc_rate <= 9.216e6 else -48), -20


def normalise(c: ReceiverConfig, hw_version: int = api.RSP1B_ID) -> tuple[ReceiverConfig, int]:
    """Settings that the device accepts, and the filter to use."""
    center = min(max(float(c.center_hz), MIN_HZ), MAX_HZ)
    rate = min(max(float(c.sample_rate), SAMPLE_RATES[0]), ADC_MAX)
    adc, _ = adc_plan(rate)
    choices = bandwidth_choices(rate)
    bandwidth = c.bandwidth_khz if c.bandwidth_khz in choices else 0
    low, high = setpoint_range(adc)
    fixed = replace(
        c, center_hz=center, sample_rate=rate, bandwidth_khz=bandwidth, lna_state=min(max(int(c.lna_state), 0), len(lna_steps(center, hw_version)) - 1),
        if_gain_reduction_db=min(max(int(c.if_gain_reduction_db), 20), 59), agc=c.agc if c.agc in AGC_MODES else "OFF",
        agc_setpoint_dbfs=min(max(int(c.agc_setpoint_dbfs), low), high), ppm=min(max(float(c.ppm), -100.0), 100.0))  # fmt: skip
    return fixed, bandwidth or choices[-1]


class SdrplaySource:
    def __init__(self, ring: Ring, state: DeviceState, serial: str | None = None, library: str | None = None, allow_untested_api: bool = False):
        self.ring, self.state, self.serial = ring, state, serial
        self._library_path, self._allow_untested = library, allow_untested_api
        self.device: DeviceInfo | None = None
        self.driver: DriverInfo | None = None
        self.bandwidth_khz = 0
        self._lib: api.Library | None = None
        self._open = False
        self._selected: api.Device | None = None
        self._params = None
        self._streaming = False
        self._callbacks: api.Callbacks | None = None
        self._config: ReceiverConfig | None = None
        self._events: deque = deque(maxlen=256)  # from the API thread
        self._tuned: StreamInfo | None = None  # what the samples are that go into the ring now
        self._settling: StreamInfo | None = None  # samples are not used until the tuner reports the change
        self._settle_until = 0.0
        self._gain: tuple[ReceiverConfig, float] | None = None  # new gain, and until when to wait for the driver's flag
        self._acknowledge = False
        # written by the callback only
        self.received = self.lost = self.settling = self.calls = 0
        self.busy_ns = self.max_ns = 0
        self._previous: tuple[int, int] | None = None
        self._unit = 0  # how much the driver's numbering grows per delivered sample; learned
        self._decimation = 1
        self._last_samples = 0.0

    # ---- the API as a whole
    def open(self) -> None:
        if self._open:
            return
        if self._lib is None:
            self._lib = api.Library(self._library_path)
        self._lib.call("Open", code="SERVICE_NOT_RESPONDING")
        self._open = True
        try:
            version = self._lib.version()
            newer = self._allow_untested and api.API_VERSION < version < 4
            if abs(version - api.API_VERSION) > 0.001 and not newer:
                raise RfError("API_VERSION", f"found {version}", found=f"{version:g}", needed=f"{api.API_VERSION:g}")
            self.driver = DriverInfo("SDRplay API", f"{version:g}", str(self._lib.path))
        except RfError:
            self.close()
            raise

    def close(self) -> None:
        if self._open:
            self._open = False
            error = self._lib.try_call("Close")
            if error:
                log.warning("Close: %s", api.error_name(error))

    def _enumerate(self) -> list[api.Device]:
        found, count = (api.Device * api.MAX_DEVICES)(), C.c_uint()
        self._lib.call("GetDevices", found, C.byref(count), api.MAX_DEVICES)
        return [found[i] for i in range(min(count.value, api.MAX_DEVICES))]

    def list_devices(self) -> list[DeviceInfo]:
        """Devices that are free, and the one in use here. A device that another program uses is not reported by the API."""
        self.open()
        devices = [self._describe(d) for d in self._enumerate()]
        if self.device and all(d.serial != self.device.serial for d in devices):
            devices.insert(0, self.device)
        return devices

    @staticmethod
    def _describe(d: api.Device) -> DeviceInfo:
        return DeviceInfo(d.serial.decode("ascii", "replace"), api.MODELS.get(d.hw_version, f"model {d.hw_version}"), d.hw_version, d.hw_version in SUPPORTED)

    # ---- streaming
    def start(self, config: ReceiverConfig) -> ReceiverConfig:
        try:
            self.open()
            self._select()
            config = self._init(config)
        except BaseException:
            self.stop()
            raise
        return config

    def _select(self) -> None:
        self._lib.call("LockDeviceApi")
        try:
            found = self._enumerate()
            free = [d for d in found if d.valid]
            if self.serial:
                free = [d for d in free if d.serial.decode("ascii", "replace") == self.serial]
            usable = [d for d in free if d.hw_version in SUPPORTED]
            if not usable:
                if free:
                    raise RfError("DEVICE_UNSUPPORTED", model=self._describe(free[0]).model)
                if any(not d.valid for d in found):
                    raise RfError("DEVICE_NOT_READY", "the API lists a device that is not ready")
                if self.serial:
                    raise RfError("DEVICE_NOT_FOUND", f"{len(found)} other devices", serial=self.serial)
                raise RfError("NO_DEVICE", f"{len(found)} devices in the list")
            chosen = usable[0]
            chosen.tuner = api.TUNER_A
            self._lib.call("SelectDevice", C.byref(chosen), code="DEVICE_BUSY")
            self._selected = chosen
        finally:
            self._lib.try_call("UnlockDeviceApi")
        self.device = replace(self._describe(chosen), in_use=True)
        pointer = C.POINTER(api.DeviceParams)()
        self._lib.call("GetDeviceParams", chosen.handle, C.byref(pointer), code="INIT_FAILED")
        if not pointer or not pointer.contents.dev or not pointer.contents.channel_a:
            raise RfError("INIT_FAILED", "the API returned no parameters")
        self._params = pointer

    def _write(self, c: ReceiverConfig, bandwidth: int) -> None:
        dev, channel = self._params.contents.dev.contents, self._params.contents.channel_a.contents
        adc, decimation = adc_plan(c.sample_rate)
        dev.fs.hz, dev.ppm = adc, c.ppm
        dev.rsp1a.rf_notch, dev.rsp1a.dab_notch = int(c.rf_notch), int(c.dab_notch)
        channel.rsp1a_bias_t = 0  # never put a voltage on the antenna socket
        channel.tuner.bandwidth, channel.tuner.if_type = bandwidth, api.IF_ZERO
        channel.tuner.rf.hz = c.center_hz
        channel.tuner.gain.reduction_db, channel.tuner.gain.lna_state = c.if_gain_reduction_db, c.lna_state
        channel.control.decimation.enable, channel.control.decimation.factor = int(decimation > 1), decimation
        channel.control.dc_offset.dc = channel.control.dc_offset.iq = 1
        channel.control.agc.mode, channel.control.agc.setpoint_dbfs = api.AGC[c.agc], c.agc_setpoint_dbfs

    def _init(self, config: ReceiverConfig) -> ReceiverConfig:
        config, bandwidth = normalise(config, self.device.hw_version)
        self._write(config, bandwidth)
        self._config, self.bandwidth_khz = config, bandwidth
        self._decimation, self._unit, self._previous = adc_plan(config.sample_rate)[1], 0, None
        self._settling = self._gain = None
        self._publish(config)
        self.state.gain_reduction_db, self.state.system_gain_db, self.state.overload = config.if_gain_reduction_db, None, False
        self._tuned = self._info(config)
        self.ring.mark(self._tuned)
        if self._callbacks is None:
            nothing = api.STREAM_CALLBACK(lambda *_: None)
            self._callbacks = api.Callbacks(api.STREAM_CALLBACK(self._on_samples), nothing, api.EVENT_CALLBACK(self._on_event))
        self._last_samples = time.perf_counter()
        self._lib.call("Init", self._selected.handle, C.byref(self._callbacks), None, code="INIT_FAILED")
        self._streaming = True
        self._read_gain()
        return config

    def _info(self, c: ReceiverConfig) -> StreamInfo:
        return StreamInfo(Source.LIVE_RF, f"{self.device.model} {self.device.serial}", c.center_hz, c.sample_rate, self.bandwidth_khz)

    def _publish(self, c: ReceiverConfig) -> None:
        self.state.agc, self.state.lna_state = c.agc, c.lna_state
        if c.agc == "OFF":
            self.state.gain_reduction_db = c.if_gain_reduction_db

    def _read_gain(self) -> None:
        gain = self._params.contents.channel_a.contents.tuner.gain
        self.state.system_gain_db = round(float(gain.values.current), 2) or self.state.system_gain_db

    def apply(self, config: ReceiverConfig) -> ReceiverConfig:
        """Change settings while streaming. Rate and filter need a restart of the stream, the others do not."""
        if not self._streaming:
            raise RfError("UPDATE_FAILED", "not streaming")
        old = self._config
        new, bandwidth = normalise(config, self.device.hw_version)
        if (new.sample_rate, bandwidth) != (old.sample_rate, self.bandwidth_khz):
            self._streaming = False
            self._lib.call("Uninit", self._selected.handle)
            return self._init(new)
        flags = 0
        if new.agc != old.agc or new.agc_setpoint_dbfs != old.agc_setpoint_dbfs:
            flags |= api.UPDATE_AGC
        if new.lna_state != old.lna_state or new.agc == "OFF" and (old.agc != "OFF" or new.if_gain_reduction_db != old.if_gain_reduction_db):
            flags |= api.UPDATE_GAIN
        flags |= api.UPDATE_PPM if new.ppm != old.ppm else 0
        flags |= api.UPDATE_RF_NOTCH if new.rf_notch != old.rf_notch else 0
        flags |= api.UPDATE_DAB_NOTCH if new.dab_notch != old.dab_notch else 0
        moved = new.center_hz != old.center_hz
        if not flags and not moved:
            self._config = new
            return new
        reduction = self._params.contents.channel_a.contents.tuner.gain.reduction_db
        self._write(new, bandwidth)
        if new.agc != "OFF":  # while the AGC runs, this value belongs to the API
            self._params.contents.channel_a.contents.tuner.gain.reduction_db = reduction
        try:
            if flags:
                if flags & (api.UPDATE_GAIN | api.UPDATE_AGC):
                    self._gain = (new, time.perf_counter() + 60)  # set to the real limit when the call returns
                self._update(flags)
                if gain := self._gain:
                    self._gain = (gain[0], time.perf_counter() + SETTLE_S)
            if moved:
                self._settle_until = time.perf_counter() + 60  # set to the real limit when the call returns
                self._settling = self._info(new)
                self._update(api.UPDATE_FREQUENCY)
                self._settle_until = time.perf_counter() + SETTLE_S
        except RfError:
            self._settling = self._gain = None
            self._write(old, self.bandwidth_khz)
            raise
        self._config = new
        self._read_gain()
        return new

    def _update(self, flags: int) -> None:
        """The specification does not say whether an update error can be temporary, so it is tried again for a short time."""
        for left in reversed(range(UPDATE_ATTEMPTS)):
            try:
                self._lib.call("Update", self._selected.handle, api.TUNER_A, flags, 0, code="UPDATE_FAILED")
                return
            except RfError as e:
                if not left or e.params["api_error"] not in api.TEMPORARY_ERRORS:
                    raise
            time.sleep(0.02)

    # ---- calls from the API thread: short, no waiting, no exceptions
    def _on_samples(self, i, q, params, n, reset, _context):
        begun = time.perf_counter_ns()
        try:
            p = params[0]
            first = p.first_sample
            if reset:
                self._previous = None
                self.ring.gap()
            elif self._previous is not None:
                self._check_numbering(first)
            self._previous = (first, n)
            self.received += n
            self._last_samples = begun / 1e9
            if self._settling is not None:
                if not p.rf_changed and begun / 1e9 < self._settle_until:
                    self.settling += n
                    return
                self._tuned = self._settling
                self.ring.mark(self._tuned)
                self._settling = None
            if self._gain is not None and (p.gain_changed or begun / 1e9 >= self._gain[1]):
                self._publish(self._gain[0])
                self.ring.mark(self._tuned)  # the frequency may still be the earlier one
                self._gain = None
            self.ring.push_address(i, q, n)
        except Exception as e:  # noqa: BLE001  an exception must not reach the C code
            self._events.append(("CALLBACK", repr(e)))
        finally:
            spent = time.perf_counter_ns() - begun
            self.calls += 1
            self.busy_ns += spent
            if spent > self.max_ns:
                self.max_ns = spent

    def _check_numbering(self, first: int) -> None:
        before, n = self._previous
        step = (first - before) & 0xFFFFFFFF
        if self._unit == 0:  # it is not documented whether decimated samples are counted before or after decimation
            self._unit = 1 if step == n else self._decimation if step == n * self._decimation else 0
        elif step != n * self._unit:
            self.ring.gap()
            missing = step // self._unit - n
            if 0 < missing < 2**30:
                self.lost += missing

    def _on_event(self, event, _tuner, params, _context):
        try:
            if event == api.EVENT_GAIN:
                gain = params[0].gain
                self.state.gain_reduction_db, self.state.system_gain_db = gain.reduction_db, round(gain.system_gain_db, 2)
            elif event == api.EVENT_OVERLOAD:
                self.state.overload = params[0].overload == api.OVERLOAD_DETECTED
                self._events.append(("OVERLOAD", self.state.overload))
            elif event in (api.EVENT_REMOVED, api.EVENT_FAILURE):
                self._events.append(("LOST", "removed" if event == api.EVENT_REMOVED else "failure"))
        except Exception as e:  # noqa: BLE001
            self._events.append(("CALLBACK", repr(e)))

    # ---- control thread
    def poll(self) -> list[tuple[str, Severity, dict]]:
        news = []
        while self._events:
            kind, value = self._events.popleft()
            if kind == "LOST":
                raise RfError("DEVICE_LOST", f"reported by the API: {value}")
            if kind == "OVERLOAD":
                self._acknowledge = True
                news.append(("OVERLOAD" if value else "OVERLOAD_ENDED", Severity.WARNING if value else Severity.INFO, {}))
            else:
                log.error("callback failed: %s", value)
                news.append(("CALLBACK_FAILED", Severity.ERROR, {"detail": value}))
        if self._acknowledge:  # the API sends the next message only after this; a failure is no reason to stop measuring
            error = self._lib.try_call("Update", self._selected.handle, api.TUNER_A, api.UPDATE_OVERLOAD_ACK, 0)
            self._acknowledge = error != 0
        if self._streaming and time.perf_counter() - self._last_samples > STALL_S:
            raise RfError("DEVICE_LOST", f"no samples for {STALL_S:g} s")
        return news

    def stop(self) -> None:
        if self._lib is None:
            return
        if self._selected is not None:
            selected, self._selected, self._params = self._selected, None, None
            for name, argument in (("Uninit", selected.handle), ("ReleaseDevice", C.byref(selected))):
                if name == "Uninit" and not self._streaming:
                    continue
                error = self._lib.try_call(name, argument)
                if error:
                    log.warning("%s: %s", name, api.error_name(error))
        self._streaming, self.device = False, None
        self._events.clear()
        self._acknowledge = False
        self.close()

    @property
    def streaming(self) -> bool:
        return self._streaming

    def counters(self) -> dict:
        calls, busy, worst, self.calls, self.busy_ns, self.max_ns = self.calls, self.busy_ns, self.max_ns, 0, 0, 0
        return {"received": self.received, "lost": self.lost, "settling": self.settling, "calls": calls, "busy_us": busy / 1e3, "max_us": worst / 1e3}
