"""Bounded, thread-safe delivery from a source to the display, with counters and latencies."""

from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass, field

from .base import Batch

MAX_FRAMES = 8


@dataclass(slots=True)
class Counters:
    received: int = 0
    delivered: int = 0
    dropped: int = 0  # events thrown away because the display was behind
    missing: int = 0  # events that never reached the application
    rejected: int = 0  # invalid input
    dropped_frames: int = 0  # pictures that were replaced by newer ones
    depth: int = 0
    high_water: int = 0


@dataclass(slots=True)
class Delivery(Batch):
    counters: Counters = field(default_factory=Counters)


class BoundedQueue:
    """Events keep their order. When the queue is full, the oldest events are dropped and counted.

    A source that can wait is not read while ``full`` is true, so for it nothing is dropped. Pictures are only a view of the
    present state; a slow display gets the newest ones.
    """

    def __init__(self, capacity: int = 20_000, clock=time.perf_counter):
        if capacity < 1:
            raise ValueError("capacity")
        self.capacity, self._clock = capacity, clock
        self._lock = threading.Lock()
        self._events: deque = deque()
        self._arrivals: deque = deque()  # [time, number of events] in the order of the events
        self._frames: list = []
        self._terminals = None
        self._t_ms = 0.0
        self._c = Counters()
        self._latency: deque[float] = deque(maxlen=512)

    @property
    def full(self) -> bool:
        return len(self._events) >= self.capacity

    def put(self, batch: Batch) -> None:
        with self._lock:
            c = self._c
            self._events.extend(batch.events)
            if batch.events:
                self._arrivals.append([self._clock(), len(batch.events)])
            c.received += len(batch.events)
            c.missing += batch.missing
            c.rejected += batch.rejected
            c.high_water = max(c.high_water, min(len(self._events), self.capacity))
            excess = len(self._events) - self.capacity
            if excess > 0:
                c.dropped += excess
                for _ in range(excess):
                    self._events.popleft()
                self._forget(excess)
            self._frames += batch.frames
            if len(self._frames) > MAX_FRAMES:
                c.dropped_frames += len(self._frames) - MAX_FRAMES
                self._frames = self._frames[-MAX_FRAMES:]
            if batch.terminals is not None:
                self._terminals = batch.terminals
            self._t_ms = batch.t_ms

    def _forget(self, count: int) -> None:
        while count:
            first = self._arrivals[0]
            part = min(count, first[1])
            first[1] -= part
            count -= part
            if not first[1]:
                self._arrivals.popleft()

    def take(self) -> Delivery:
        with self._lock:
            now = self._clock()
            self._latency.extend((now - t) * 1000 for t, _ in self._arrivals)
            events, self._events = list(self._events), deque()
            self._arrivals.clear()
            frames, self._frames = self._frames, []
            terminals, self._terminals = self._terminals, None
            self._c.delivered += len(events)
            return Delivery(events, frames, terminals, self._t_ms, counters=self._snapshot())

    def _snapshot(self) -> Counters:
        c = self._c
        return Counters(c.received, c.delivered, c.dropped, c.missing, c.rejected, c.dropped_frames, len(self._events), c.high_water)

    def counters(self) -> Counters:
        with self._lock:
            return self._snapshot()

    def latency_ms(self) -> tuple[float, float]:
        """Median and maximum time from the arrival in the application to the delivery to the display, for recent batches."""
        with self._lock:
            values = sorted(self._latency)
        return (values[len(values) // 2], values[-1]) if values else (0.0, 0.0)
