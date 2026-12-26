"""The event, the only thing that travels between engine, database and views."""

from __future__ import annotations

from dataclasses import dataclass, field

from . import wire
from .catalogue import DIRECTIONS, LAYERS, MESSAGES, STATUSES
from .parsers import PARSERS

EVENT_ORIGINS = {"SIMULATED": "SYN", "LAB_GENERATED": "LAB"}  # with the prefix of the event ID


@dataclass(slots=True)
class Event:
    no: int
    t_ms: int
    direction: str
    layer: str
    category: str
    msg: str
    endpoint: str
    status: str
    channel: int
    level_db: float
    txn: int
    raw: bytes
    args: dict = field(default_factory=dict)
    # Provenance. A replay keeps the original values; the view adds that it is a replay.
    origin: str = "SIMULATED"
    source: str = "simulation"
    utc_us: int = 0  # wall clock: arrival in the application, or the producer's time stamp if the source has one
    container: str = "DEMO-TLV"
    # Search text per language, filled on first use. Not part of the event's identity.
    cache: dict = field(default_factory=dict, compare=False, repr=False)

    @property
    def uid(self) -> str:
        return f"{EVENT_ORIGINS[self.origin]}-{self.no:07d}"

    @property
    def name(self) -> str:
        return f"DEMO_{self.msg}"

    @property
    def channel_name(self) -> str:
        return f"SIM-CH-{self.channel:02d}" if self.channel else ""

    def decoded(self) -> wire.Decoded:
        return PARSERS[self.container].parse(self.raw)

    def check(self) -> None:
        """Raise ValueError if the event is not one this application could have made."""
        if self.msg not in MESSAGES or self.direction not in DIRECTIONS or self.layer not in LAYERS:
            raise ValueError(f"event {self.no}: unknown message, direction or layer")
        if self.origin not in EVENT_ORIGINS or self.container not in PARSERS or not self.source:
            raise ValueError(f"event {self.no}: unknown origin, container or source")
        if self.status not in STATUSES or self.t_ms < 0 or not isinstance(self.raw, bytes) or not isinstance(self.args, dict):
            raise ValueError(f"event {self.no}: invalid status, time, bytes or arguments")


def format_time(t_ms: float) -> str:
    """Simulation time since the start of the scenario."""
    t = max(0, int(t_ms))
    return f"{t // 3600000:02d}:{t // 60000 % 60:02d}:{t // 1000 % 60:02d}.{t % 1000:03d}"


def parse_time(text: str) -> int:
    """Inverse of format_time. Also accepts MM:SS and plain seconds."""
    parts = text.strip().split(":")
    if not 1 <= len(parts) <= 3:
        raise ValueError(text)
    total = 0.0
    for part in parts:
        number = float(part)
        if not 0 <= number < 1e9:
            raise ValueError(text)
        total = total * 60 + number
    return round(total * 1000)
