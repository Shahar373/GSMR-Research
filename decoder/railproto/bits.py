"""Bit-level reading and writing, most significant bit first [SUBSET-026-V360, 7.3.2.10]."""

from __future__ import annotations


class OutOfBits(Exception):
    """A read went past the end of the available bits."""

    def __init__(self, position: int, wanted: int, available: int):
        super().__init__(f"{wanted} bits wanted at bit {position}, {available} available")
        self.position, self.wanted, self.available = position, wanted, available


class BitReader:
    """Reads unsigned integers from bytes. ``end`` limits reading to a part of the data."""

    __slots__ = ("_length", "_value", "end", "pos")

    def __init__(self, data: bytes, bit_length: int | None = None):
        total = len(data) * 8
        self._length = total if bit_length is None else bit_length
        if not 0 <= self._length <= total:
            raise ValueError(f"bit_length {bit_length} does not fit {len(data)} octets")
        self._value = int.from_bytes(data, "big") >> (total - self._length)
        self.pos = 0
        self.end = self._length

    @property
    def length(self) -> int:
        return self._length

    @property
    def left(self) -> int:
        return self.end - self.pos

    def peek(self, bits: int, offset: int = 0) -> int:
        start = self.pos + offset
        if bits < 0 or start + bits > self.end:
            raise OutOfBits(start, bits, max(0, self.end - start))
        return (self._value >> (self._length - start - bits)) & ((1 << bits) - 1)

    def read(self, bits: int) -> int:
        value = self.peek(bits)
        self.pos += bits
        return value


class BitWriter:
    """Joins values into bytes."""

    __slots__ = ("_value", "length")

    def __init__(self):
        self._value = 0
        self.length = 0

    def write(self, value: int, bits: int) -> None:
        if bits < 0 or not 0 <= value < 1 << bits:
            raise ValueError(f"{value} does not fit {bits} bits")
        self._value = self._value << bits | value
        self.length += bits

    def to_bytes(self) -> bytes:
        """The bits, left aligned. Unused bits of the last octet are zero."""
        octets = (self.length + 7) // 8
        return (self._value << (octets * 8 - self.length)).to_bytes(octets, "big")
