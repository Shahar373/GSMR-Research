"""GSM full rate speech through the installed library libgsm, checked against the test sequences of TS 100 961.

The codec itself is not part of this repository. ``FullRate`` binds the shared library with ctypes and fails with a clear
message if it is missing. Frames are the 76 parameters of [TS-100961, Table 1.1]; the 33 octet packing is that of libgsm and
RTP, not a GSM channel format: nothing here reads or writes radio blocks.
"""

from __future__ import annotations

import ctypes
import ctypes.util
from array import array

FRAME_SAMPLES = 160  # 20 ms at 8 kHz
FRAME_OCTETS = 33
SAMPLE_RATE = 8000
SIGNATURE = 0xD
_SUBFRAME = (7, 2, 2, 6, *([3] * 13))  # lag, gain, grid position, block amplitude, 13 pulses
PARAMETER_BITS = (6, 6, 5, 5, 4, 4, 3, 3, *(_SUBFRAME * 4))  # Table 1.1, 260 bits

# Response of an encoder in its home state to 160 samples of value 8 [TS-100961, 4.2, Tables 4.1 a and 4.1 b]
DECODER_HOMING = (9, 23, 15, 8, 7, 3, 3, 2, *((40, 0, 0, 0, *[4] * 13) * 3), 40, 0, 0, 0, *[4] * 4, 3, *[4] * 8)
HOMING_SAMPLE = 8


class CodecUnavailable(RuntimeError):
    pass


def pack(parameters) -> bytes:
    """76 parameters to one 33 octet frame, most significant bit first, after the four signature bits."""
    if len(parameters) != len(PARAMETER_BITS):
        raise ValueError(f"{len(parameters)} parameters instead of {len(PARAMETER_BITS)}")
    word = SIGNATURE
    for value, bits in zip(parameters, PARAMETER_BITS, strict=True):
        if not 0 <= value < 1 << bits:
            raise ValueError(f"parameter {value} does not fit {bits} bits")
        word = word << bits | value
    return word.to_bytes(FRAME_OCTETS, "big")


def unpack(frame: bytes) -> list[int]:
    """Inverse of ``pack``."""
    if len(frame) != FRAME_OCTETS or frame[0] >> 4 != SIGNATURE:
        raise ValueError("not a full rate frame of 33 octets with signature 0xD")
    word, position, out = int.from_bytes(frame, "big"), 260, []
    for bits in PARAMETER_BITS:
        position -= bits
        out.append(word >> position & (1 << bits) - 1)
    return out


class FullRate:
    """One encoder or decoder with its own state. Create a new object to reset it.

    ``homing`` adds the optional reset by homing frames [TS-100961, 4], which libgsm does not implement.
    """

    def __init__(self, homing: bool = False, library: str | None = None):
        self._state, self._homing, self._home = None, homing, True
        path = library or ctypes.util.find_library("gsm")
        try:
            self._lib = ctypes.CDLL(path) if path else None
        except OSError as e:
            raise CodecUnavailable(str(e)) from None
        if self._lib is None:
            raise CodecUnavailable("the shared library libgsm is not installed")
        self._lib.gsm_create.restype = ctypes.c_void_p
        self._lib.gsm_destroy.argtypes = [ctypes.c_void_p]
        self._lib.gsm_decode.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_int16)]
        self._lib.gsm_decode.restype = ctypes.c_int
        self._lib.gsm_encode.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int16), ctypes.POINTER(ctypes.c_ubyte)]
        self._lib.gsm_encode.restype = None
        self._reset()

    def _reset(self) -> None:
        self.__del__()
        self._state = self._lib.gsm_create()
        if not self._state:
            raise CodecUnavailable("libgsm could not allocate its state")

    def __del__(self):
        if getattr(self, "_state", None):
            self._lib.gsm_destroy(self._state)
            self._state = None

    def _after(self, homing_frame: bool) -> None:
        if self._homing and homing_frame:
            self._reset()
        self._home = homing_frame

    def decode(self, frame: bytes) -> array:
        parameters = tuple(unpack(frame))  # also checks the buffer before the library sees it
        first = 8 + len(_SUBFRAME)
        # In the home state the first sub-frame decides [TS-100961, 6.3.3.2]
        homing = parameters[:first] == DECODER_HOMING[:first] if self._home else parameters == DECODER_HOMING
        out = (ctypes.c_int16 * FRAME_SAMPLES)()
        if self._lib.gsm_decode(self._state, bytes(frame), out):
            raise ValueError("libgsm refused the frame")
        forced = self._homing and self._home and homing
        self._after(homing)
        return array("h", [HOMING_SAMPLE] * FRAME_SAMPLES) if forced else array("h", out)

    def encode(self, samples) -> bytes:
        if len(samples) != FRAME_SAMPLES:
            raise ValueError(f"{len(samples)} samples instead of {FRAME_SAMPLES}")
        out = (ctypes.c_ubyte * FRAME_OCTETS)()
        self._lib.gsm_encode(self._state, (ctypes.c_int16 * FRAME_SAMPLES)(*samples), out)
        self._after(all(int(v) >> 3 == HOMING_SAMPLE >> 3 for v in samples))
        return bytes(out)
