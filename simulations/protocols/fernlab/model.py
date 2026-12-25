"""Declarative message definitions.  The codec contains no message-specific code."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, NamedTuple

from .issues import error


class Version(NamedTuple):
    major: int
    minor: int


CURRENT = Version(1, 1)
MUST_UNDERSTAND = 0x8000  # tag bit: a receiver that does not know the element must reject the message


@dataclass(frozen=True)
class Uint:
    size: int
    low: int = 0
    high: int | None = None

    def pack(self, value: Any, path: str) -> bytes:
        self.check(value, path)
        return int(value).to_bytes(self.size, "big")

    def unpack(self, raw: bytes, path: str) -> int:
        if len(raw) != self.size:
            raise error("LENGTH_INVALID", path, f"expected {self.size} octet(s), got {len(raw)}")
        value = int.from_bytes(raw, "big")
        self.check(value, path)
        return value

    def check(self, value: Any, path: str) -> None:
        top = self.high if self.high is not None else (1 << 8 * self.size) - 1
        if isinstance(value, bool) or not isinstance(value, int):
            raise error("TYPE_INVALID", path, "expected an integer")
        if not self.low <= value <= top:
            raise error("VALUE_OUT_OF_RANGE", path, f"{value} is outside {self.low}..{top}")


@dataclass(frozen=True)
class Text:
    max_octets: int
    min_octets: int = 1

    def pack(self, value: Any, path: str) -> bytes:
        if not isinstance(value, str):
            raise error("TYPE_INVALID", path, "expected text")
        try:
            raw = value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise error("TEXT_INVALID", path, "not encodable as UTF-8") from exc
        self._length(raw, path)
        return raw

    def unpack(self, raw: bytes, path: str) -> str:
        self._length(raw, path)
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise error("TEXT_INVALID", path, "not valid UTF-8") from exc

    def _length(self, raw: bytes, path: str) -> None:
        if not self.min_octets <= len(raw) <= self.max_octets:
            raise error("LENGTH_INVALID", path, f"{len(raw)} octets is outside {self.min_octets}..{self.max_octets}")


@dataclass(frozen=True)
class Choice:
    """One octet that selects a name.  Unassigned values are invalid, never guessed."""

    names: Mapping[int, str]

    def pack(self, value: Any, path: str) -> bytes:
        for code, name in self.names.items():
            if name == value:
                return bytes([code])
        raise error("VALUE_UNASSIGNED", path, f"{value!r} is not one of {sorted(self.names.values())}")

    def unpack(self, raw: bytes, path: str) -> str:
        if len(raw) != 1:
            raise error("LENGTH_INVALID", path, f"expected 1 octet, got {len(raw)}")
        if raw[0] not in self.names:
            raise error("VALUE_UNASSIGNED", path, f"code {raw[0]} is not assigned")
        return self.names[raw[0]]


@dataclass(frozen=True)
class Group:
    """A nested sequence of elements."""

    elements: tuple[Element, ...]


@dataclass(frozen=True)
class Element:
    name: str
    tag: int
    kind: Uint | Text | Choice | Group
    required: bool = False
    repeated: bool = False
    since: Version = Version(1, 0)


@dataclass(frozen=True)
class RequiredWhen:
    """A conditional element: ``element`` is required if ``field`` has ``value``."""

    element: str
    field: str
    value: Any


@dataclass(frozen=True)
class MessageSpec:
    name: str
    code: int
    elements: tuple[Element, ...]
    conditions: tuple[RequiredWhen, ...] = ()


@dataclass(frozen=True)
class Unknown:
    """An element this version does not know, kept so that it can be passed on unchanged."""

    tag: int
    raw: bytes


@dataclass(frozen=True)
class Message:
    name: str
    fields: Mapping[str, Any]
    version: Version = CURRENT
    unknown: tuple[Unknown, ...] = field(default=())


READING = Group(
    (
        Element("sensor", 0x0001, Uint(2), required=True),
        Element("kind", 0x0002, Choice({1: "moisture", 2: "light", 3: "warmth"}), required=True),
        Element("level", 0x0003, Uint(2, high=1000), required=True),
    )
)

MESSAGES: dict[str, MessageSpec] = {
    spec.name: spec
    for spec in (
        MessageSpec(
            "GREETING",
            0x0101,
            (
                Element("station", 0x0010, Text(24), required=True),
                Element(
                    "software",
                    0x0011,
                    Group((Element("name", 0x0001, Text(16), required=True), Element("build", 0x0002, Uint(4)))),
                ),
            ),
        ),
        MessageSpec(
            "REPORT",
            0x0102,
            (
                Element("station", 0x0010, Text(24), required=True),
                Element("reading", 0x0020, READING, required=True, repeated=True),
                Element("note", 0x0021, Text(200), since=Version(1, 1)),
            ),
        ),
        MessageSpec(
            "WATER_ORDER",
            0x0201,
            (
                Element("order", 0x0030, Uint(4), required=True),
                Element("bed", 0x0031, Uint(2, low=1), required=True),
                Element("litres", 0x0032, Uint(2, low=1, high=500), required=True),
                Element("urgency", 0x0033, Choice({1: "routine", 2: "soon", 3: "wilting"})),
            ),
        ),
        MessageSpec(
            "ORDER_RESULT",
            0x0202,
            (
                Element("order", 0x0030, Uint(4), required=True),
                Element("outcome", 0x0034, Choice({1: "accepted", 2: "refused"}), required=True),
                Element("reason", 0x0035, Text(80)),
            ),
            (RequiredWhen("reason", "outcome", "refused"),),
        ),
    )
}
