"""Interface for a graphical inspector. No user interface code and no dependency on one.

``Inspection`` offers a flat list of nodes and the two directions of the selection: node to bits, and bits or octets to
node. ``wire_view`` returns an object with the attributes that the desktop analyser of session S6 reads.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .model import DecodeResult, Field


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
