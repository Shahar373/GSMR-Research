"""Stable fixture identity, scheme ``fx1``.

Three identifiers answer three questions:

* content id: is it the same input for a decoder? A hash of container, session version, bit length and octets.
* occurrence id: is it the same published place, or the same laboratory case? Document, file, step and message.
* entry key: which entry of which packaged file is it? This one may change when files are reorganised.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict

from .inventory import Entry

SCHEME = "fx1"


def content_id(container: str, session_version: str | None, bit_length: int, data: bytes) -> str:
    """The session version counts for radio only: telegrams carry M_VERSION, and a declared version has no effect on them."""
    if len(data) != (bit_length + 7) // 8:
        raise ValueError("bit_length and octets disagree")
    if bit_length % 8 and data[-1] & (1 << (8 - bit_length % 8)) - 1:
        raise ValueError("unused bits of the last octet must be 0")
    if container == "RADIO" and not session_version:
        raise ValueError("a radio message needs the session version")
    text = "\n".join((SCHEME, "ETCS", container, session_version if container == "RADIO" else "-", str(bit_length), data.hex().upper(), ""))
    return f"{SCHEME}-{hashlib.sha256(text.encode('ascii')).hexdigest()[:32]}"


def entry_content_id(e: Entry) -> str:
    return content_id(e.kind, e.session_version, e.bit_length, e.data)


def occurrence_id(e: Entry) -> str:
    if e.origin == "LAB_GENERATED":
        return f"LAB/{e.id}"
    s = e.source
    return f"{s['document']}/{s['file'].removesuffix('.mdb')}@{s['sha256'][:12]}#{s['step']}.{s['message']}"


def index(entries: list[Entry]) -> dict:
    """Identity of every entry with the findings: duplicates, collisions and shared content."""
    contents, occurrences, ids = defaultdict(list), defaultdict(list), defaultdict(list)
    for e in entries:
        contents[entry_content_id(e)].append(e)
        occurrences[occurrence_id(e)].append(e)
        ids[e.id].append(e)
    duplicate = {k: v for k, v in ids.items() if len(v) > 1}
    return {
        "scheme": SCHEME,
        "entries": len(entries), "distinct_ids": len(ids), "distinct_occurrences": len(occurrences), "distinct_contents": len(contents),
        "duplicate_ids": {k: [e.key for e in v] for k, v in sorted(duplicate.items())},
        "colliding_ids": sorted(k for k, v in duplicate.items() if len({entry_content_id(e) for e in v}) > 1),
        "colliding_occurrences": sorted(k for k, v in occurrences.items() if len({entry_content_id(e) for e in v}) > 1),
        "shared_contents": {k: sorted({occurrence_id(e) for e in v}) for k, v in sorted(contents.items()) if len({occurrence_id(e) for e in v}) > 1},
    }  # fmt: skip
