"""Input files for offline decoding: plaintext bytes with a declared origin, and optionally the published values.

The decoder never sees the expected values. ``decode_fixture`` hands over the bytes, the container type and, for radio
messages, the agreed system version; ``differences`` compares the result with the expected rows afterwards.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from .bits import BitWriter
from .etcs import decode
from .etcs.schema import SYNONYMS
from .model import DecodeResult

FIXTURE_SCHEMA = "railproto-fixture/1"


class Origin(StrEnum):
    OFFICIAL_VECTOR = "OFFICIAL_VECTOR"  # rows published in a conformance test specification
    PUBLISHED_EXAMPLE = "PUBLISHED_EXAMPLE"  # printed in a public document that is not a test specification
    LAB_GENERATED = "LAB_GENERATED"  # assembled by this project from explicit rows


class FixtureError(ValueError):
    """The file is not an authorised, complete fixture."""


@dataclass(frozen=True, slots=True)
class Row:
    """One expected variable: name, length and raw value."""

    name: str
    bits: int
    raw: int


@dataclass(frozen=True, slots=True)
class Fixture:
    id: str
    origin: Origin
    source: dict  # document, edition, file, step and similar
    kind: str  # BALISE, LOOP or RADIO
    system_version: str  # of the session, used for radio messages only
    bit_length: int
    data: bytes
    note: str = ""
    adapted: tuple[str, ...] = ()  # what differs from the source
    rows: tuple[Row, ...] = ()
    expect: dict = field(default_factory=dict)  # verdict and issue codes, for lab fixtures and recorded differences
    classification: dict = field(default_factory=dict)  # why the published rows and the decoder differ
    authorisation: str = ""


def assemble(rows) -> tuple[bytes, int]:
    """Concatenate rows, most significant bit first. This uses no knowledge about packets or variables."""
    w = BitWriter()
    for r in rows:
        w.write(r.raw, r.bits)
    return w.to_bytes(), w.length


def load_fixture(item: dict) -> Fixture:
    def need(key, kind):
        if not isinstance(item.get(key), kind) or isinstance(item[key], bool) and kind is not bool:
            raise FixtureError(f"{item.get('id', '?')}: {key} is missing or has the wrong type")
        return item[key]

    if need("plaintext", bool) is not True:
        raise FixtureError(f"{item['id']}: only plaintext application data is accepted")
    if not need("authorisation", str).strip():
        raise FixtureError(f"{item['id']}: the authorisation must be stated")
    source = need("source", dict)
    if not source.get("document"):
        raise FixtureError(f"{item['id']}: the source document must be stated")
    try:
        origin = Origin(need("origin", str))
        data = bytes.fromhex(need("hex", str))
    except ValueError as e:
        raise FixtureError(f"{item['id']}: {e}") from None
    bits = need("bit_length", int)
    if (bits + 7) // 8 != len(data):
        raise FixtureError(f"{item['id']}: bit_length {bits} does not match {len(data)} octets")
    rows = tuple(Row(*r) for r in item.get("rows", ()))
    return Fixture(need("id", str), origin, source, need("kind", str), item.get("system_version", "2.1"), bits, data,
                   item.get("note", ""), tuple(item.get("adapted", ())), rows, item.get("expect", {}), item.get("classification", {}), item["authorisation"])  # fmt: skip


def load_file(path: str | Path) -> list[Fixture]:
    """Read a fixture file. Entries inherit the ``defaults`` of the file."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("schema") != FIXTURE_SCHEMA:
        raise FixtureError(f"{path}: not a {FIXTURE_SCHEMA} file")
    return [load_fixture({**doc.get("defaults", {}), **v, "source": {**doc.get("defaults", {}).get("source", {}), **v.get("source", {})}})
            for v in doc["vectors"]]  # fmt: skip


def decode_fixture(f: Fixture) -> DecodeResult:
    return decode(f.data, f.kind, bit_length=f.bit_length, system_version=f.system_version)


def differences(result: DecodeResult, rows) -> list[str]:
    """Compare decoded variables with the expected rows, in order: name, length, raw value and position.

    Names that another issue of the SRS uses for the same variable count as equal (``schema.SYNONYMS``).
    """
    got = [(x.name, x.bit_length, x.raw, x.bit_offset) for x in result.leaves() if x.kind == "variable"]
    out, position = [], 0
    for k, r in enumerate(rows):
        want = (r.name, r.bits, r.raw, position)
        if k >= len(got) or got[k][1:] != want[1:] or SYNONYMS.get(got[k][0], got[k][0]) != SYNONYMS.get(r.name, r.name):
            out.append(f"row {k + 1}: expected {want}, decoded {got[k] if k < len(got) else 'nothing'}")
            break  # everything after the first difference is shifted
        position += r.bits
    else:
        if len(got) > len(rows):
            out.append(f"{len(got) - len(rows)} decoded variables without an expected row, first {got[len(rows)]}")
    return out
