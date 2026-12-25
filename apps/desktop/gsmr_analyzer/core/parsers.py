"""Frame parsers by container name.

A parser describes bytes that the application already has; it is never a way to get them. The offline decoder of research
session S7 can be added here through a class that turns its result into ``wire.Decoded``.
"""

from __future__ import annotations

from typing import Protocol

from . import wire
from .catalogue import CODES


class FrameParser(Protocol):
    container: str
    basis: str  # the standard with its version, or FICTIONAL

    def parse(self, raw: bytes) -> wire.Decoded:
        """Never raises for bad input; problems are listed as issues."""


class DemoParser:
    container = "DEMO-TLV"
    basis = "FICTIONAL"

    def parse(self, raw: bytes) -> wire.Decoded:
        return wire.decode(raw, CODES)


PARSERS: dict[str, FrameParser] = {p.container: p for p in (DemoParser(),)}
