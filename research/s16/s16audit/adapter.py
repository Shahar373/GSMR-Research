"""Run the decoder under test and translate its result. The only module of this package that imports ``railproto``."""

from __future__ import annotations

import sys
from dataclasses import dataclass

from .inventory import ROOT, Entry

if str(ROOT / "decoder") not in sys.path:
    sys.path.insert(0, str(ROOT / "decoder"))


# Rule of the oracle -> issue code of the decoder under test. None: the decoder has no check for the rule.
ISSUE_FOR = {
    "SPARE_VALUE": "INVALID_VALUE", "LENGTH_PACKET": "PACKET_LENGTH", "LENGTH_MESSAGE": "MESSAGE_LENGTH", "INCOMPLETE": "TRUNCATED",
    "PACKET_UNKNOWN": "UNKNOWN_PACKET", "PACKET_MISSING": "PACKET_MISSING", "PACKET_REPEATED": "PACKET_REPEATED", "END_MISSING": "END_MISSING",
    "DIRECTION": "DIRECTION", "MEDIA": "MEDIUM", "MESSAGE_UNKNOWN": "UNKNOWN_MESSAGE", "VERSION_NOT_VALID": "VERSION_UNSUPPORTED",
    "VERSION_IGNORED": "VERSION_UNSUPPORTED", "PACKET_MEDIA": "PACKET_MEDIUM", "PACKET_NOT_LISTED": "PACKET_NOT_LISTED",
    "PACKET_VERSION": "PACKET_VERSION", "PACKET_POSITION": "PACKET_ORDER", "ACK_NOT_ZERO": "ACK_NOT_ALLOWED", "GROUP_POSITION": "GROUP_POSITION",
    "DIGIT_NOT_USED": "INVALID_VALUE", "VALUE_UNDEFINED": None, "SENDER_CONFLICT": None, "ORDER": None, "IDENTITY_REPEATED": None,
    "COMBINATION": None, "EDITION_CONFLICT": None, "IDENTITY_MEDIA": None, "GROUP_UNKNOWN": None,
}  # fmt: skip


@dataclass(frozen=True)
class Seen:
    """One leaf of the decoder result, without presentation details."""

    name: str
    kind: str
    offset: int
    bits: int
    raw: int | None
    index: tuple
    value: object
    unit: str
    meaning: str
    valid: bool
    clause: str


@dataclass(frozen=True)
class Observation:
    verdict: str
    version: str
    specification: str
    leaves: tuple
    issues: tuple  # (code, severity, offset, bits)


def observe(data: bytes, container: str, bit_length: int, system_version: str | None) -> Observation:
    from railproto.etcs import decode

    r = decode(data, container, bit_length=bit_length, system_version=system_version or "2.1")
    leaves = tuple(Seen(f.name, f.kind, f.bit_offset, f.bit_length, f.raw, tuple(f.index), f.value, f.unit, f.meaning, f.valid, f.clause)
                   for f in r.leaves())  # fmt: skip
    return Observation(str(r.verdict), r.system_version, r.specification, leaves,
                       tuple((i.code, str(i.severity), i.bit_offset, i.bit_length) for i in r.issues))  # fmt: skip


def observe_entry(e: Entry) -> Observation:
    return observe(e.data, e.kind, e.bit_length, e.session_version)


def unreported(expectation, o: Observation) -> list[str]:
    """Rules that the data breaks and that no issue of the decoder mentions. An equal verdict does not show these."""
    codes = {i[0] for i in o.issues}
    return [r for r in expectation.rules() if ISSUE_FOR[r] not in codes]
