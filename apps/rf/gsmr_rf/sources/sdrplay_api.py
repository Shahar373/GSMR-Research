"""ctypes binding to the SDRplay API 3.15.

Written from the "SDRplay Software Defined Radio API" specification, version 3.15 of 10 May 2024, published by SDRplay
Limited. Only names, values and layouts that are needed to call the library are declared here. The library itself is
proprietary: it is installed by the user, never shipped with this program, and loaded only when a live source is opened.
"""

from __future__ import annotations

import contextlib
import ctypes as C
import os
import sys
from pathlib import Path

from ..api import RfError

API_VERSION = 3.15
DOWNLOAD_PAGE = "https://www.sdrplay.com/api/"
MAX_DEVICES = 16

MODELS = {1: "RSP1", 255: "RSP1A", 2: "RSP2", 3: "RSPduo", 4: "RSPdx", 6: "RSP1B", 7: "RSPdxR2"}
RSP1A_ID, RSP1B_ID = 255, 6

SUCCESS, FAIL, INVALID_PARAM, OUT_OF_RANGE = 0, 1, 2, 3
SERVICE_NOT_RESPONDING, INVALID_SERVICE_VERSION = 14, 24
ERROR_NAMES = (
    "Success", "Fail", "InvalidParam", "OutOfRange", "GainUpdateError", "RfUpdateError", "FsUpdateError", "HwError", "AliasingError",
    "AlreadyInitialised", "NotInitialised", "NotEnabled", "HwVerError", "OutOfMemError", "ServiceNotResponding", "StartPending",
    "StopPending", "InvalidMode", "FailedVerification1", "FailedVerification2", "FailedVerification3", "FailedVerification4",
    "FailedVerification5", "FailedVerification6", "InvalidServiceVersion",
)  # fmt: skip
TEMPORARY_ERRORS = ("GainUpdateError", "RfUpdateError", "FsUpdateError")

TUNER_A = 1
IF_ZERO = 0
BANDWIDTHS_KHZ = (200, 300, 600, 1536, 5000, 6000, 7000, 8000)
AGC = {"OFF": 0, "100HZ": 1, "50HZ": 2, "5HZ": 3}

UPDATE_PPM = 0x2
UPDATE_BIAS_T = 0x10
UPDATE_RF_NOTCH = 0x20
UPDATE_DAB_NOTCH = 0x40
UPDATE_GAIN = 0x8000
UPDATE_FREQUENCY = 0x20000
UPDATE_AGC = 0x1000000
UPDATE_OVERLOAD_ACK = 0x4000000

EVENT_GAIN, EVENT_OVERLOAD, EVENT_REMOVED, EVENT_DUO_MODE, EVENT_FAILURE = range(5)
OVERLOAD_DETECTED = 0


class Device(C.Structure):
    _fields_ = [("serial", C.c_char * 64), ("hw_version", C.c_ubyte), ("tuner", C.c_int), ("duo_mode", C.c_int),
                ("valid", C.c_ubyte), ("duo_sample_freq", C.c_double), ("handle", C.c_void_p)]  # fmt: skip


class _FsFreq(C.Structure):
    _fields_ = [("hz", C.c_double), ("sync_update", C.c_ubyte), ("recalibrate", C.c_ubyte)]


class _SyncUpdate(C.Structure):
    _fields_ = [("sample", C.c_uint), ("period", C.c_uint)]


class _DevRsp1a(C.Structure):
    _fields_ = [("rf_notch", C.c_ubyte), ("dab_notch", C.c_ubyte)]


class _DevRspDx(C.Structure):
    _fields_ = [("hdr", C.c_ubyte), ("bias_t", C.c_ubyte), ("antenna", C.c_int), ("rf_notch", C.c_ubyte), ("dab_notch", C.c_ubyte)]


class DevParams(C.Structure):
    _fields_ = [("ppm", C.c_double), ("fs", _FsFreq), ("sync_update", _SyncUpdate), ("reset_flags", C.c_ubyte * 3), ("mode", C.c_int),
                ("samples_per_packet", C.c_uint), ("rsp1a", _DevRsp1a), ("rsp2_ext_ref", C.c_ubyte), ("duo_ext_ref", C.c_int),
                ("dx", _DevRspDx)]  # fmt: skip


