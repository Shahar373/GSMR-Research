"""Read the packaged fixture files without the loader of the decoder package."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "decoder" / "fixtures"


@dataclass(frozen=True)
class Entry:
    file: str  # file name without folder
    position: int  # position in the file, from 0
    id: str
    origin: str
    kind: str
    session_version: str | None  # as declared by the file; the decoder uses it for radio only
    bit_length: int
    data: bytes
    source: dict
    adapted: tuple
    rows: tuple  # (name, bits, raw)
    expect: dict = field(default_factory=dict)
    classification: dict = field(default_factory=dict)
    note: str = ""

    @property
    def key(self) -> str:
        """Unique within the packaged set, readable, but bound to the file name."""
        return f"{self.file}::{self.id}"


def read(path: Path) -> list[Entry]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    defaults = doc.get("defaults", {})
    out = []
    for k, v in enumerate(doc["vectors"]):
        m = {**defaults, **v, "source": {**defaults.get("source", {}), **v.get("source", {})}}
        if m.get("plaintext") is not True or not m.get("authorisation"):
            raise ValueError(f"{path.name}: {m.get('id')} is not a stated plaintext fixture")
        out.append(Entry(path.name, k, m["id"], m["origin"], m["kind"], m.get("system_version"), m["bit_length"], bytes.fromhex(m["hex"]), m["source"],
                         tuple(m.get("adapted", ())), tuple(tuple(r) for r in m.get("rows", ())), m.get("expect", {}), m.get("classification", {}),
                         m.get("note", "")))  # fmt: skip
    return out


def load(folder: Path = FIXTURES) -> list[Entry]:
    """All entries in the order that the desktop application uses: files by name, then file order."""
    return [e for p in sorted(folder.glob("*.json")) for e in read(p)]


def digests(folder: Path = FIXTURES) -> dict[str, str]:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.glob("*.json"))}
