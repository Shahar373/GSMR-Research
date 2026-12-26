"""Encoder and decoder for FERN messages.

Layout: "FERN" | major | minor | code (2) | body length (4) | body | CRC-32 (4)
Body:   a sequence of elements, each tag (2) | length (2) | value
"""

from __future__ import annotations

import struct
import zlib
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any

from .issues import FernError, Issue, Severity, error
from .model import CURRENT, MESSAGES, MUST_UNDERSTAND, Element, Group, Message, MessageSpec, Unknown

MAGIC = b"FERN"
HEADER = struct.Struct(">4sBBHI")
ELEMENT = struct.Struct(">HH")
MAX_BODY = 64 * 1024
BY_CODE = {spec.code: spec for spec in MESSAGES.values()}


@dataclass
class DecodeResult:
    message: Message | None
    issues: list[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.message is not None


# ---------------------------------------------------------------- encoding


def encode(message: Message) -> bytes:
    spec = MESSAGES.get(message.name)
    if spec is None:
        raise error("MESSAGE_UNKNOWN", message.name, "no such message")
    if message.version.major != CURRENT.major:
        raise error("VERSION_UNSUPPORTED", message.name, f"cannot write version {_v(message.version)}")
    body = _encode_elements(spec.elements, message, message.fields, message.name)
    missing = _unmet_condition(spec, message.fields)
    if missing:
        raise missing
    known = {e.tag for e in spec.elements}
    for u in message.unknown:
        if u.tag in known or u.tag & MUST_UNDERSTAND:
            raise error("PASS_THROUGH_INVALID", message.name, f"tag 0x{u.tag:04x} cannot be passed on as unknown")
        body += _tlv(u.tag, u.raw, message.name)
    if len(body) > MAX_BODY:
        raise error("BODY_TOO_LONG", message.name, f"{len(body)} octets")
    data = HEADER.pack(MAGIC, *message.version, spec.code, len(body)) + body
    return data + struct.pack(">I", zlib.crc32(data))


def _encode_elements(elements: tuple[Element, ...], message: Message, values: Mapping[str, Any], path: str) -> bytes:
    unexpected = values.keys() - {e.name for e in elements}
    if unexpected:
        raise error("FIELD_UNKNOWN", path, f"no such field: {sorted(unexpected)}")
    out = b""
    for e in elements:
        here = f"{path}.{e.name}"
        if e.name not in values:
            if e.required:
                raise error("ELEMENT_MISSING", here, "required element is absent")
            continue
        if e.since > message.version:
            raise error("ELEMENT_NOT_IN_VERSION", here, f"needs {_v(e.since)}, writing {_v(message.version)}")
        items = values[e.name] if e.repeated else [values[e.name]]
        if e.repeated and (not isinstance(items, (list, tuple)) or not items):
            raise error("TYPE_INVALID", here, "expected a non-empty list")
        for i, item in enumerate(items):
            spot = f"{here}[{i}]" if e.repeated else here
            if isinstance(e.kind, Group):
                if not isinstance(item, Mapping):
                    raise error("TYPE_INVALID", spot, "expected a mapping")
                raw = _encode_elements(e.kind.elements, message, item, spot)
            else:
                raw = e.kind.pack(item, spot)
            out += _tlv(e.tag, raw, spot)
    return out


def _tlv(tag: int, raw: bytes, path: str) -> bytes:
    if len(raw) > 0xFFFF:
        raise error("LENGTH_INVALID", path, "value does not fit the length field")
    return ELEMENT.pack(tag, len(raw)) + raw


# ---------------------------------------------------------------- decoding


def decode(data: bytes, *, strict: bool = False) -> DecodeResult:
    """Decode one message.  Never raises for bad input.

    In tolerant mode a malformed *optional* element is dropped with a warning and the
    message survives.  In strict mode every warning becomes an error.
    """
    issues: list[Issue] = []
    try:
        message = _decode(data, issues)
    except FernError as exc:
        return DecodeResult(None, [*issues, exc.issue])
    if strict and any(i.severity is not Severity.INFO for i in issues):
        return DecodeResult(None, issues)
    return DecodeResult(message, issues)


def _decode(data: bytes, issues: list[Issue]) -> Message:
    if len(data) < HEADER.size + 4:
        raise error("TRUNCATED", "header", f"{len(data)} octets is shorter than the minimum")
    magic, major, minor, code, length = HEADER.unpack_from(data)
    if magic != MAGIC:
        raise error("NOT_FERN", "header", "wrong magic value", 0)
    if major != CURRENT.major:
        raise error("VERSION_UNSUPPORTED", "header", f"major version {major}", 4)
    if length > MAX_BODY:
        raise error("BODY_TOO_LONG", "header", f"{length} octets", 8)
    if len(data) != HEADER.size + length + 4:
        raise error("LENGTH_INVALID", "header", f"header says {length}, frame holds {len(data) - HEADER.size - 4}", 8)
    if zlib.crc32(data[:-4]) != struct.unpack(">I", data[-4:])[0]:
        raise error("CHECKSUM_INVALID", "trailer", "content was altered", len(data) - 4)
    spec = BY_CODE.get(code)
    if spec is None:
        raise error("MESSAGE_UNKNOWN", "header", f"code 0x{code:04x}", 6)
    version = type(CURRENT)(major, minor)
    if version > CURRENT:
        issues.append(Issue("VERSION_NEWER", Severity.INFO, "header", f"written by {_v(version)}", 5))
    end = HEADER.size + length
    fields, unknown = _decode_elements(data, HEADER.size, end, spec.elements, spec.name, issues, version)
    unmet = _unmet_condition(spec, fields)
    if unmet:
        raise unmet
    return Message(spec.name, fields, version, tuple(unknown))


def _split(data: bytes, start: int, end: int, path: str) -> Iterator[tuple[int, int, bytes]]:
    pos = start
    while pos < end:
        if end - pos < ELEMENT.size:
            raise error("TRUNCATED", path, "incomplete element header", pos)
        tag, length = ELEMENT.unpack_from(data, pos)
        if pos + ELEMENT.size + length > end:
            raise error("LENGTH_INVALID", path, f"element 0x{tag:04x} runs past its container", pos)
        yield pos, tag, data[pos + ELEMENT.size : pos + ELEMENT.size + length]
        pos += ELEMENT.size + length


def _decode_elements(
    data: bytes, start: int, end: int, elements: tuple[Element, ...], path: str,
    issues: list[Issue], version: tuple[int, int],
) -> tuple[dict[str, Any], list[Unknown]]:  # fmt: skip
    by_tag = {e.tag: e for e in elements}
    fields: dict[str, Any] = {}
    unknown: list[Unknown] = []
    for pos, tag, raw in _split(data, start, end, path):
        e = by_tag.get(tag)
        if e is None:
            if tag & MUST_UNDERSTAND:
                raise error("CRITICAL_ELEMENT_UNKNOWN", path, f"tag 0x{tag:04x} must be understood", pos)
            issues.append(Issue("ELEMENT_UNKNOWN", Severity.INFO, path, f"tag 0x{tag:04x} skipped", pos))
            unknown.append(Unknown(tag, raw))
            continue
        here = f"{path}.{e.name}"
        value: Any
        if e.since > version:
            issues.append(Issue("ELEMENT_NOT_IN_VERSION", Severity.WARNING, here, f"needs {_v(e.since)}", pos))
            continue
        if e.name in fields and not e.repeated:
            issues.append(Issue("ELEMENT_REPEATED", Severity.WARNING, here, "first value kept", pos))
            continue
        try:
            if isinstance(e.kind, Group):
                inner = pos + ELEMENT.size
                value, extra = _decode_elements(data, inner, inner + len(raw), e.kind.elements, here, issues, version)
                if extra:
                    issues.append(
                        Issue("NESTED_UNKNOWN_DROPPED", Severity.WARNING, here, f"{len(extra)} element(s)", pos)
                    )
            else:
                value = e.kind.unpack(raw, here)
        except FernError as exc:
            if e.required or exc.issue.code == "CRITICAL_ELEMENT_UNKNOWN":
                raise error(exc.issue.code, exc.issue.path, exc.issue.detail, exc.issue.offset or pos) from exc
            issues.append(Issue("OPTIONAL_ELEMENT_DROPPED", Severity.WARNING, here, exc.issue.code, pos))
            continue
        if e.repeated:
            fields.setdefault(e.name, []).append(value)
        else:
            fields[e.name] = value
    for e in elements:
        if e.required and e.name not in fields:
            raise error("ELEMENT_MISSING", f"{path}.{e.name}", "required element is absent", end)
    return fields, unknown


def _unmet_condition(spec: MessageSpec, fields: Mapping[str, Any]) -> FernError | None:
    for c in spec.conditions:
        if fields.get(c.field) == c.value and c.element not in fields:
            return error(
                "CONDITIONAL_ELEMENT_MISSING", f"{spec.name}.{c.element}", f"required when {c.field} is {c.value}"
            )
    return None


def _v(version: tuple[int, int]) -> str:
    return f"{version[0]}.{version[1]}"
