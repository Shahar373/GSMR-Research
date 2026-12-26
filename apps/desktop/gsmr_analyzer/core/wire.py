"""DEMO-TLV, an invented teaching format.

It exists so that the inspector has bytes to show. It is not a GSM, GSM-R, LAPDm, EuroRadio or ETCS format, no field
in it comes from a standard, and it cannot represent or decode real messages.

Layout, big endian::

    magic "DEMO" | version 1 | direction 1 | code 2 | sequence 4 | time_ms 4 | body length 2 | body | CRC-32 4
    body = elements, each tag 1 | length 1 | value
"""

from __future__ import annotations

import struct
import zlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

MAGIC = b"DEMO"
VERSION = 1
HEADER = struct.Struct(">4sBBHIIH")
TRAILER = 4
MAX_FRAME = 4096
DIRECTIONS = {"UL": 1, "DL": 2, "SYS": 3}
DIRECTION_NAMES = {v: k for k, v in DIRECTIONS.items()}

RESULTS = {1: "ACCEPTED", 2: "REJECTED", 3: "BUSY"}
REASONS = {1: "SIM_FADE", 2: "SIM_OUTAGE", 3: "SIM_TIMEOUT", 4: "SIM_END"}


@dataclass(frozen=True, slots=True)
class ElementDef:
    key: str
    tag: int
    kind: str  # uint, level, text, choice, bytes
    size: int = 0  # octets for uint; maximum octets for text and bytes
    unit: str = ""
    low: int = 0
    high: int | None = None
    names: Mapping[int, str] | None = None


ELEMENTS = {
    e.key: e
    for e in (
        ElementDef("endpoint", 0x01, "text", 24),
        ElementDef("cell", 0x02, "text", 24),
        ElementDef("channel", 0x03, "uint", 1, low=1, high=15),
        ElementDef("level", 0x04, "level", 2, unit="dB (sim)"),
        ElementDef("group", 0x05, "text", 24),
        ElementDef("role", 0x06, "text", 24),
        ElementDef("priority", 0x07, "uint", 1, low=1, high=3),
        ElementDef("result", 0x08, "choice", 1, names=RESULTS),
        ElementDef("block", 0x09, "uint", 2),
        ElementDef("payload", 0x0A, "bytes", 64),
        ElementDef("attempt", 0x0B, "uint", 1, low=1, high=9),
        ElementDef("target_cell", 0x0C, "text", 24),
        ElementDef("reason", 0x0D, "choice", 1, names=REASONS),
        ElementDef("note", 0x0E, "text", 64),
        ElementDef("position", 0x0F, "uint", 4, unit="m (sim)"),
        ElementDef("speed", 0x10, "uint", 2, unit="km/h (sim)", high=500),
    )
}
BY_TAG = {e.tag: e for e in ELEMENTS.values()}


@dataclass(slots=True)
class Field:
    """One decoded field. ``key`` selects its name and description in the language files."""

    key: str
    offset: int
    length: int
    value: str = ""
    unit: str = ""
    valid: bool = True
    children: list[Field] = field(default_factory=list)

    @property
    def end(self) -> int:
        return self.offset + self.length

    def walk(self) -> Iterable[Field]:
        yield self
        for child in self.children:
            yield from child.walk()


@dataclass(frozen=True, slots=True)
class Issue:
    code: str
    severity: str  # ERROR or WARNING
    offset: int
    length: int
    detail: str = ""


@dataclass(slots=True)
class Decoded:
    fields: list[Field]
    issues: list[Issue]

    @property
    def severity(self) -> str:
        levels = {i.severity for i in self.issues}
        return "ERROR" if "ERROR" in levels else "WARNING" if levels else "OK"

    def walk(self) -> Iterable[Field]:
        for f in self.fields:
            yield from f.walk()

    def field_at(self, offset: int) -> Field | None:
        """The innermost field that covers a byte."""
        best = None
        for f in self.walk():
            if f.offset <= offset < f.end and (best is None or f.length <= best.length):
                best = f
        return best


def pack_value(spec: ElementDef, value) -> bytes:
    if spec.kind == "uint":
        high = spec.high if spec.high is not None else (1 << 8 * spec.size) - 1
        if not spec.low <= int(value) <= high:
            raise ValueError(f"{spec.key}: {value} is outside {spec.low}..{high}")
        return int(value).to_bytes(spec.size, "big")
    if spec.kind == "level":
        return round(float(value) * 10).to_bytes(2, "big", signed=True)
    if spec.kind == "choice":
        for code, name in spec.names.items():
            if name == value:
                return bytes([code])
        raise ValueError(f"{spec.key}: {value!r} is not assigned")
    raw = value.encode("utf-8") if spec.kind == "text" else bytes(value)
    if not 0 < len(raw) <= spec.size:
        raise ValueError(f"{spec.key}: {len(raw)} octets is outside 1..{spec.size}")
    return raw


def encode(direction: str, code: int, sequence: int, t_ms: int, values: Mapping[str, object]) -> bytes:
    body = bytearray()
    for key, value in values.items():
        raw = pack_value(ELEMENTS[key], value)
        body += bytes((ELEMENTS[key].tag, len(raw))) + raw
    return seal(HEADER.pack(MAGIC, VERSION, DIRECTIONS[direction], code, sequence, t_ms & 0xFFFFFFFF, len(body)) + body)


def seal(frame_without_crc: bytes) -> bytes:
    return bytes(frame_without_crc) + struct.pack(">I", zlib.crc32(frame_without_crc))