class _GainValues(C.Structure):
    _fields_ = [("current", C.c_float), ("maximum", C.c_float), ("minimum", C.c_float)]


class _Gain(C.Structure):
    _fields_ = [("reduction_db", C.c_int), ("lna_state", C.c_ubyte), ("sync_update", C.c_ubyte), ("minimum_reduction", C.c_int),
                ("values", _GainValues)]  # fmt: skip


class _RfFreq(C.Structure):
    _fields_ = [("hz", C.c_double), ("sync_update", C.c_ubyte)]


class _DcTuner(C.Structure):
    _fields_ = [("calibration", C.c_ubyte), ("speed_up", C.c_ubyte), ("track_time", C.c_int), ("refresh_time", C.c_int)]


class _Tuner(C.Structure):
    _fields_ = [("bandwidth", C.c_int), ("if_type", C.c_int), ("lo_mode", C.c_int), ("gain", _Gain), ("rf", _RfFreq), ("dc", _DcTuner)]


class _DcOffset(C.Structure):
    _fields_ = [("dc", C.c_ubyte), ("iq", C.c_ubyte)]


class _Decimation(C.Structure):
    _fields_ = [("enable", C.c_ubyte), ("factor", C.c_ubyte), ("wide_band", C.c_ubyte)]


class _Agc(C.Structure):
    _fields_ = [("mode", C.c_int), ("setpoint_dbfs", C.c_int), ("attack_ms", C.c_ushort), ("decay_ms", C.c_ushort),
                ("decay_delay_ms", C.c_ushort), ("decay_threshold_db", C.c_ushort), ("sync_update", C.c_int)]  # fmt: skip


class _Control(C.Structure):
    _fields_ = [("dc_offset", _DcOffset), ("decimation", _Decimation), ("agc", _Agc), ("adsb_mode", C.c_int)]


class _TunerRsp2(C.Structure):
    _fields_ = [("bias_t", C.c_ubyte), ("am_port", C.c_int), ("antenna", C.c_int), ("rf_notch", C.c_ubyte)]


class _TunerDuo(C.Structure):
    _fields_ = [("bias_t", C.c_ubyte), ("am_port", C.c_int), ("am_notch", C.c_ubyte), ("rf_notch", C.c_ubyte), ("dab_notch", C.c_ubyte),
                ("reset_slave", C.c_ubyte * 2)]  # fmt: skip


class ChannelParams(C.Structure):
    _fields_ = [("tuner", _Tuner), ("control", _Control), ("rsp1a_bias_t", C.c_ubyte), ("rsp2", _TunerRsp2), ("duo", _TunerDuo),
                ("dx_hdr_bandwidth", C.c_int)]  # fmt: skip


class DeviceParams(C.Structure):
    _fields_ = [("dev", C.POINTER(DevParams)), ("channel_a", C.POINTER(ChannelParams)), ("channel_b", C.POINTER(ChannelParams))]


class ErrorInfo(C.Structure):
    _fields_ = [("file", C.c_char * 256), ("function", C.c_char * 256), ("line", C.c_int), ("message", C.c_char * 1024)]


class StreamParams(C.Structure):
    _fields_ = [("first_sample", C.c_uint), ("gain_changed", C.c_int), ("rf_changed", C.c_int), ("fs_changed", C.c_int),
                ("samples", C.c_uint)]  # fmt: skip


class _GainEvent(C.Structure):
    _fields_ = [("reduction_db", C.c_uint), ("lna_reduction_db", C.c_uint), ("system_gain_db", C.c_double)]


class EventParams(C.Union):
    _fields_ = [("gain", _GainEvent), ("overload", C.c_int), ("duo_mode", C.c_int)]


# Addresses arrive as plain integers, so the callback can copy without building pointer objects.
STREAM_CALLBACK = C.CFUNCTYPE(None, C.c_void_p, C.c_void_p, C.POINTER(StreamParams), C.c_uint, C.c_uint, C.c_void_p)
EVENT_CALLBACK = C.CFUNCTYPE(None, C.c_int, C.c_int, C.POINTER(EventParams), C.c_void_p)


