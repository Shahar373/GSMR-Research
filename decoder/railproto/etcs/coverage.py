"""Which parts of the definitions a set of decoded messages has exercised.

A part is one variable at one nesting depth in a header, message or packet, for example ``("to train", "Packet 27",
"V_DIFF", 2)``. A definition counts as covered only when all its parts have been seen.
"""

from __future__ import annotations

from ..model import DecodeResult, Field
from . import schema
from .schema import BALISE_HEADER, LOOP_HEADER, MESSAGES, OPAQUE, TEXT, TO_TRACK, TO_TRAIN, Repeat, When

Part = tuple[str, str, str, int]
SHORT = {TO_TRAIN: "to train", TO_TRACK: "to track"}


def _parts(body: tuple, depth: int = 0) -> set[tuple[str, int]]:
    out: set[tuple[str, int]] = set()
    for item in body:
        if isinstance(item, str):
            out.add((item, depth))
        elif isinstance(item, When):
            out |= _parts(item.body, depth)
        elif isinstance(item, Repeat):
            out |= {("N_ITER", depth)} | _parts(item.body, depth + 1)
        elif item is TEXT:
            out.add(("X_TEXT", depth + 1))
        elif item is OPAQUE:
            out.add(("(undefined content)", depth))
    return out


def defined_parts() -> dict[tuple[str, str], set[Part]]:
    """All parts by definition: headers, messages (without their packets) and packets in both directions."""
    out = {}

    def add(where, unit, body):
        out[where, unit] = {(where, unit, n, d) for n, d in _parts(body)}

    add("to train", "Balise header", BALISE_HEADER)
    add("to train", "Loop header", LOOP_HEADER)
    for m in MESSAGES.values():
        add(SHORT[m.direction], f"Message {m.number}", m.header + m.body)
    for direction in (TO_TRAIN, TO_TRACK):
        for p in schema.packets(direction).values():
            add(SHORT[direction], f"Packet {p.number}", p.header + p.body)
    return out


def observed_parts(result: DecodeResult) -> set[Part]:
    """Parts that occur in one decoded message."""
    if result.unsupported or not result.fields:
        return set()
    if result.container == "RADIO":
        number = result.fields[0].children[0].raw
        where, own = SHORT[MESSAGES[number].direction], f"Message {number}"
    else:
        where, own = "to train", "Balise header" if result.container == "BALISE" else "Loop header"
    out: set[Part] = set()

    def visit(f: Field, unit: str) -> None:
        if f.kind == "packet":
            unit = f.name
        for c in f.children:
            visit(c, unit)
        if f.kind == "variable" or f.kind == "opaque" and unit != own:
            out.add((where, unit, f.name, len(f.index)))

    for f in result.fields:
        visit(f, own)
    return out
