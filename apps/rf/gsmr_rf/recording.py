"""Recordings of measurements: averaged spectra with their settings. Samples are never written, so a recording holds
levels over frequency and time, and no content of a transmission can be recovered from it.

File: the line ``GSMR-RF-SPECTRA 1``, a JSON line about the recording, then records. A record has two lengths (32 bit,
little endian), the settings and measurements as JSON, and the levels as 16-bit integers in hundredths of a dB.
"""

from __future__ import annotations

import json
import os
import queue
import struct
import threading
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from . import __version__
from .api import FrameMeta, Measurements, RfError, Source, SpectrumFrame

MAGIC = b"GSMR-RF-SPECTRA 1\n"
SUFFIX = ".rfrec"
LIMIT_BYTES = 2 << 30
_HEAD = struct.Struct("<II")
_MAX_META, _MAX_BINS = 1 << 16, 1 << 16


def _encode(frame: SpectrumFrame) -> bytes:
    meta = json.dumps({"meta": asdict(frame.meta), "measurements": asdict(frame.measurements)}, allow_nan=False).encode()
    levels = np.clip(np.round(frame.trace_db * 100), -32768, 32767).astype("<i2").tobytes()
    return _HEAD.pack(len(meta), len(frame.trace_db)) + meta + levels


class Recorder:
    """Writes on its own thread. If the disk is too slow, frames are left out and counted; the measurement never waits."""

    def __init__(self, path: Path | str, source: Source, limit: int = LIMIT_BYTES):
        self.path, self.limit = Path(path), limit
        self.written = self.left_out = 0
        self.error: str | None = None
        self._queue: queue.Queue = queue.Queue(maxsize=64)
        try:
            self._file = open(self.path, "xb")  # noqa: SIM115  never overwrites
            about = {"program": f"gsmr_rf {__version__}", "origin": source, "unit": "dBFS", "calibrated": False, "contains_samples": False}
            self._file.write(MAGIC + json.dumps(about).encode() + b"\n")
        except OSError as e:
            raise RfError("RECORDING_FAILED", str(e), path=str(self.path)) from e
        self._thread = threading.Thread(target=self._run, name="rf-recorder", daemon=True)
        self._thread.start()

    def add(self, frame: SpectrumFrame) -> None:
        if self.error is None:
            try:
                self._queue.put_nowait(frame)
            except queue.Full:
                self.left_out += 1

    def _run(self) -> None:
        with self._file as file:
            while (frame := self._queue.get()) is not None:
                if self.error:
                    continue
                try:
                    data = _encode(frame)
                    if file.tell() + len(data) > self.limit:
                        self.error = "limit"
                        continue
                    file.write(data)
                    self.written += 1
                except (OSError, ValueError) as e:
                    self.error = str(e)

    def close(self) -> None:
        self._queue.put(None)
        self._thread.join(10)


class Recording:
    """Reads a recording. A file that was cut off ends at the last complete record."""

    def __init__(self, path: Path | str):
        self.path = Path(path)
        self._file = None
        try:
            self._file = open(self.path, "rb")  # noqa: SIM115
            if self._file.readline(64) != MAGIC:
                raise ValueError("not a recording of this program")
            self.about = json.loads(self._file.readline(4096))
            self.origin = Source(self.about["origin"])
            self._size = os.fstat(self._file.fileno()).st_size
        except (OSError, ValueError, KeyError, TypeError) as e:
            self.close()
            raise RfError("REPLAY_FILE", str(e), path=str(self.path)) from e
        self._begin = self._file.tell()

    def rewind(self) -> None:
        self._file.seek(self._begin)

    def __iter__(self):
        while (frame := self.next()) is not None:
            yield frame

    def next(self) -> SpectrumFrame | None:
        head = self._file.read(_HEAD.size)
        if len(head) < _HEAD.size:
            return None
        n_meta, bins = _HEAD.unpack(head)
        try:
            if n_meta > _MAX_META or bins > _MAX_BINS or self._file.tell() + n_meta + 2 * bins > self._size:
                if n_meta <= _MAX_META and bins <= _MAX_BINS:
                    return None  # cut off
                raise ValueError("damaged record")
            content = json.loads(self._file.read(n_meta))
            fields = content["meta"]
            fields["origin"], fields["source"] = Source(fields["origin"]), Source.REPLAY
            meta = FrameMeta(**fields)
            if meta.fft_size != bins or meta.origin is not self.origin or not meta.sample_rate > 0:
                raise ValueError("record does not fit its description")
            levels = np.frombuffer(self._file.read(2 * bins), "<i2").astype(np.float32) / 100
            return SpectrumFrame(replace(meta, calibrated=False), levels, levels, Measurements(**content["measurements"]))
        except (ValueError, KeyError, TypeError) as e:
            raise RfError("REPLAY_FILE", str(e), path=str(self.path)) from e

    def close(self) -> None:
        if self._file:
            self._file.close()
