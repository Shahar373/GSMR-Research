"""Segmentation and reassembly of byte strings, tolerant of reordering and repetition."""

from __future__ import annotations

from dataclasses import dataclass, field

from .issues import error


@dataclass(frozen=True)
class Segment:
    transfer: int
    index: int
    count: int
    data: bytes


def split(payload: bytes, transfer: int, size: int) -> list[Segment]:
    if size < 1:
        raise ValueError("segment size must be positive")
    chunks = [payload[i : i + size] for i in range(0, len(payload), size)] or [b""]
    return [Segment(transfer, i, len(chunks), c) for i, c in enumerate(chunks)]


@dataclass
class Reassembler:
    """Collects segments.  Bounded, so that a sender cannot make it grow without limit."""

    max_octets: int = 64 * 1024
    max_open: int = 8
    _open: dict[int, dict[int, bytes]] = field(default_factory=dict)
    _count: dict[int, int] = field(default_factory=dict)

    def add(self, seg: Segment) -> bytes | None:
        """Return the payload when ``seg`` completes its transfer, otherwise ``None``."""
        path = f"transfer {seg.transfer}"
        if seg.count < 1 or not 0 <= seg.index < seg.count:
            raise error("SEGMENT_INVALID", path, f"index {seg.index} of {seg.count}")
        if seg.transfer not in self._open and len(self._open) >= self.max_open:
            raise error("TOO_MANY_TRANSFERS", path, f"limit is {self.max_open}")
        parts = self._open.setdefault(seg.transfer, {})
        if self._count.setdefault(seg.transfer, seg.count) != seg.count:
            self.abandon(seg.transfer)
            raise error("SEGMENT_CONFLICT", path, "segment count changed")
        if parts.get(seg.index, seg.data) != seg.data:
            self.abandon(seg.transfer)
            raise error("SEGMENT_CONFLICT", path, f"two versions of segment {seg.index}")
        parts[seg.index] = seg.data
        if sum(map(len, parts.values())) > self.max_octets:
            self.abandon(seg.transfer)
            raise error("TRANSFER_TOO_LONG", path, f"limit is {self.max_octets} octets")
        if len(parts) < seg.count:
            return None
        payload = b"".join(parts[i] for i in range(seg.count))
        self.abandon(seg.transfer)
        return payload

    def missing(self, transfer: int) -> list[int]:
        return [i for i in range(self._count.get(transfer, 0)) if i not in self._open[transfer]]

    def abandon(self, transfer: int) -> None:
        self._open.pop(transfer, None)
        self._count.pop(transfer, None)
