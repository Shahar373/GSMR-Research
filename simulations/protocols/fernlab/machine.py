"""Table-driven state machines, with checks on the table itself."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from .issues import Issue, Severity


@dataclass(frozen=True)
class Table:
    name: str
    initial: str
    events: frozenset[str]
    rules: Mapping[tuple[str, str], str]
    ignored: frozenset[tuple[str, str]] = frozenset()

    @property
    def states(self) -> set[str]:
        return {self.initial, *(s for s, _ in self.rules), *self.rules.values()}

    def problems(self) -> list[str]:
        """Gaps a reviewer would ask about: unreachable states, traps and unspecified events."""
        found = [
            f"unspecified: {s} + {e}"
            for s in sorted(self.states)
            for e in sorted(self.events)
            if (s, e) not in self.rules and (s, e) not in self.ignored
        ]
        found += [f"both rule and ignored: {s} + {e}" for s, e in sorted(self.rules.keys() & self.ignored)]
        found += [f"unreachable: {s}" for s in sorted(self.states - self.reachable(self.initial))]
        found += [
            f"no way back to {self.initial}: {s}" for s in sorted(self.states) if self.initial not in self.reachable(s)
        ]
        return found

    def reachable(self, start: str) -> set[str]:
        seen, todo = {start}, [start]
        while todo:
            state = todo.pop()
            for (source, _), target in self.rules.items():
                if source == state and target not in seen:
                    seen.add(target)
                    todo.append(target)
        return seen

    def mermaid(self) -> str:
        lines = ["stateDiagram-v2", f"    [*] --> {self.initial}"]
        return "\n".join(lines + [f"    {s} --> {t}: {e}" for (s, e), t in self.rules.items()])


@dataclass
class Machine:
    table: Table
    state: str = ""
    history: list[tuple[str, str, str]] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.state = self.state or self.table.initial

    def fire(self, event: str) -> bool:
        """Apply ``event``.  An event without a rule never changes the state."""
        if event not in self.table.events:
            raise ValueError(f"{event!r} is not an event of {self.table.name}")
        target = self.table.rules.get((self.state, event))
        if target is None:
            if (self.state, event) not in self.table.ignored:
                self.issues.append(Issue("EVENT_UNEXPECTED", Severity.WARNING, self.state, event))
            return False
        self.history.append((self.state, event, target))
        self.state = target
        return True


LINK = Table(
    name="fern-link",
    initial="CLOSED",
    events=frozenset({"open_request", "open_confirmed", "close_request", "close_confirmed", "gave_up"}),
    rules={
        ("CLOSED", "open_request"): "OPENING",
        ("OPENING", "open_confirmed"): "OPEN",
        ("OPENING", "close_request"): "CLOSING",
        ("OPENING", "gave_up"): "CLOSED",
        ("OPEN", "close_request"): "CLOSING",
        ("OPEN", "gave_up"): "CLOSED",
        ("CLOSING", "close_confirmed"): "CLOSED",
        ("CLOSING", "gave_up"): "CLOSED",
    },
    ignored=frozenset(
        {
            ("CLOSED", "open_confirmed"), ("CLOSED", "close_request"), ("CLOSED", "close_confirmed"), ("CLOSED", "gave_up"),
            ("OPENING", "open_request"), ("OPENING", "close_confirmed"),
            ("OPEN", "open_request"), ("OPEN", "open_confirmed"), ("OPEN", "close_confirmed"),
            ("CLOSING", "open_request"), ("CLOSING", "open_confirmed"), ("CLOSING", "close_request"),
        }
    ),
)  # fmt: skip
