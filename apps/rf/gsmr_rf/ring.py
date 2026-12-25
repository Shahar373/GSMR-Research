"""A bounded buffer of I/Q samples for one writer (the driver's callback) and one reader (the analysis).

The writer never waits and never allocates sample memory. If there is no room, the new block is dropped and counted.
Positions only grow, so no lock is needed: the writer publishes a position after the data is in place.
"""

from __future__ import annotations

import ctypes
import time
from collections import deque

import numpy as np


class Ring:
    def __init__(self, capacity: int):
        self.capacity = int(capacity)
        self._i = np.zeros(self.capacity, np.int16)
        self._q = np.zeros(self.capacity, np.int16)
        self._pi, self._pq = self._i.ctypes.data, self._q.ctypes.data
        self.written = 0
        self.read_to = 0
        self.last_write = 0.0  # time.perf_counter()
        self.overflow = 0  # samples
        self.overflow_events = 0
        self.peak = 0
        self._gap = False
        self._marks: deque = deque()  # (position, new stream description or None for a gap)

    # ---- writer
    def mark(self, info=None) -> None:
        """The next sample does not continue the previous one. ``info`` describes the samples from here on."""
        self._marks.append((self.written, info))
        self._gap = False

    def gap(self) -> None:
        self._gap = True

    def push_address(self, i_address: int, q_address: int, n: int) -> bool:
        start = self.written
        fill = start + n - self.read_to
        if fill > self.capacity:
            self.overflow += n
            self.overflow_events += 1
            self._gap = True
            return False
        if self._gap:
            self._marks.append((start, None))
            self._gap = False
        at = start % self.capacity
        head = min(n, self.capacity - at)
        ctypes.memmove(self._pi + 2 * at, i_address, 2 * head)
        ctypes.memmove(self._pq + 2 * at, q_address, 2 * head)
        if head < n:
            ctypes.memmove(self._pi, i_address + 2 * head, 2 * (n - head))
            ctypes.memmove(self._pq, q_address + 2 * head, 2 * (n - head))
        self.last_write = time.perf_counter()
        self.written = start + n
        if fill > self.peak:
            self.peak = fill
        return True

    def push(self, i: np.ndarray, q: np.ndarray) -> bool:
        i, q = np.ascontiguousarray(i, np.int16), np.ascontiguousarray(q, np.int16)
        return self.push_address(i.ctypes.data, q.ctypes.data, len(i))

    # ---- reader
    def segment(self) -> tuple[int, list]:
        """Samples that can be read without crossing a mark, and the marks that were reached."""
        written = self.written  # first: every mark before this position is already in the list
        reached = []
        while self._marks and self._marks[0][0] <= self.read_to:
            reached.append(self._marks.popleft()[1])
        end = min(written, self._marks[0][0]) if self._marks else written
        return max(0, end - self.read_to), reached

    def copy(self, n: int) -> tuple[np.ndarray, np.ndarray]:
        """The next n samples, without removing them."""
        at = self.read_to % self.capacity
        if at + n <= self.capacity:
            return self._i[at : at + n].copy(), self._q[at : at + n].copy()
        rest = n - (self.capacity - at)
        return np.concatenate((self._i[at:], self._i[:rest])), np.concatenate((self._q[at:], self._q[:rest]))

    def advance(self, n: int) -> None:
        self.read_to += n

    @property
    def available(self) -> int:
        return self.written - self.read_to

    def take_peak(self) -> int:
        peak, self.peak = max(self.peak, self.available), 0
        return peak
