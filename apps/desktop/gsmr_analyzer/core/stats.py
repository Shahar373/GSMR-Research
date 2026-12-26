"""Counters that are updated incrementally, and the comparison of two experiments."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field

import numpy as np

from .events import Event


@dataclass
class Stats:
    total: int = 0
    first_ms: int | None = None
    last_ms: int = 0
    direction: Counter = field(default_factory=Counter)
    layer: Counter = field(default_factory=Counter)
    status: Counter = field(default_factory=Counter)
    category: Counter = field(default_factory=Counter)
    message: Counter = field(default_factory=Counter)
    per_second: Counter = field(default_factory=Counter)
    per_second_bad: Counter = field(default_factory=Counter)

    def add(self, events: Iterable[Event]) -> None:
        for e in events:
            self.total += 1
            if self.first_ms is None:
                self.first_ms = e.t_ms
            self.last_ms = max(self.last_ms, e.t_ms)
            self.direction[e.direction] += 1
            self.layer[e.layer] += 1
            self.status[e.status] += 1
            self.category[e.category] += 1
            self.message[e.msg] += 1
            second = e.t_ms // 1000
            self.per_second[second] += 1
            if e.status != "OK":
                self.per_second_bad[second] += 1

    @property
    def duration_s(self) -> float:
        return 0.0 if self.first_ms is None else (self.last_ms - self.first_ms) / 1000

    @property
    def mean_rate(self) -> float:
        return self.total / self.duration_s if self.duration_s else 0.0

    @property
    def problem_share(self) -> float:
        return 1 - self.status["OK"] / self.total if self.total else 0.0

    def rate_series(self, last_s: int | None = None, until_s: int | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Seconds, events per second, and events per second that were not OK."""
        end = self.last_ms // 1000 if until_s is None else until_s
        start = (self.first_ms or 0) // 1000 if last_s is None else max(0, end - last_s)
        if end - start < 100_000:
            x = np.arange(start, end + 1)
        else:  # only the seconds with events and their neighbours; the line between them is zero
            near = {s + d for s in self.per_second for d in (-1, 0, 1)}
            x = np.array(sorted(s for s in near | {start, end} if start <= s <= end), np.int64)
        return x, np.array([self.per_second[int(s)] for s in x]), np.array([self.per_second_bad[int(s)] for s in x])


def stats_of(events: Iterable[Event]) -> Stats:
    s = Stats()
    s.add(events)
    return s


@dataclass(frozen=True)
class Comparison:
    a: Stats
    b: Stats
    first_difference: int | None  # index of the first event that differs, None if the experiments are identical

    @property
    def identical(self) -> bool:
        return self.first_difference is None

    def rows(self) -> list[tuple[str, str, float, float]]:
        """(section, key, value A, value B)."""
        a, b = self.a, self.b
        rows = [
            ("summary", "total", a.total, b.total),
            ("summary", "duration", a.duration_s, b.duration_s),
            ("summary", "mean_rate", a.mean_rate, b.mean_rate),
            ("summary", "problem_share", 100 * a.problem_share, 100 * b.problem_share),
        ]
        for section in ("direction", "layer", "status", "message"):
            ca, cb = getattr(a, section), getattr(b, section)
            rows += [(section, key, ca[key], cb[key]) for key in sorted(ca.keys() | cb.keys())]
        return rows


def compare(a: list[Event], b: list[Event]) -> Comparison:
    first = next((i for i, (x, y) in enumerate(zip(a, b)) if x.t_ms != y.t_ms or x.raw != y.raw or x.status != y.status), None)
    if first is None and len(a) != len(b):
        first = min(len(a), len(b))
    return Comparison(stats_of(a), stats_of(b), first)
