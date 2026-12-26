"""The independent reference: layouts, variables and lists as published, for each system version.

Layouts come from ``reference/definitions.txt`` (transcribed by hand), variables from ``reference/extracted-variables.json``
(read from the PDF tables by ``tools/extract_srs.py``) with the documented additions in ``reference/additions.json``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "reference"
VERSIONS = ("1.0", "1.1", "2.0", "2.1", "2.2", "2.3", "3.0")
CONTAINERS = ("BALISE", "LOOP", "RADIO")
MEDIA = {"B": "BALISE", "L": "LOOP", "C": "RBC", "I": "RIU"}
HEADERS = {"T": ("NID_PACKET", "Q_DIR", "L_PACKET"), "R": ("NID_PACKET", "L_PACKET")}
BALISE_HEADER = ("Q_UPDOWN", "M_VERSION", "Q_MEDIA", "N_PIG", "N_TOTAL", "M_DUP", "M_MCOUNT", "NID_C", "NID_BG", "Q_LINK")  # 8.4.2.1
LOOP_HEADER = ("Q_UPDOWN", "M_VERSION", "Q_MEDIA", "NID_C", "NID_LOOP")  # 8.4.3.1
MESSAGE_HEADER = {"T": ("NID_MESSAGE", "L_MESSAGE", "T_TRAIN", "M_ACK", "NID_LRBG"), "R": ("NID_MESSAGE", "L_MESSAGE", "T_TRAIN", "NID_ENGINE")}
# 8.4.1.4.1 to .9 and 8.4.1.5.1; 6.5.1.6.1 and .2 for X = 1. Packet 136 may occur once for each telegram and direction.
REPEATABLE = {"T": {"1": {6, 44, 65, 66, 145, 200, 254}, "2": {0, 6, 44, 65, 66, 88, 145, 254}, "3": {0, 6, 44, 65, 66, 88, 145, 254}}, "R": {44}}


@dataclass(frozen=True)
class Item:
    kind: str  # var, group, loop
    name: str = ""
    when: tuple = ()  # ((variable, True for "one of" or False for "none of", values), ...)
    body: tuple = ()


@dataclass(frozen=True)
class Packet:
    direction: str
    number: int
    versions: tuple
    media: frozenset
    clause: str
    header: tuple
    body: tuple


@dataclass(frozen=True)
class Message:
    direction: str
    number: int
    versions: tuple
    media: frozenset
    clause: str
    header: tuple
    body: tuple
    required: tuple
    optional: frozenset


@dataclass(frozen=True)
class Variable:
    name: str
    clause: str
    edition: str
    bits: int
    kind: str  # number, distance, signed_distance, bitset, enum, digits, version, group, char, identity, table
    step: float = 1
    unit: str = ""
    top: int | None = None  # highest raw value with a numeric meaning
    values: tuple = field(default=())  # (low, high, state, keywords)
    spare_bits: frozenset = frozenset()
    defined_bits: tuple = ()  # (bit, keywords)
    zero: str = ""  # state of an all-zero bitset
    digit_state: str = ""  # state of digits A to E


def _versions(text: str) -> tuple:
    out = []
    for part in text.split(","):
        low, _, high = part.partition("-")
        out += VERSIONS[VERSIONS.index(low) : VERSIONS.index(high or low) + 1]
    return tuple(out)


def _condition(text: str) -> tuple:
    out = []
    for part in text.split("&"):
        m = re.fullmatch(r"([A-Z_0-9]+)(!?=)([\d|]+)", part)
        if not m:
            raise ValueError(f"condition {part!r}")
        out.append((m[1], m[2] == "=", frozenset(map(int, m[3].split("|")))))
    return tuple(out)


def _body(tokens: list[str], end: bool = False) -> tuple:
    out = []
    while tokens:
        t = tokens.pop(0)
        if t == "}":
            if not end:
                raise ValueError("unexpected }")
            return tuple(out)
        if t.endswith("*{"):
            out.append(Item("loop", t[:-2], body=_body(tokens, True)))
        elif t.startswith("?") and t.endswith("{"):
            out.append(Item("group", when=_condition(t[1:-1]), body=_body(tokens, True)))
        else:
            name, _, condition = t.partition("?")
            out.append(Item("var", name, _condition(condition) if condition else ()))
    if end:
        raise ValueError("missing }")
    return tuple(out)


def _kind(name: str, d: dict) -> dict:
    """Numeric interpretation from the printed resolution, minimum and maximum."""
    r, low, high = d["resolution"].replace(" ", ""), d["min"].replace(" ", ""), d["max"].replace(" ", "")
    if name == "M_VERSION":
        return {"kind": "version"}
    if name == "X_TEXT":
        return {"kind": "char"}
    if name in ("NID_LRBG", "NID_PRVLRBG", "NID_LTRBG"):
        return {"kind": "group"}
    if name == "L_NVKRINT":
        return {"kind": "table", "unit": "m"}
    if "Q_SCALE" in r:
        return {"kind": "signed_distance" if low.startswith("-") else "distance", "unit": "m"}
    if r == "Bitset":
        return {"kind": "bitset"}
    if r == "BinaryCodedDecimal":
        return {"kind": "digits"}
    m = re.fullmatch(r"([\d.]+)(m/s2|km/h|ms|s|A|m|t|‰|days?|hours|Byte|bit|TextStringElement)?", r)
    if m:
        step, unit = float(m[1]), m[2] or ""
        unit = {"day": "days", "Byte": "octets", "bit": "bits", "TextStringElement": "characters"}.get(unit, unit)
        if unit == "ms":
            step, unit = step / 1000, "s"
        maximum = re.match(r"([\d.’']+)(km)?", high)
        top = None
        if maximum:
            value = float(re.sub("[’']", "", maximum[1])) * (1000 if maximum[2] and unit == "m" else 1)
            top = round(value / step)
        return {"kind": "number", "step": step, "unit": unit, "top": top}
    if r in ("Numbers", "Number", "integers") or name.startswith(("NID_", "N_")):
        return {"kind": "identity", "top": int(re.sub(r"\D", "", high)) if re.search(r"\d", high) else None}
    return {"kind": "enum"}


class Reference:
    """One set of layouts. ``older`` holds what only SUBSET-026-V230 defines for X = 1."""

    def __init__(self, definitions: str, extracted: dict, additions: dict, prefix: str = ""):
        self.packets: list[Packet] = []
        self.messages: list[Message] = []
        self.lists: dict[tuple[str, str], frozenset] = {}
        self._extracted, self._additions = extracted, additions
        section, rows = "", []
        for raw in definitions.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("["):
                section = line.strip("[]")
                continue
            head, *cells = (c.strip() for c in line.split("|", 4 if section.endswith("messages") else 1))
            rows.append((section, head.split(), cells))
        self.older = None if prefix else Reference(definitions, extracted, additions, "v230-")
        rows = [(name.removeprefix(prefix), head, cells) for name, head, cells in rows if name.startswith("v230-") == bool(prefix)]
        for section, head, cells in rows:
            if section == "lists":
                for v in _versions(head[1]):
                    self.lists[head[0], v] = frozenset(map(int, cells[0].split()))
        for section, head, cells in rows:
            if section == "lists":
                continue
            direction, number, versions, media, clause = head
            common = dict(direction=direction, number=int(number), clause=clause, media=frozenset(MEDIA[m] for m in media))
            if section == "packets":
                tokens = cells[0].split()
                bare = tokens[:1] == ["bare"]
                self.packets.append(Packet(**common, versions=_versions(versions), header=("NID_PACKET",) if bare else HEADERS[direction],
                                           body=_body(tokens[bare:])))  # fmt: skip
            else:
                tokens = cells[0].split()
                short = tokens[:1] == ["nolrbg"]
                header = MESSAGE_HEADER[direction][:-1] if short else MESSAGE_HEADER[direction]
                required = tuple(frozenset(map(int, c.split("/"))) for c in cells[1].split())
                for v in _versions(versions):  # @common depends on the version
                    optional = set()
                    for c in cells[2].split():
                        optional |= self.lists[c[1:], v] if c.startswith("@") else {int(c)}
                    self.messages.append(Message(**common, versions=(v,), header=header, body=_body(tokens[short:]), required=required,
                                                 optional=frozenset(optional)))  # fmt: skip
        for kind in (self.packets, self.messages):
            seen = [(d.direction if kind is self.packets else "", d.number, v) for d in kind for v in d.versions]
            if len(seen) != len(set(seen)):
                raise ValueError("a definition overlaps another one")
        self._p = {(d.direction, d.number, v): d for d in self.packets for v in d.versions}
        self._m = {(d.number, v): d for d in self.messages for v in d.versions}
        self._v: dict[tuple[str, str], Variable] = {}

    def packet(self, direction: str, number: int, version: str) -> Packet | None:
        return self._p.get((direction, number, version))

    def message(self, number: int, version: str) -> Message | None:
        return self._m.get((number, version))

    # ---- variables
    def sources(self, name: str, version: str):
        """Definitions of a variable in order of precedence: (edition, printed definition)."""
        e = self._extracted

        def of(key, *clauses):
            for d in e[key].get(name, ()):
                if not clauses or d["clause"].startswith(clauses):
                    yield key[:4], d

        if version[0] == "1":
            yield from of("V360-6", "6.5.1.")
            yield from of("V360-7")
        elif version in ("2.0", "2.1"):
            yield from of("V360-7")
        else:
            if version == "2.2":
                yield from of("V400-6", "6.5.2.3.6.", "6.5.1.5.35.2")
            if version in ("2.2", "2.3"):
                yield from of("V400-6", "6.5.1.5.27.3", "6.5.1.5.27.4", "6.5.1.5.27.5")
            yield from of("V400-7")

    def variable(self, name: str, version: str) -> Variable:
        if (name, version) not in self._v:
            self._v[name, version] = self._build(name, version)
        return self._v[name, version]

    def _build(self, name: str, version: str) -> Variable:
        found = next(self.sources(name, version), None)
        own = self._additions["define"].get(name)
        if own and version in _versions(own["versions"]):
            found = own["edition"], {"min": "", "max": "", "resolution": "", "notes": [], **own}
        if found is None:
            raise KeyError(f"{name} is not defined for {version}")
        edition, d = found
        d, kind = dict(d), ""
        for a in self._additions["variables"].get(name, ()):
            if version in _versions(a["versions"]):
                d.update({k: v for k, v in a.items() if k in ("bits", "min", "max", "resolution")})
                d["values"] = [*a.get("values", ()), *d["values"]] if not a.get("replace") else a["values"]
                kind = a.get("kind", kind)
        how = {"kind": kind, "top": None} if kind else _kind(name, d)
        ranges = tuple((v[1], v[2], v[3], tuple(v[4])) for v in d["values"] if v[0] == "range")
        masks = [v for v in d["values"] if v[0] == "mask"]
        bits = d["bits"]
        extra = {}
        if how["kind"] == "bitset":
            defined, spare = [], set()
            for _, mask, state, words in masks:
                bit = len(mask) - 1 - mask.index("1")
                spare.add(bit) if state == "spare" else defined.append((bit, tuple(words)))
            zero = next((s for low, high, s, _ in ranges if low == high == 0), "")
            extra = {"spare_bits": frozenset(spare), "defined_bits": tuple(sorted(defined)), "zero": zero}
        if how["kind"] == "digits":
            extra["digit_state"] = "spare" if any("spare" in n[1] for n in d["notes"]) else "not_used"
        if how["kind"] == "enum" and not ranges:
            how = {"kind": "identity", "top": None}
        return Variable(name, d["clause"], {"V360": "SUBSET-026-V360", "V400": "SUBSET-026-V400"}[edition], bits, values=ranges, **how, **extra)

    def names(self, version: str) -> set[str]:
        """Every variable that a packet, message or header of this version uses."""
        out = {*BALISE_HEADER, *LOOP_HEADER, "NID_PACKET"}

        def walk(items):
            for i in items:
                if i.kind == "loop":
                    out.add(i.name)
                if i.kind == "var" and i.name != "OTHER":
                    out.add(i.name)
                walk(i.body)

        for d in (*self.packets, *self.messages):
            if version in d.versions:
                out.update(d.header)
                walk(d.body)
        return out


@cache
def load() -> Reference:
    def read(name):
        path = FOLDER / name
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"V360-7": {}, "V360-6": {}, "V400-7": {}, "V400-6": {}}

    return Reference((FOLDER / "definitions.txt").read_text(encoding="utf-8"), read("extracted-variables.json"), read("additions.json"))
