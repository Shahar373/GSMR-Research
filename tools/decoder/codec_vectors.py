#!/usr/bin/env python3
"""Check GSM full rate implementations against the test sequences of ETSI TS 100 961, clause 6.

    codec_vectors.py ts_100961v080200p0.zip

Decoder (configuration 2): *.COD to *.OUT. Encoder (configuration 1): *.INP to *.COD. Names ending in H begin with homing
frames; for those the first frame is not compared, because the state before it is not defined. The archive is not part of the
repository; its digest is in the catalogue under TS-100961.
"""

from __future__ import annotations

import io
import shutil
import subprocess
import sys
import tempfile
import zipfile
from array import array
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decoder"))

from railproto.voice.codec import FRAME_SAMPLES, FullRate, pack, unpack  # noqa: E402


def words(data: bytes) -> array:
    a = array("h")
    a.frombytes(data)
    if sys.byteorder == "big":
        a.byteswap()
    return a


def frames(a: array, n: int) -> list[array]:
    if len(a) % n:
        raise ValueError(f"{len(a)} words are not a multiple of {n}")
    return [a[i:i + n] for i in range(0, len(a), n)]


def load(archive: str) -> dict[str, dict[str, bytes]]:
    """Sequences from the linear PCM disks 1 to 3."""
    out: dict[str, dict[str, bytes]] = {}
    with zipfile.ZipFile(archive) as outer:
        for disk in ("DISK1.ZIP", "DISK2.ZIP", "DISK3.ZIP"):
            with zipfile.ZipFile(io.BytesIO(outer.read(disk))) as z:
                for info in z.infolist():
                    stem, _, kind = info.filename.replace("\\", "/").split("/")[-1].lower().partition(".")
                    if stem.startswith("seq0") or stem.startswith("homing"):
                        out.setdefault(stem, {})[kind] = z.read(info)
    return out


def ffmpeg(coded: bytes) -> array:
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "a.gsm").write_bytes(coded)
        run = subprocess.run(["ffmpeg", "-v", "error", "-f", "gsm", "-i", f"{d}/a.gsm", "-f", "s16le", "-"], capture_output=True, check=True)
    return words(run.stdout)


def compare(got: list, want: list, homing: bool) -> str:
    pairs = list(zip(got, want, strict=True))[1 if homing and len(got) > 1 else 0:]
    equal = sum(list(a) == list(b) for a, b in pairs)
    return f"{equal}/{len(pairs)}"


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    print("sequence   libgsm decoder   libgsm encoder   ffmpeg decoder   (frames equal / compared)")
    for name, files in sorted(load(argv[0]).items()):
        homing = name.endswith("h") or name.startswith("homing")
        row = {"dec": "-", "enc": "-", "ff": "-"}
        coded = [pack(f) for f in frames(words(files["cod"]), 76)]
        if "out" in files:
            want = frames(words(files["out"]), FRAME_SAMPLES)
            c = FullRate(homing)
            row["dec"] = compare([c.decode(f) for f in coded], want, homing)
            if shutil.which("ffmpeg"):
                row["ff"] = compare(frames(ffmpeg(b"".join(coded)), FRAME_SAMPLES), want, homing)
        if "inp" in files:
            c = FullRate(homing)
            row["enc"] = compare([unpack(c.encode(s)) for s in frames(words(files["inp"]), FRAME_SAMPLES)], frames(words(files["cod"]), 76), homing)
        print(f"{name:<10} {row['dec']:>14}   {row['enc']:>14}   {row['ff']:>14}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