def _show(spec: ElementDef, raw: bytes) -> tuple[str, str | None]:
    """Text for a value, and an issue code if the value is not allowed."""
    if spec.kind in ("uint", "level", "choice") and len(raw) != spec.size:
        return raw.hex(" "), "ELEMENT_LENGTH"
    if spec.kind == "uint":
        number = int.from_bytes(raw, "big")
        high = spec.high if spec.high is not None else (1 << 8 * spec.size) - 1
        return str(number), None if spec.low <= number <= high else "VALUE_RANGE"
    if spec.kind == "level":
        return f"{int.from_bytes(raw, 'big', signed=True) / 10:.1f}", None
    if spec.kind == "choice":
        name = spec.names.get(raw[0])
        return (name, None) if name else (f"0x{raw[0]:02X}", "VALUE_UNASSIGNED")
    if spec.kind == "text":
        try:
            return raw.decode("utf-8"), None if len(raw) else "ELEMENT_LENGTH"
        except UnicodeDecodeError:
            return raw.hex(" "), "TEXT_INVALID"
    return raw.hex(" "), None


def decode(raw: bytes, known_codes: Mapping[int, str] | None = None) -> Decoded:
    """Describe a DEMO-TLV frame. Never raises for bad input; problems are listed as issues."""
    issues: list[Issue] = []
    size = len(raw)

    def problem(code, severity, offset, length, detail=""):
        issues.append(Issue(code, severity, offset, length, detail))

    if size > MAX_FRAME:
        problem("FRAME_TOO_LONG", "ERROR", 0, size, f"{size} > {MAX_FRAME}")
        return Decoded([Field("unparsed", 0, size, f"{size} octets", valid=False)], issues)
    if size < HEADER.size + TRAILER:
        problem("TRUNCATED", "ERROR", 0, size, f"{size} < {HEADER.size + TRAILER}")
        return Decoded([Field("unparsed", 0, size, raw.hex(" "), valid=False)] if size else [], issues)

    magic, version, direction, code, sequence, t_ms, body_len = HEADER.unpack_from(raw)
    ok_magic, ok_version, ok_dir = magic == MAGIC, version == VERSION, direction in DIRECTION_NAMES
    ok_code = known_codes is None or code in known_codes
    body_end = size - TRAILER
    ok_len = HEADER.size + body_len == body_end
    if not ok_magic:
        problem("MAGIC", "ERROR", 0, 4)
    if not ok_version:
        problem("VERSION", "WARNING", 4, 1, str(version))
    if not ok_dir:
        problem("DIRECTION", "ERROR", 5, 1, f"0x{direction:02X}")
    if not ok_code:
        problem("MESSAGE_UNKNOWN", "WARNING", 6, 2, f"0x{code:04X}")
    if not ok_len:
        problem("BODY_LENGTH", "ERROR", 16, 2, f"{body_len} != {body_end - HEADER.size}")

    shown_code = f"0x{code:04X}" + (f" {known_codes[code]}" if known_codes and ok_code else "")
    header = Field("header", 0, HEADER.size, f"{HEADER.size} octets", children=[
        Field("magic", 0, 4, "".join(chr(b) if 32 <= b < 127 else "." for b in magic), valid=ok_magic),
        Field("version", 4, 1, str(version), valid=ok_version),
        Field("direction", 5, 1, DIRECTION_NAMES.get(direction, f"0x{direction:02X}"), valid=ok_dir),
        Field("code", 6, 2, shown_code, valid=ok_code),
        Field("sequence", 8, 4, str(sequence)),
        Field("time", 12, 4, str(t_ms), "ms (sim)"),
        Field("body_length", 16, 2, str(body_len), "octets", valid=ok_len),
    ])  # fmt: skip

    body = Field("body", HEADER.size, body_end - HEADER.size, f"{body_end - HEADER.size} octets")
    pos = HEADER.size
    while pos < body_end:
        if body_end - pos < 2 or pos + 2 + raw[pos + 1] > body_end:
            problem("ELEMENT_OVERRUN", "ERROR", pos, body_end - pos)
            body.children.append(Field("unparsed", pos, body_end - pos, raw[pos:body_end].hex(" "), valid=False))
            break
        tag, length = raw[pos], raw[pos + 1]
        value = raw[pos + 2 : pos + 2 + length]
        spec = BY_TAG.get(tag)
        if spec is None:
            problem("ELEMENT_UNKNOWN", "WARNING", pos, 2 + length, f"0x{tag:02X}")
            key, text, unit, valid = "unknown", value.hex(" "), "", False
        else:
            text, bad = _show(spec, value)
            if bad:
                problem(bad, "ERROR", pos, 2 + length, f"{spec.key} = {text}")
            key, unit, valid = spec.key, spec.unit, bad is None
        body.children.append(Field(key, pos, 2 + length, text, unit, valid, [
            Field("tag", pos, 1, f"0x{tag:02X}", valid=spec is not None),
            Field("length", pos + 1, 1, str(length), "octets"),
            Field("value", pos + 2, length, text, unit, valid),
        ]))  # fmt: skip
        pos += 2 + length

    stored, computed = struct.unpack(">I", raw[-4:])[0], zlib.crc32(raw[:-4])
    if stored != computed:
        problem("CHECKSUM", "ERROR", size - 4, 4, f"0x{stored:08X} != 0x{computed:08X}")
    crc = Field("checksum", size - 4, 4, f"0x{stored:08X}", valid=stored == computed)
    return Decoded([header, body, crc], issues)
