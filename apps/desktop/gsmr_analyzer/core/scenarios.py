"""Built-in fictional scenarios. All numbers are chosen for demonstration; none is a measurement."""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields

CELLS = tuple(f"SIM-CELL-{c}" for c in "ABCDEF")
GROUPS = ("SIM-GROUP-1", "SIM-GROUP-2")
ROLES = ("DEMO-DRIVER", "DEMO-GUARD", "DEMO-SHUNTER", "DEMO-ENGINEER")
MAX_TERMINALS = 9
MOBILITY_MODELS = ("LINE", "SHUTTLE", "STATIC")


@dataclass(frozen=True, slots=True)
class LabParams:
    """The laboratory controls. Levels are relative dB on an arbitrary scale, not dBm."""

    noise_db: float = -75.0
    strength_db: float = 0.0
    mobility: str = "LINE"
    speed_kmh: float = 160.0
    fading_db: float = 4.0

    LIMITS = {"noise_db": (-100.0, -20.0), "strength_db": (-40.0, 20.0), "speed_kmh": (0.0, 500.0), "fading_db": (0.0, 20.0)}

    def __post_init__(self):
        for name, (low, high) in self.LIMITS.items():
            if not low <= getattr(self, name) <= high:
                raise ValueError(f"{name} is outside {low}..{high}")
        if self.mobility not in MOBILITY_MODELS:
            raise ValueError(f"unknown mobility model {self.mobility!r}")

    def as_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> LabParams:
        names = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in names})


@dataclass(frozen=True, slots=True)
class Gate:
    """A repeating interval with additional loss, for coverage effects."""

    cycle_ms: int
    start_ms: int
    end_ms: int
    loss_db: float

    def loss(self, t_ms: float) -> float:
        return self.loss_db if self.start_ms <= t_ms % self.cycle_ms < self.end_ms else 0.0


@dataclass(frozen=True, slots=True)
class Scenario:
    key: str
    terminals: int
    rate: float  # multiplies the frequency of periodic events
    params: LabParams
    seed: int
    gates: tuple[Gate, ...] = ()
    fault_rate: float = 0.0  # share of frames altered on purpose
    call_period_ms: int = 12000
    alert_period_ms: int = 60000
    session_period_ms: int = 15000
    session_blocks: int = 6


SCENARIOS = {
    s.key: s
    for s in (
        Scenario("NORMAL", 5, 1.3, LabParams(), 1001),
        Scenario("HIGH_ACTIVITY", 9, 14.0, LabParams(), 1002, call_period_ms=2500, alert_period_ms=20000,
                 session_period_ms=2500, session_blocks=20),
        Scenario("WEAK_SIGNAL", 5, 1.5, LabParams(strength_db=-34.0, fading_db=10.0), 1003),
        Scenario("COVERAGE_LOSS", 5, 1.5, LabParams(), 1004, gates=(Gate(45000, 12000, 22000, 80.0),)),
        Scenario("RECOVERY", 6, 1.5, LabParams(), 1005,
                 gates=(Gate(60000, 0, 6000, 80.0), Gate(60000, 6000, 14000, 42.0), Gate(60000, 14000, 20000, 30.0))),
        Scenario("VALIDATION_ERRORS", 5, 1.5, LabParams(), 1006, fault_rate=0.18),
        Scenario("MOBILITY", 8, 1.2, LabParams(speed_kmh=300.0, fading_db=6.0), 1007),
        Scenario("MIXED_UL_DL", 7, 2.5, LabParams(speed_kmh=80.0), 1008, call_period_ms=6000, session_period_ms=5000,
                 session_blocks=14),
    )
}  # fmt: skip
