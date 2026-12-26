"""The contract between data sources and the rest of the application."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol

from ..core.events import Event
from ..core.radio import SpectrumFrame


class Mode(StrEnum):
    LIVE_RF = "LIVE_RF"
    LAB_LIVE = "LAB_LIVE"
    REPLAY = "REPLAY"
    SIMULATION = "SIMULATION"


class Origin(StrEnum):
    """Provenance. MEASURED belongs to spectra only. IMPORTED is reserved: this version has no import."""

    MEASURED = "MEASURED"
    IMPORTED = "IMPORTED"
    LAB_GENERATED = "LAB_GENERATED"
    SIMULATED = "SIMULATED"
    REPLAYED = "REPLAYED"


class Link(StrEnum):
    IDLE = "IDLE"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    RECONNECTING = "RECONNECTING"  # lost; the runner keeps trying
    ENDED = "ENDED"  # the source said that nothing more will come
    UNAVAILABLE = "UNAVAILABLE"  # trying again cannot help
    FAILED = "FAILED"  # an error in the source code


FINAL = {Link.ENDED, Link.UNAVAILABLE, Link.FAILED}


class SourceProblem(Exception):
    """``reason`` selects a text in the language files; ``detail`` is shown as it is."""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason} {detail}".strip())
        self.reason, self.detail = reason, detail


class SourceLost(SourceProblem):
    """The connection is missing or broke. The runner tries again."""


class SourceUnavailable(SourceProblem):
    """The source cannot work in this installation."""


class SourceEnded(SourceProblem):
    """The source finished in the normal way."""


@dataclass(frozen=True, slots=True)
class SourceInfo:
    key: str  # written to every event
    mode: Mode
    origin: Origin
    label: str = ""  # file, device or scenario, shown as it is
    can_wait: bool = True  # the source keeps its data while the display is behind, so nothing has to be dropped
    can_pause: bool = False
    has_controls: bool = False  # speed and laboratory parameters
    has_events: bool = True


@dataclass(slots=True)
class TerminalView:
    name: str
    cell: str
    snr_db: float
    linked: bool


@dataclass(slots=True)
class Batch:
    """The result of one read."""

    events: list[Event] = field(default_factory=list)
    frames: list[SpectrumFrame] = field(default_factory=list)
    terminals: list[TerminalView] | None = None
    t_ms: float = 0.0
    missing: int = 0  # events the source knows it never received
    rejected: int = 0  # input that was not valid


class DataSource(Protocol):
    """All methods run in the runner's thread. ``read`` must return quickly and must not wait for data."""

    info: SourceInfo

    def open(self) -> None:
        """Connect, or connect again after SourceLost."""

    def read(self, elapsed_ms: float) -> Batch: ...

    def close(self) -> None:
        """Called after every open, also after a failure."""
