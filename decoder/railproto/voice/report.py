"""Laboratory page with playback, waveform, spectrogram, measurements and call time lines, as one HTML file."""

from __future__ import annotations

import base64
import io
import struct
import zlib
from html import escape

import numpy as np

from .audio import full_rate_available, lab_speech, levels, segmental_snr, spectrogram, through_full_rate, write_wav
from .calls import PRIORITIES, SCENARIOS, Scenario, State
from .codec import SAMPLE_RATE

RAMP = ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]  # one hue, light is quiet
COLOURS = {State.SETUP: "#f2a600", State.ALERTING: "#f2a600", State.ACTIVE: "#257de0", State.TALKING: "#f47230", State.LISTENING: "#00b894"}
WORDS = {State.SETUP: "setup", State.ALERTING: "alerting", State.ACTIVE: "connected", State.TALKING: "talking", State.LISTENING: "listening"}
WIDTH, LEFT = 760, 70
STYLE = """body{font:14px system-ui,sans-serif;color:#191919;background:#fff;max-width:880px;margin:24px auto;padding:0 16px}
h2{font-size:17px;margin:28px 0 4px}p{margin:4px 0 10px;color:#444}svg{display:block;max-width:100%}svg text{font:11px system-ui,sans-serif;fill:#555}
table{border-collapse:collapse;margin:8px 0}td,th{padding:3px 12px 3px 0;text-align:left;border-bottom:1px solid #e5e5e5;font-variant-numeric:tabular-nums}
audio{display:block;margin:6px 0}.he{direction:rtl;text-align:right}.key{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 4px 0 12px}"""


def png(image: np.ndarray) -> bytes:
    """8 bit RGB image, rows from the top."""
    h, w, _ = image.shape
    raw = b"".join(b"\0" + row.tobytes() for row in image.astype(np.uint8))

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def _ticks(end: float, step: float, height: int, unit: str = " s") -> str:
    out = []
    for k in range(int(end / step + 1e-9) + 1):
        x = LEFT + k * step / end * (WIDTH - LEFT)
        anchor = "end" if x > WIDTH - 12 else "middle"
        out.append(f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{height}" stroke="#e5e5e5"/>'
                   f'<text x="{x:.1f}" y="{height + 14}" text-anchor="{anchor}">{k * step:g}{unit}</text>')  # fmt: skip
    return "".join(out)


def waveform_svg(x: np.ndarray, title: str) -> str:
    """Smallest and largest sample for every pixel, so short peaks stay visible."""
    n, h = WIDTH - LEFT, 110
    edges = np.linspace(0, len(x), n + 1).astype(int)
    high = [x[a:max(b, a + 1)].max() for a, b in zip(edges[:-1], edges[1:], strict=True)]
    low = [x[a:max(b, a + 1)].min() for a, b in zip(edges[:-1], edges[1:], strict=True)]
    points = [f"{LEFT + i},{h / 2 * (1 - v):.1f}" for i, v in enumerate(high)] + [f"{LEFT + i},{h / 2 * (1 - v) + 0.6:.1f}" for i, v in reversed(list(enumerate(low)))]
    axis = "".join(f'<text x="{LEFT - 6}" y="{h / 2 * (1 - v) + 4:.0f}" text-anchor="end">{v:g}</text>' for v in (0.5, 0, -0.5))
    return (f'<svg viewBox="0 0 {WIDTH} {h + 20}" role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>{_ticks(len(x) / SAMPLE_RATE, 0.5, h)}{axis}'
            f'<polygon points="{" ".join(points)}" fill="#257de0"/></svg>')  # fmt: skip


def spectrogram_svg(x: np.ndarray, title: str, floor: float = -80.0, ceiling: float = -20.0) -> str:
    _, _, level = spectrogram(x)
    ramp = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in RAMP], dtype=float)
    t = np.clip((level[::-1] - floor) / (ceiling - floor), 0, 1) * (len(RAMP) - 1)
    image = np.stack([np.interp(t, np.arange(len(RAMP)), ramp[:, c]) for c in range(3)], axis=2)
    data = base64.b64encode(png(np.round(image))).decode()
    h = 170
    axis = "".join(f'<text x="{LEFT - 6}" y="{h * (1 - f / 4) + (10 if f == 4 else 4):.0f}" text-anchor="end">{f} kHz</text>' for f in range(5))
    key = "".join(f'<rect x="{LEFT + i * 22}" y="{h + 24}" width="22" height="9" fill="{c}"/>' for i, c in enumerate(RAMP))
    end = LEFT + 22 * len(RAMP)
    return (f'<svg viewBox="0 0 {WIDTH} {h + 40}" role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>'
            f'<image href="data:image/png;base64,{data}" x="{LEFT}" y="0" width="{WIDTH - LEFT}" height="{h}" preserveAspectRatio="none"/>'
            f'{_ticks(len(x) / SAMPLE_RATE, 0.5, h).replace("#e5e5e5", "none")}{axis}<rect x="{LEFT}" y="{h + 24}" width="{22 * len(RAMP)}" height="9" fill="none" stroke="#ccc"/>'
            f'{key}<text x="{LEFT - 6}" y="{h + 32}" text-anchor="end">{floor:g} dB</text><text x="{end + 6}" y="{h + 32}">{ceiling:g} dB relative to a full scale sine</text></svg>')  # fmt: skip


