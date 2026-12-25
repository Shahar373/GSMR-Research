"""A stop-and-wait link over an in-memory channel with scripted faults.

It shows sequence numbers, acknowledgement, retransmission and the reporting of
unrecoverable errors to the layer above.  Time is modelled as attempts, so every
run is deterministic.  The channel can lose, corrupt or repeat a frame but never
delays one past the next exchange; a one-bit sequence number would not be safe if
it did.
"""

from __future__ import annotations

import struct
import zlib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from enum import Enum

from .issues import error
from .machine import LINK, Machine


class Kind(Enum):
    OPEN = 1
    CLOSE = 2
    DATA = 3
    ACK = 4


class Fault(Enum):
    NONE = "none"
    LOSE = "lose"
    CORRUPT = "corrupt"
    REPEAT = "repeat"


@dataclass(frozen=True)
class Frame:
    kind: Kind
    sequence: int
    payload: bytes = b""

    def pack(self) -> bytes:
        head = struct.pack(">BBH", self.kind.value, self.sequence, len(self.payload)) + self.payload
        return head + struct.pack(">I", zlib.crc32(head))

    @staticmethod
    def unpack(raw: bytes) -> Frame | None:
        """Return the frame, or ``None`` if it was damaged.  Damaged frames are dropped silently."""
        if len(raw) < 8 or zlib.crc32(raw[:-4]) != struct.unpack(">I", raw[-4:])[0]:
            return None
        kind, sequence, length = struct.unpack_from(">BBH", raw)
        if length != len(raw) - 8 or kind not in {k.value for k in Kind}:
            return None
        return Frame(Kind(kind), sequence, raw[4:-4])


class Channel:
    """Applies one scripted fault per frame, then behaves perfectly."""

    def __init__(self, faults: Iterable[Fault] = ()):
        self._faults: Iterator[Fault] = iter(faults)
        self.sent = 0

    def carry(self, frame: Frame) -> list[Frame]:
        self.sent += 1
        raw = frame.pack()
        fault = next(self._faults, Fault.NONE)
        if fault is Fault.LOSE:
            return []
        if fault is Fault.CORRUPT:
            raw = raw[:-1] + bytes([raw[-1] ^ 0x5A])
        copies = 2 if fault is Fault.REPEAT else 1
        return [f for f in (Frame.unpack(raw) for _ in range(copies)) if f is not None]


@dataclass
class Receiver:
    """Delivers each accepted payload once and acknowledges every valid frame."""

    delivered: list[bytes] = field(default_factory=list)
    is_open: bool = False
    expected: int = 0

    def handle(self, frame: Frame) -> Frame | None:
        if frame.kind is Kind.OPEN:
            self.is_open, self.expected = True, 0
        elif frame.kind is Kind.CLOSE:
            self.is_open = False
        elif frame.kind is Kind.DATA and self.is_open:
            if frame.sequence == self.expected:
                self.delivered.append(frame.payload)
                self.expected ^= 1
        else:
            return None
        return Frame(Kind.ACK, frame.sequence)


@dataclass
class Link:
    channel: Channel
    receiver: Receiver = field(default_factory=Receiver)
    max_attempts: int = 4
    machine: Machine = field(default_factory=lambda: Machine(LINK))
    _next: int = 0

    def open(self) -> None:
        self.machine.fire("open_request")
        self._exchange(Frame(Kind.OPEN, 0))
        self._next = 0
        self.machine.fire("open_confirmed")

    def send(self, payload: bytes) -> None:
        if self.machine.state != "OPEN":
            raise error("LINK_NOT_OPEN", "link", f"state is {self.machine.state}")
        self._exchange(Frame(Kind.DATA, self._next, payload))
        self._next ^= 1

    def close(self) -> None:
        self.machine.fire("close_request")
        self._exchange(Frame(Kind.CLOSE, 0))
        self.machine.fire("close_confirmed")

    def _exchange(self, frame: Frame) -> None:
        for _ in range(self.max_attempts):
            replies = [self.receiver.handle(f) for f in self.channel.carry(frame)]
            answers = [a for r in replies if r is not None for a in self.channel.carry(r)]
            if any(a.kind is Kind.ACK and a.sequence == frame.sequence for a in answers):
                return
        # Recovery is exhausted.  The sender cannot know whether the last frame arrived,
        # so the error goes up instead of being hidden.
        self.machine.fire("gave_up")
        raise error("LINK_FAILED", "link", f"no answer to {frame.kind.name} after {self.max_attempts} attempts")
