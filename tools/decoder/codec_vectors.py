#!/usr/bin/env python3
"""Check GSM full rate implementations against the test sequences of ETSI TS 100 961, clause 6.

    codec_vectors.py ts_100961v080200p0.zip

Decoder (configuration 2): *.COD to *.OUT. Encoder (configuration 1): *.INP to *.COD. Names ending in H begin with homing
frames; for those the first frame is not compared, because the state before it is not defined. SEQSYNC and BITSYNC test the
search for the frame position [6.3.3.3]. The 8 bit sequences are stored in self-extracting DOS programs; they are read as
ZIP data and never run. The conversion of G.711 needed for them is in this tool only. The archive is not part of the
repository; its digest is in the catalogue under TS-100961.
"""

from __future__ import annotations

import io
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from array import array
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "decoder"))

from railproto.voice.codec import DECODER_HOMING, FRAME_SAMPLES, HOMING_SAMPLE, FullRate, pack, unpack  # noqa: E402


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


def names(z: zipfile.ZipFile, wanted: str) -> dict[str, dict[str, bytes]]:
    out: dict[str, dict[str, bytes]] = {}
    for info in z.infolist():
        stem, _, kind = info.filename.replace("\\", "/").split("/")[-1].lower().partition(".")
        if re.fullmatch(wanted, stem):
            out.setdefault(stem, {})[kind] = z.read(info)
    return out


def load(archive: str) -> tuple[dict, dict, dict]:
    """Linear sequences (disks 1 to 3), synchronisation sequences (disk 3), and the 8 bit ones by law (disks 4 and 5)."""
    linear, sync, companded = {}, {}, {"A": {}, "u": {}}
    with zipfile.ZipFile(archive) as outer:
        for k in (1, 2, 3):
            with zipfile.ZipFile(io.BytesIO(outer.read(f"DISK{k}.ZIP"))) as z:
                linear |= names(z, r"seq0\d+h?|homing\d+")
                sync |= names(z, r"sync\d+|seqsync|bitsync")
        for k, law in ((4, "A"), (5, "u")):
            with zipfile.ZipFile(io.BytesIO(outer.read(f"DISK{k}.ZIP"))) as z:
                for info in z.infolist():
                    if info.filename.lower().endswith(".exe"):
                        with zipfile.ZipFile(io.BytesIO(z.read(info))) as inner:
                            companded[law] |= names(inner, r".*")
    return linear, sync, companded


# ---- G.711, on samples of 16 bits, left justified
def expand(law: str, v: int) -> int:
    if law == "A":
        positive, v = v > 127, (v ^ 0x55) & 0x7F
        exponent, m = v >> 4, v & 15
        m = ((m + 16 if exponent else m) << 4) + 8
        m <<= max(0, exponent - 1)
        return m if positive else -m
    positive, v = v > 127, ~v & 0x7F
    exponent, m = v >> 4, v & 15
    m = ((2 * m + 33) << exponent) - 33 << 2
    return m if positive else -m


def compress(law: str, v: int) -> int:
    positive, m = v >= 0, v if v >= 0 else ~v
    if law == "A":
        m >>= 4
        exponent = max(0, m.bit_length() - 4)
        m = (m >> max(0, exponent - 1) & 15) | exponent << 4
        return (m | 0x80 * positive) ^ 0x55
    m = min((m >> 2) + 33, 0x1FFF)
    exponent = m.bit_length() - 6
    return ~(exponent << 4 | m >> exponent + 1 & 15) & 0x7F | 0x80 * positive


def ffmpeg(coded: bytes) -> array:
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "a.gsm").write_bytes(coded)
        run = subprocess.run(["ffmpeg", "-v", "error", "-f", "gsm", "-i", f"{d}/a.gsm", "-f", "s16le", "-"], capture_output=True, check=True)
    return words(run.stdout)


def compare(got: list, want: list, homing: bool) -> str:
    pairs = list(zip(got, want, strict=True))[1 if homing and len(got) > 1 else 0:]
    equal = sum(list(a) == list(b) for a, b in pairs)
    return f"{equal}/{len(pairs)}"


def position(samples: array, published: list[bytes]) -> str:
    """Delay the synchronisation frame by n samples, filled up with homing samples; the fourth frame must be number n."""
    equal, other = 0, []
    for n, cod in enumerate(published):
        c, late = FullRate(homing=True), array("h", [HOMING_SAMPLE] * n) + samples
        coded = [unpack(c.encode(late[k * FRAME_SAMPLES:(k + 1) * FRAME_SAMPLES])) for k in range(4)]
        if coded[2] == list(DECODER_HOMING) and coded[3] == list(words(cod)):
            equal += 1
        else:
            other.append(f"{n} (published file equals number {published.index(cod)})" if published.index(cod) < n else str(n))
    return f"{equal}/{len(published)}" + (f"; different: {', '.join(other)}" if other else "")


def bits(sync: dict) -> list[int]:
    """Numbers of the triplets of homing frames, each shifted by one bit more, that an encoder recognises."""
    triplets, found = frames(words(sync["bitsync"]["inp"]), 3 * FRAME_SAMPLES), []
    for k, t in enumerate(triplets):
        c = FullRate(homing=True)
        if [unpack(c.encode(x)) for x in frames(t, FRAME_SAMPLES)][-1] == list(DECODER_HOMING):
            found.append(k + 1)
    return found


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    print("sequence   libgsm decoder   libgsm encoder   ffmpeg decoder   (frames equal / compared)")
    linear, sync, companded = load(argv[0])
    for name, files in sorted(linear.items()):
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
    print(f"bit position: triplets {bits(sync)} of 13 give the homing frame")
    print("frame position, linear:", position(words(sync["seqsync"]["inp"]), [sync[f"sync{n:03d}"]["cod"] for n in range(160)]))
    for law, x in companded.items():
        end = law.lower()
        samples = array("h", [expand(law, v) for v in x[f"seqsyn_{end}"]["inp"]])
        print(f"frame position, {law}-law:", position(samples, [x[f"syn{n:03d}_{end}"]["cod"] for n in range(160)]))
    print("sequence   law   decoder with compression   encoder with expansion")
    for law, x in companded.items():
        for name, files in sorted(x.items()):
            if name.startswith(("syn", "seqsyn")):
                continue
            stem = name[:-2].replace("hom01", "homing01")
            homing, row = stem.endswith("h") or stem.startswith("homing"), ["-", "-"]
            if "out" in files:
                c = FullRate(homing)
                got = [[compress(law, v) for v in c.decode(pack(f))] for f in frames(words(linear[stem]["cod"]), 76)]
                row[0] = compare(got, [files["out"][k:k + 160] for k in range(0, len(files["out"]), 160)], homing)
            if "inp" in files:
                c = FullRate(homing)
                heard = [[expand(law, v) for v in files["inp"][k:k + 160]] for k in range(0, len(files["inp"]), 160)]
                row[1] = compare([unpack(c.encode(h)) for h in heard], frames(words(files["cod"]), 76), homing)
            print(f"{name:<10} {law:>3} {row[0]:>26} {row[1]:>24}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