def timeline_svg(s: Scenario) -> str:
    segments, calls = s.segments(), {c.id: c for c in s.calls}
    rows = list(dict.fromkeys((p, c) for p, c, *_ in segments))
    rows.sort(key=lambda r: r[1])
    h, left = len(rows) * 26 + 4, 200
    scale = (WIDTH - left) / s.end_ms
    out = []
    step = 5000 if s.end_ms > 12000 else 2000
    for t in range(0, s.end_ms + 1, step):
        x = left + t * scale
        out.append(f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{h}" stroke="#e5e5e5"/><text x="{x:.1f}" y="{h + 14}" text-anchor="{"end" if t == s.end_ms else "middle"}">{t // 1000} s</text>')
    for i, (party, call) in enumerate(rows):
        out.append(f'<text x="0" y="{i * 26 + 18}">{escape(party)}, call {call} (priority {calls[call].priority})</text>')
    for party, call, state, start, end in segments:
        y, x, w = rows.index((party, call)) * 26 + 5, left + start * scale, max(2.0, (end - start) * scale - 2)
        tip = f"{party}, call {call}: {WORDS[state]}, {start / 1000:g} to {end / 1000:g} s"
        out.append(f'<g><title>{escape(tip)}</title><rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="18" rx="4" fill="{COLOURS[state]}"/>')
        out.append(f'<text x="{x + 6:.1f}" y="{y + 13}" style="fill:#191919">{WORDS[state]}</text></g>' if w > 62 else "</g>")
    return f'<svg viewBox="0 0 {WIDTH} {h + 20}" role="img" aria-label="{escape(s.title)}">{"".join(out)}</svg>'


def _audio(x: np.ndarray) -> str:
    buffer = io.BytesIO()
    write_wav(buffer, x)
    return f'<audio controls src="data:audio/wav;base64,{base64.b64encode(buffer.getvalue()).decode()}"></audio>'


def build(signal: np.ndarray | None = None, origin: str = "generated by this program") -> str:
    """The whole page. ``signal`` may be audio supplied by the owner of the laboratory."""
    x = lab_speech() if signal is None else signal
    parts = [("Original", x)]
    if full_rate_available():
        x = x[:len(x) // 160 * 160]
        parts = [("Original", x), ("After GSM full rate", through_full_rate(x))]
    out = [f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Voice laboratory</title><style>{STYLE}</style><h1 style="font-size:21px">Voice laboratory</h1>',
           f"<p>Audio: {escape(origin)}. Call scenarios are synthetic. Nothing on this page comes from a radio network.</p>"]  # fmt: skip
    for name, y in parts:
        out += [f"<h2>{name}</h2>", _audio(y), waveform_svg(y, f"{name}: waveform, share of full scale over time"), spectrogram_svg(y, f"{name}: spectrogram")]
    out.append("<h2>Measurements</h2><table><tr><th>Signal<th>Duration<th>RMS<th>Peak<th>Clipped samples<th>Segmental SNR</tr>")
    for name, y in parts:
        m = levels(y)
        snr = "" if y is x else f"{segmental_snr(x, y):.1f} dB"
        out.append(f"<tr><td>{name}<td>{m.duration_s:.2f} s<td>{m.rms_dbfs:.1f} dBFS<td>{m.peak_dbfs:.1f} dBFS<td>{m.clipped}<td>{snr}</tr>")
    out.append("</table><p>Segmental SNR compares waveforms. It is not a listening quality score.</p>")
    if len(parts) == 1:
        out.append("<p>libgsm is not installed, so the codec comparison is missing.</p>")
    keys = "".join(f'<span class="key" style="background:{COLOURS[k]}"></span>{w}' for k, w in ((State.SETUP, "setup or alerting"), (State.ACTIVE, "connected"),
                   (State.TALKING, "talking"), (State.LISTENING, "listening")))  # fmt: skip
    for s in SCENARIOS.values():
        out += [f'<h2>{escape(s.title)}</h2><p class="he" lang="he">{escape(s.title_he)}</p><p>{keys}</p>', timeline_svg(s)]
        out.append("<table><tr><th>Time<th>Party<th>Call<th>State<th>Note</tr>")
        out += [f"<tr><td>{c.t_ms / 1000:.1f} s<td>{escape(c.party)}<td>{c.call}<td>{WORDS.get(c.state, c.state.lower())}<td>{escape(c.note)}</tr>" for c in s.changes]
        out.append("</table>")
    out.append("<h2>Priorities</h2><table><tr><th>Level<th>Name<th>Answered automatically</tr>")
    answer = {True: "yes", False: "no", None: "not applicable"}
    out += [f"<tr><td>{p.level}<td>{p.name}<td>{answer[p.answered_automatically]}{' (cab radio)' if p.level == 3 else ''}</tr>" for p in PRIORITIES.values()]
    return "\n".join([*out, "</table></html>"])
