"""Replay records: fixtures placed on a time line, stored as one JSON object per line.

A record keeps the original octets and the origin, never decoded values. Every reader decodes again, so a stored
session cannot disagree with the decoder or pass a prepared result off as a decoded one.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass

from .etcs import decode
from .etcs.languages import VERSIONS, language
from .etcs.schema import TO_TRAIN
from .fixtures import Fixture, Origin
from .model import DecodeResult

RECORD_SCHEMA = "railproto-record/1"
MESSAGES = {n: m for v in VERSIONS for n, m in language(v).messages.items()}  # a number has the same direction in every version


@dataclass(frozen=True, slots=True)
class Record:
    no: int
    t_ms: int  # position on the replay time line; the fixtures themselves have no time stamps
    direction: str  # DL: to the train, UL: to the trackside
    protocol: str
    container: str
    system_version: str
    bit_length: int
    raw: bytes
    fixture_id: str
    origin: str
    source: dict

    def decoded(self) -> DecodeResult:
        return decode(self.raw, self.container, bit_length=self.bit_length, system_version=self.system_version)

    def to_json(self) -> str:
        return json.dumps({"schema": RECORD_SCHEMA} | asdict(self) | {"raw": self.raw.hex()}, ensure_ascii=False, sort_keys=True)

    @classmethod
    def from_json(cls, line: str) -> Record:
        d = json.loads(line)
        if not isinstance(d, dict) or d.pop("schema", None) != RECORD_SCHEMA:
            raise ValueError(f"not a {RECORD_SCHEMA}")
        r = cls(**d | {"raw": bytes.fromhex(d["raw"])})
        Origin(r.origin)
        if (r.bit_length + 7) // 8 != len(r.raw):
            raise ValueError("bit_length does not match the octets")
        return r


def timeline(fixtures: Iterable[Fixture], step_ms: int = 1000) -> Iterator[Record]:
    """Place fixtures at equal distances. The spacing is a display choice, not a measured time."""
    for no, f in enumerate(fixtures):
        message = MESSAGES.get(f.data[0]) if f.kind == "RADIO" and f.data else None
        direction = "DL" if f.kind != "RADIO" or message and message.direction == TO_TRAIN else "UL" if message else "SYS"
        yield Record(no, no * step_ms, direction, "ETCS", f.kind, f.system_version, f.bit_length, f.data, f.id, str(f.origin), f.source)
