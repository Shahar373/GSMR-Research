"""Self-made laboratory audio and measurements (NumPy). Signals are float arrays at 8 kHz, full scale is 1.0."""

from __future__ import annotations

import io
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .codec import FRAME_SAMPLES, SAMPLE_RATE, CodecUnavailable, FullRate

# Vowel-like formant frequencies in Hz, chosen for this generator; they do not describe a real speaker.
VOWELS = {"a": (730, 1090, 2440), "e": (530, 1840, 2480), "i": (290, 2250, 2900), "o": (570, 840, 2410), "u": (300, 870, 2240)}
BANDWIDTHS = (80.0, 100.0, 140.0)


def lab_speech(pattern: str = "a-e-i-o-u-s-a", pitch: float = 118.0, seed: int = 1) -> np.ndarray:
    """Speech-like sound: vowels from a pulse train through three resonators, "s" from noise, "-" as a pause.

    It contains no words and no voice of a person. It exercises the codec with voiced, unvoiced and silent parts.
    """
    rng = np.random.default_rng(seed)
    out = []
    for symbol in pattern:
        if symbol == "-":
            out.append(np.zeros(SAMPLE_RATE // 12))
            continue
        if symbol not in VOWELS and symbol != "s":
            raise ValueError(f"no sound for {symbol!r}")
        n = SAMPLE_RATE * 3 // 10
        if symbol == "s":
            noise = rng.standard_normal(n)
            x = 0.12 * (noise - np.concatenate([[0.0], noise[:-1]]))  # differentiated: more energy at high frequencies
        else:
            glide = pitch * (1 + 0.06 * np.sin(np.linspace(0, np.pi, n)))
            phase = np.cumsum(glide / SAMPLE_RATE)
            x = (np.floor(phase) > np.floor(np.concatenate([[0.0], phase[:-1]]))).astype(float)
            for f, b in zip(VOWELS[symbol], BANDWIDTHS, strict=True):
                x = _resonator(x, f, b)
            x *= 0.4 / np.abs(x).max()
        edge = np.ones(n)
        ramp = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, SAMPLE_RATE // 50))
        edge[:len(ramp)], edge[-len(ramp):] = ramp, ramp[::-1]
        out.append(x * edge)
    x = np.concatenate(out)
    return np.pad(x, (0, -len(x) % FRAME_SAMPLES))


def _resonator(x: np.ndarray, frequency: float, bandwidth: float) -> np.ndarray:
    r = np.exp(-np.pi * bandwidth / SAMPLE_RATE)
    a1, a2 = 2 * r * np.cos(2 * np.pi * frequency / SAMPLE_RATE), -r * r
    y, y1, y2 = np.empty_like(x), 0.0, 0.0
    for i, v in enumerate(x):
        y1, y2 = v + a1 * y1 + a2 * y2, y1
        y[i] = y1
    return y


def to_pcm(x: np.ndarray) -> np.ndarray:
    return np.clip(np.round(np.asarray(x) * 32768), -32768, 32767).astype(np.int16)


def through_full_rate(x: np.ndarray) -> np.ndarray:
    """Encode and decode with libgsm. The result has the same length and no added delay."""
    if len(x) % FRAME_SAMPLES:
        raise ValueError("the signal must consist of whole frames of 160 samples")
    encoder, decoder, pcm = FullRate(), FullRate(), to_pcm(x)
    out = [decoder.decode(encoder.encode([int(v) for v in pcm[i:i + FRAME_SAMPLES]])) for i in range(0, len(pcm), FRAME_SAMPLES)]
    return np.array(out, dtype=float).reshape(-1) / 32768


def write_wav(path: str | Path | io.BytesIO, x: np.ndarray) -> None:
    """Mono, 16 bits. Audio files are ignored by git and refused by the repository check."""
    with wave.open(path if isinstance(path, io.BytesIO) else str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(to_pcm(x).astype("<i2").tobytes())


def read_wav(path: str | Path) -> np.ndarray:
    """Audio supplied by the owner: mono, 16 bits, 8 kHz."""
    with wave.open(str(path), "rb") as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, SAMPLE_RATE):
            raise ValueError("expected mono, 16 bits, 8000 Hz")
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2") / 32768


# ---- measurements


@dataclass(frozen=True, slots=True)
class Levels:
    duration_s: float
    rms_dbfs: float  # a full scale square wave is 0 dBFS
    peak_dbfs: float
    clipped: int  # samples at full scale
    dc: float
    silent_share: float  # frames below -50 dBFS


def _db(power: float) -> float:
    return float(10 * np.log10(max(power, 1e-12)))


def _frames(x: np.ndarray) -> np.ndarray:
    n = len(x) // FRAME_SAMPLES
    return np.asarray(x[:n * FRAME_SAMPLES], dtype=float).reshape(n, FRAME_SAMPLES)


def levels(x: np.ndarray) -> Levels:
    if len(x) < FRAME_SAMPLES:
        raise ValueError("at least one frame of 160 samples is needed")
    x = np.asarray(x, dtype=float)
    power = np.mean(_frames(x) ** 2, axis=1)
    return Levels(len(x) / SAMPLE_RATE, _db(np.mean(x**2)), _db(np.max(np.abs(x)) ** 2), int(np.sum(np.abs(x) >= 32767 / 32768)), float(np.mean(x)),
                  float(np.mean(power < 1e-5)))  # fmt: skip


def segmental_snr(reference: np.ndarray, processed: np.ndarray) -> float:
    """Mean SNR in dB over frames of 20 ms above -50 dBFS, each limited to -10 to 35 dB.

    It measures waveform fidelity. It is not a listening quality score such as PESQ or POLQA, which are not implemented.
    """
    if len(reference) != len(processed):
        raise ValueError("signals must have the same length")
    a, b = _frames(reference), _frames(processed)
    active = np.mean(a**2, axis=1) >= 1e-5
    if not active.any():
        raise ValueError("the reference is silent")
    signal, noise = np.sum(a[active] ** 2, axis=1), np.sum((a[active] - b[active]) ** 2, axis=1)
    return float(np.mean(np.clip(10 * np.log10(signal / np.maximum(noise, 1e-12)), -10, 35)))


def spectrogram(x: np.ndarray, size: int = 256, hop: int = 64) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Times in s, frequencies in Hz, and power in dB relative to a full scale sine, with a Hann window."""
    x = np.asarray(x, dtype=float)
    if len(x) < size:
        raise ValueError(f"at least {size} samples are needed")
    window = np.hanning(size + 1)[:-1]
    starts = np.arange(0, len(x) - size + 1, hop)
    spectrum = np.fft.rfft(np.stack([x[s:s + size] for s in starts]) * window, axis=1)
    level = 20 * np.log10(np.maximum(np.abs(spectrum) / (window.sum() / 2), 1e-6))
    return (starts + size / 2) / SAMPLE_RATE, np.fft.rfftfreq(size, 1 / SAMPLE_RATE), level.T


# ---- codec from declared metadata


@dataclass(frozen=True, slots=True)
class CodecStatus:
    name: str
    status: str  # vocabulary of the capability matrix
    note: str


CODECS = {
    "GSM-FR": CodecStatus("GSM full rate, 13 kbit/s", "OFFICIAL_VECTOR_VERIFIED", "through libgsm, if installed"),
    "GSM-HR": CodecStatus("GSM half rate", "UNSUPPORTED", "no library evaluated"),
    "GSM-EFR": CodecStatus("GSM enhanced full rate", "UNSUPPORTED", "no library evaluated"),
    "AMR": CodecStatus("Adaptive multi-rate", "UNSUPPORTED", "not suitable for group and broadcast calls [EIRENE-SRS, 2.3.2]"),
    "PCM16": CodecStatus("Linear 16 bit samples, 8 kHz", "LAB_FIXTURE_VERIFIED", "little endian"),
}


def identify(metadata: dict, data: bytes) -> tuple[CodecStatus, list[str]]:
    """Codec stated in the fixture metadata, and contradictions between the statement and the octets.

    The codec is never guessed from the octets: many byte sequences would fit several codecs.
    """
    name = metadata.get("codec")
    if name not in CODECS:
        return CodecStatus(str(name), "UNKNOWN", "the metadata must state the codec"), ["no known codec is declared"]
    problems = []
    if metadata.get("origin") not in ("LAB_GENERATED", "OWNER_SUPPLIED"):
        problems.append("the origin must be LAB_GENERATED or OWNER_SUPPLIED")
    if metadata.get("sample_rate", SAMPLE_RATE) != SAMPLE_RATE:
        problems.append("the sample rate must be 8000 Hz")
    if name == "GSM-FR":
        if not data or len(data) % 33:
            problems.append(f"{len(data)} octets are not whole frames of 33 octets")
        elif any(data[i] >> 4 != 0xD for i in range(0, len(data), 33)):
            problems.append("a frame does not start with the signature 0xD")
    elif name == "PCM16" and len(data) % 2:
        problems.append("odd number of octets")
    return CODECS[name], problems


def full_rate_available() -> bool:
    try:
        FullRate()
    except CodecUnavailable:
        return False
    return True
