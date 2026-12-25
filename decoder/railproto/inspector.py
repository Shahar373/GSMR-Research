"""Interface for a graphical inspector. No user interface code and no dependency on one.

``Inspection`` offers a flat list of nodes and the two directions of the selection: node to bits, and bits or octets to
node. ``document`` puts everything an inspector shows into one JSON object. ``wire_view`` and ``PARSERS`` fit the classes
of the desktop analyser of session S6, without importing them.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .etcs import decode
from .etcs.languages import VERSIONS
from .fixtures import Fixture, decode_fixture
from .model import DecodeResult, Field

INSPECTION_SCHEMA = "railproto-inspection/1"
NOTICE = "Decoded from a fixture. Not received, not authenticated."
STATES = ("OK", "INVALID", "UNSUPPORTED", "NOT_EVALUATED")
_KIND_STATE = {"opaque": "UNSUPPORTED", "unparsed": "NOT_EVALUATED", "filler": "NOT_EVALUATED"}


@dataclass(frozen=True, slots=True)
class Node:
    id: int  # position in depth-first order, stable for the same input
    parent: int | None
    level: int
    field: Field


class Inspection:
    def __init__(self, result: DecodeResult):
        self.result = result
        self.nodes: list[Node] = []
        for f in result.fields:
            self._add(f, None, 0)

    def _add(self, f: Field, parent: int | None, level: int) -> None:
        node = Node(len(self.nodes), parent, level, f)
        self.nodes.append(node)
        for c in f.children:
            self._add(c, node.id, level + 1)

    def bits_of(self, node: int) -> tuple[int, int]:
        """First bit and end of a node."""
        f = self.nodes[node].field
        return f.bit_offset, f.bit_end

    def octets_of(self, node: int) -> tuple[int, int]:
        """First octet and end. Neighbouring nodes can share an octet."""
        f = self.nodes[node].field
        return f.offset, f.end

    def marks_of(self, node: int) -> list[tuple[int, int]]:
        """(octet, mask) for every octet the node touches. A set bit of the mask belongs to the node; bit 7 is the first one."""
        start, end = self.bits_of(node)
        out = []
        for octet in range(start // 8, (end + 7) // 8):
            first, last = max(start - 8 * octet, 0), min(end - 8 * octet, 8)
            out.append((octet, (0xFF >> first) & (0xFF << (8 - last)) & 0xFF))
        return out

    def node_for_bits(self, start: int, end: int) -> int | None:
        """The smallest node that contains all bits of [start, end); the deepest one if several have the same size."""
        inside = [n for n in self.nodes if n.field.bit_offset <= start and end <= n.field.bit_end]
        return min(inside, key=lambda n: (n.field.bit_length, -n.level)).id if inside and start < end else None

    def nodes_in_octets(self, first: int, end: int) -> list[int]:
        """Leaves that touch the octets [first, end), in order."""
        return [n.id for n in self.nodes if not n.field.children and n.field.offset < end and first < n.field.end]

    def issues_of(self, node: int) -> list:
        start, end = self.bits_of(node)
        return [i for i in self.result.issues if start <= i.bit_offset < end]


def state_of(f: Field) -> str:
    return _KIND_STATE.get(f.kind) or ("OK" if f.valid else "INVALID")


def document(fixture: Fixture) -> dict:
    """Everything about one fixture: provenance, versions, verdict, fields with exact positions, texts, clauses, issues."""
    result = decode_fixture(fixture)
    view = Inspection(result)
    nodes = []
    for n in view.nodes:
        f = n.field
        node = {
            "id": n.id, "parent": n.parent, "level": n.level, "name": f.name, "kind": f.kind, "state": state_of(f), "index": list(f.index),
            "bit_offset": f.bit_offset, "bit_length": f.bit_length, "clause": f.clause, "en": f.label, "he": f.label_he,
        }  # fmt: skip
        if not f.children and f.raw is not None:
            node |= {"raw_bits": f"{f.raw:0{f.bit_length}b}" if f.bit_length else "", "value": f.value, "unit": f.unit, "meaning": f.meaning, "display": f.display}
        nodes.append(node)
    issues = []
    for i in result.issues:
        at = view.node_for_bits(i.bit_offset, i.bit_offset + max(1, i.bit_length))
        issues.append({"code": i.code, "severity": str(i.severity), "bit_offset": i.bit_offset, "bit_length": i.bit_length, "detail": i.detail,
                       "clause": i.clause, "node": at})  # fmt: skip
    return {
        "schema": INSPECTION_SCHEMA,
        "notice": NOTICE,
        "provenance": {"id": fixture.id, "origin": str(fixture.origin), "authorisation": fixture.authorisation, "source": fixture.source,
                       "adapted": list(fixture.adapted), "note": fixture.note, "classification": fixture.classification},
        "protocol": result.protocol, "container": result.container, "title": result.title,
        "version": {"system": result.system_version, "specification": result.specification, "supported": not result.unsupported},
        "verdict": str(result.verdict), "severity": result.severity,
        "hex": result.data.hex(), "bit_length": result.bit_length, "nodes": nodes, "issues": issues,
    }  # fmt: skip


@dataclass(slots=True)
class WireField:
    """Same attributes as ``gsmr_analyzer.core.wire.Field``, plus the exact bit range and the texts."""

    key: str
    offset: int
    length: int
    value: str
    unit: str
    valid: bool
    children: list[WireField]
    source: Field = field(repr=False)

    @property
    def end(self) -> int:
        return self.offset + self.length

    def walk(self):
        yield self
        for c in self.children:
            yield from c.walk()


@dataclass(frozen=True, slots=True)
class WireView:
    """Same attributes as ``gsmr_analyzer.core.wire.Decoded``."""

    fields: list[WireField]
    issues: list
    severity: str

    def walk(self):
        for f in self.fields:
            yield from f.walk()

    def field_at(self, octet: int) -> WireField | None:
        best = None
        for f in self.walk():
            if f.offset <= octet < f.end and (best is None or f.length <= best.length):
                best = f
        return best


def wire_view(result: DecodeResult) -> WireView:
    def convert(f: Field) -> WireField:
        value = "" if f.children else f.display.removesuffix(f" {f.unit}") if f.unit else f.display
        return WireField(f.name, f.offset, f.length, value, f.unit, f.valid, [convert(c) for c in f.children], f)

    return WireView([convert(f) for f in result.fields], list(result.issues), result.severity)


@dataclass(frozen=True, slots=True)
class FrameParser:
    """Fits the registry ``PARSERS`` in ``core/parsers.py`` of the desktop analyser: container name, basis, ``parse``.

    ``parse`` gets octets only, so the name carries the version of a radio message, which its octets do not contain.
    """

    container: str
    kind: str
    version: str = "2.1"  # ignored for telegrams and loop messages, which state their own
    basis: str = "SUBSET-026"

    def parse(self, raw: bytes) -> WireView:
        return wire_view(decode(raw, self.kind, system_version=self.version))


PARSERS: dict[str, FrameParser] = {
    p.container: p
    for p in (FrameParser("ETCS-BALISE", "BALISE"), FrameParser("ETCS-LOOP", "LOOP"),
              *(FrameParser(f"ETCS-RADIO-{v}", "RADIO", v) for v in VERSIONS))
}
