"""Typed analysis results, shared by all decoders and by the graphical inspector.

Positions are bit offsets from the start of the data. ``offset`` and ``length`` give the octets that a field touches,
which is what a hexadecimal view needs.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import StrEnum

RESULT_SCHEMA = "railproto-result/1"


class Severity(StrEnum):
    ERROR = "ERROR"  # the standard calls for rejection, or the data cannot be interpreted
    WARNING = "WARNING"  # deviates from a rule, but remains interpretable
    INFO = "INFO"


class Verdict(StrEnum):
    ACCEPTED = "ACCEPTED"  # structure and values follow the implemented specification
    REJECTED = "REJECTED"  # at least one ERROR
    UNSUPPORTED = "UNSUPPORTED"  # a version, message or structure that is not implemented; nothing is claimed about it


@dataclass(slots=True)
class Field:
    """A node of the protocol tree. Leaves carry a value; other nodes group their children."""

    name: str  # term of the specification, such as V_MAIN
    kind: str  # message, header, packet, iteration, variable, padding, filler, opaque, unparsed
    bit_offset: int
    bit_length: int
    raw: int | None = None
    value: object = None  # number in ``unit``, text, or None if there is no numerical meaning
    unit: str = ""
    meaning: str = ""  # enumeration label or special value
    valid: bool = True
    clause: str = ""  # catalogue reference such as "SUBSET-026-V360, 7.5.1.158"
    index: tuple[int, ...] = ()  # iteration numbers, outermost first, starting at 1
    label: str = ""  # English description
    label_he: str = ""
    children: list[Field] = field(default_factory=list)

    @property
    def bit_end(self) -> int:
        return self.bit_offset + self.bit_length

    @property
    def offset(self) -> int:
        return self.bit_offset // 8

    @property
    def end(self) -> int:
        return (self.bit_end + 7) // 8 if self.bit_length else self.offset

    @property
    def length(self) -> int:
        return self.end - self.offset

    @property
    def bits(self) -> str:
        return f"{self.raw:0{self.bit_length}b}" if self.raw is not None and self.bit_length else ""

    @property
    def display(self) -> str:
        shown = "" if self.value is None else str(self.value)
        if shown and self.unit:
            shown += f" {self.unit}"
        if self.meaning and self.meaning != shown:
            shown = f"{shown} ({self.meaning})" if shown else self.meaning
        return shown

    def walk(self) -> Iterator[Field]:
        yield self
        for child in self.children:
            yield from child.walk()

    def leaves(self) -> Iterator[Field]:
        return (f for f in self.walk() if not f.children)

    def to_dict(self) -> dict:
        out = {
            "name": self.name, "kind": self.kind, "bit_offset": self.bit_offset, "bit_length": self.bit_length,
            "offset": self.offset, "length": self.length, "index": list(self.index), "valid": self.valid,
            "clause": self.clause, "label": self.label, "label_he": self.label_he,
        }  # fmt: skip
        if not self.children:
            # raw_bits is authoritative: some values do not fit the number type of JavaScript
            out |= {"raw": self.raw, "raw_bits": self.bits, "value": self.value, "unit": self.unit, "meaning": self.meaning,
                    "display": self.display}  # fmt: skip
        else:
            out["children"] = [c.to_dict() for c in self.children]
        return out


@dataclass(frozen=True, slots=True)
class Issue:
    code: str
    severity: Severity
    bit_offset: int
    bit_length: int
    detail: str = ""
    clause: str = ""

    @property
    def offset(self) -> int:
        return self.bit_offset // 8

    @property
    def length(self) -> int:
        return (self.bit_offset + self.bit_length + 7) // 8 - self.offset if self.bit_length else 0

    def to_dict(self) -> dict:
        return {"code": self.code, "severity": str(self.severity), "bit_offset": self.bit_offset, "bit_length": self.bit_length,
                "offset": self.offset, "length": self.length, "detail": self.detail, "clause": self.clause}  # fmt: skip


@dataclass(slots=True)
class DecodeResult:
    protocol: str
    container: str  # BALISE, LOOP or RADIO
    title: str
    specification: str  # catalogue ID of the edition that was applied
    system_version: str
    data: bytes
    bit_length: int
    fields: list[Field]
    issues: list[Issue]
    unsupported: bool = False

    @property
    def verdict(self) -> Verdict:
        if self.unsupported:
            return Verdict.UNSUPPORTED
        return Verdict.REJECTED if any(i.severity == Severity.ERROR for i in self.issues) else Verdict.ACCEPTED

    @property
    def severity(self) -> str:
        """Worst severity in the vocabulary of the desktop application: OK, WARNING or ERROR."""
        levels = {i.severity for i in self.issues}
        return "ERROR" if Severity.ERROR in levels else "WARNING" if Severity.WARNING in levels else "OK"

    def walk(self) -> Iterator[Field]:
        for f in self.fields:
            yield from f.walk()

    def leaves(self) -> Iterator[Field]:
        for f in self.fields:
            yield from f.leaves()

    def field_at_bit(self, bit: int) -> Field | None:
        """The innermost field that covers a bit."""
        return self.field_for_bits(bit, bit + 1)

    def field_for_bits(self, first: int, end: int) -> Field | None:
        """The innermost field that contains the whole bit range."""
        best = None
        for f in self.walk():
            if f.bit_length and f.bit_offset <= first and end <= f.bit_end and (best is None or f.bit_length <= best.bit_length):
                best = f
        return best

    def fields_at(self, octet: int) -> list[Field]:
        """All leaves that touch an octet. In a bit-packed format there can be several."""
        return [f for f in self.leaves() if f.bit_length and f.bit_offset < octet * 8 + 8 and f.bit_end > octet * 8]

    def field_at(self, octet: int) -> Field | None:
        """The innermost field that covers a whole octet."""
        return self.field_for_bits(octet * 8, min(octet * 8 + 8, self.bit_length))

    def values(self, name: str) -> list[Field]:
        return [f for f in self.leaves() if f.name == name]

    def to_dict(self) -> dict:
        return {
            "schema": RESULT_SCHEMA, "protocol": self.protocol, "container": self.container, "title": self.title,
            "specification": self.specification, "system_version": self.system_version, "verdict": str(self.verdict),
            "severity": self.severity, "hex": self.data.hex(), "bit_length": self.bit_length,
            "issues": [i.to_dict() for i in self.issues], "fields": [f.to_dict() for f in self.fields],
        }  # fmt: skip

    def to_json(self, indent: int | None = None) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)