class Callbacks(C.Structure):
    _fields_ = [("stream_a", STREAM_CALLBACK), ("stream_b", STREAM_CALLBACK), ("event", EVENT_CALLBACK)]


_SIGNATURES = {
    "Open": (), "Close": (), "LockDeviceApi": (), "UnlockDeviceApi": (),
    "ApiVersion": (C.POINTER(C.c_float),),
    "GetDevices": (C.POINTER(Device), C.POINTER(C.c_uint), C.c_uint),
    "SelectDevice": (C.POINTER(Device),), "ReleaseDevice": (C.POINTER(Device),),
    "GetDeviceParams": (C.c_void_p, C.POINTER(C.POINTER(DeviceParams))),
    "Init": (C.c_void_p, C.POINTER(Callbacks), C.c_void_p),
    "Uninit": (C.c_void_p,),
    "Update": (C.c_void_p, C.c_int, C.c_uint, C.c_uint),
}  # fmt: skip


def candidate_paths() -> list[Path]:
    """Where the official installers put the library. Only full paths, so no other copy can be picked up by accident."""
    if sys.platform != "win32":
        return [Path("/usr/local/lib/libsdrplay_api.so.3.15"), Path("/usr/local/lib/libsdrplay_api.so.3"), Path("/usr/local/lib/libsdrplay_api.so")]
    import winreg

    roots = []
    for key in (r"SOFTWARE\SDRplay\Service\API", r"SOFTWARE\WOW6432Node\SDRplay\Service\API"):
        with contextlib.suppress(OSError), winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            roots.append(Path(str(winreg.QueryValueEx(k, "Install_Dir")[0])))
    for variable in ("ProgramW6432", "ProgramFiles"):
        if os.environ.get(variable):
            roots.append(Path(os.environ[variable]) / "SDRplay" / "API")
    return list(dict.fromkeys(r / "x64" / "sdrplay_api.dll" for r in roots if r.is_absolute()))


class Library:
    """The loaded library. Every call that fails raises ``RfError``."""

    def __init__(self, path: Path | str | None = None):
        if C.sizeof(C.c_void_p) != 8:
            raise RfError("RUNTIME_LOAD_FAILED", "this program needs a 64-bit Python")
        paths = [Path(path)] if path else candidate_paths()
        found = next((p for p in paths if p.is_file()), None)
        if found is None:
            raise RfError("RUNTIME_MISSING", "looked for " + "; ".join(map(str, paths)))
        try:
            self._dll = C.CDLL(str(found.resolve()))
            for name, arguments in _SIGNATURES.items():
                f = getattr(self._dll, f"sdrplay_api_{name}")
                f.argtypes, f.restype = arguments, C.c_int
            self._last_error = self._dll.sdrplay_api_GetLastError
            self._last_error.argtypes, self._last_error.restype = (C.POINTER(Device),), C.POINTER(ErrorInfo)
        except (OSError, AttributeError) as e:
            raise RfError("RUNTIME_LOAD_FAILED", f"{found}: {e}", path=str(found)) from e
        self.path = found

    def try_call(self, name: str, *arguments) -> int:
        return getattr(self._dll, f"sdrplay_api_{name}")(*arguments)

    def call(self, name: str, *arguments, code: str = "DEVICE_FAILURE") -> None:
        error = self.try_call(name, *arguments)
        if error == SUCCESS:
            return
        detail = f"sdrplay_api_{name}: {error_name(error)}{self._explain()}"
        if error in (SERVICE_NOT_RESPONDING, INVALID_SERVICE_VERSION):
            code = "SERVICE_NOT_RESPONDING"
        raise RfError(code, detail, api_error=error_name(error))

    def _explain(self) -> str:
        info = self._last_error(None)
        text = info.contents.message.decode("utf-8", "replace").strip() if info else ""
        return f" ({text})" if text else ""

    def version(self) -> float:
        value = C.c_float()
        self.call("ApiVersion", C.byref(value))
        return round(value.value, 3)


def error_name(error: int) -> str:
    return ERROR_NAMES[error] if 0 <= error < len(ERROR_NAMES) else f"error {error}"
