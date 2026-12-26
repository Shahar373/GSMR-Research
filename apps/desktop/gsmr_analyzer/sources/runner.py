"""Runs one source on a background thread: connection, pace, back pressure, recovery, checks of provenance."""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field

from .base import FINAL, DataSource, Link, SourceEnded, SourceLost, SourceUnavailable
from .queue import BoundedQueue, Counters, Delivery

log = logging.getLogger(__name__)
TICK_S = 0.04
BACKOFF_S = (0.5, 5.0)  # first and longest pause between attempts


@dataclass(frozen=True, slots=True)
class Status:
    link: Link = Link.IDLE
    reason: str = ""
    detail: str = ""
    losses: int = 0  # how often a working connection broke
    attempts: int = 0  # failed attempts since the last success
    waiting: bool = False  # the source waits for the display
    counters: Counters = field(default_factory=Counters)
    latency_ms: float = 0.0
    latency_max_ms: float = 0.0
    read_ms: float = 0.0  # processing time of the slowest recent read
    delay_ms: float | None = None  # from the time stamp of the producer to the arrival here, if the source knows it


class SourceRunner:
    """One runner serves one source once. It never changes to another source: if the source fails, there is no data."""

    def __init__(self, source: DataSource, capacity: int = 20_000, tick_s: float = TICK_S, backoff_s: tuple = BACKOFF_S):
        self.source, self.queue = source, BoundedQueue(capacity)
        self._tick, self._backoff = tick_s, backoff_s
        self._stop, self._paused = threading.Event(), False
        self._link, self._reason, self._detail = Link.IDLE, "", ""
        self._losses = self._attempts = 0
        self._waiting = False
        self._read_ms = 0.0
        self._thread = threading.Thread(target=self._run, name=f"source-{source.info.key}", daemon=True)

    # ---- called by the display
    def start(self) -> None:
        self._link = Link.CONNECTING
        self._thread.start()

    def pause(self, paused: bool) -> None:
        if paused and not self.source.info.can_pause:
            raise ValueError("this source cannot pause")
        self._paused = paused

    def stop(self, timeout_s: float = 5.0) -> bool:
        """End the thread. Afterwards ``collect`` still returns what arrived before."""
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout_s)
        return not self._thread.is_alive()

    @property
    def alive(self) -> bool:
        return self._thread.is_alive()

    def collect(self) -> Delivery:
        return self.queue.take()

    def status(self) -> Status:
        median, worst = self.queue.latency_ms()
        return Status(self._link, self._reason, self._detail, self._losses, self._attempts, self._waiting, self.queue.counters(),
                      median, worst, self._read_ms, getattr(self.source, "delay_ms", None))  # fmt: skip

    # ---- source thread
    def _set(self, link: Link, problem=None) -> None:
        self._reason, self._detail = (problem.reason, problem.detail) if problem else ("", "")
        if link is not self._link:
            log.info("source %s: %s %s", self.source.info.key, link, problem or "")
        self._link = link

    def _run(self) -> None:
        try:
            while not self._stop.is_set() and self._connect():
                self._read_until_lost()
        except SourceEnded as end:
            self._set(Link.ENDED, end)
        except SourceUnavailable as problem:
            self._set(Link.UNAVAILABLE, problem)
        except Exception as error:
            log.exception("source %s failed", self.source.info.key)
            self._reason, self._detail = "ERROR", f"{type(error).__name__}: {error}"
            self._link = Link.FAILED
        finally:
            self._waiting = False
            if self._link not in FINAL:
                self._set(Link.IDLE)

    def _connect(self) -> bool:
        pause = self._backoff[0]
        while not self._stop.is_set():
            try:
                self.source.open()
            except (SourceLost, OSError) as problem:
                self.source.close()
                self._attempts += 1
                if not isinstance(problem, SourceLost):
                    problem = SourceLost("IO", f"{type(problem).__name__}: {problem}")
                self._set(Link.RECONNECTING if self._losses else Link.CONNECTING, problem)
                self._stop.wait(pause)
                pause = min(pause * 2, self._backoff[1])
            except BaseException:
                self.source.close()
                raise
            else:
                self._attempts = 0
                self._set(Link.CONNECTED)
                return True
        return False

    def _read_until_lost(self) -> None:
        info, last = self.source.info, time.perf_counter()
        try:
            while not self._stop.wait(self._tick):
                now = time.perf_counter()
                elapsed, last = (now - last) * 1000, now
                self._waiting = info.can_wait and self.queue.full
                if self._paused or self._waiting:
                    continue
                batch = self.source.read(elapsed)
                stamp = time.time_ns() // 1000
                for e in batch.events:
                    if e.origin != info.origin or e.source != info.key:
                        raise ValueError(f"event {e.no} claims {e.origin}/{e.source}, the source is {info.origin}/{info.key}")
                    e.utc_us = e.utc_us or stamp
                if any(f.origin != info.origin for f in batch.frames):
                    raise ValueError(f"a spectrum does not have the origin {info.origin}")
                self.queue.put(batch)
                self._read_ms = max(self._read_ms * 0.98, (time.perf_counter() - now) * 1000)
        except (SourceLost, OSError) as problem:
            self._losses += 1
            if not isinstance(problem, SourceLost):
                problem = SourceLost("IO", f"{type(problem).__name__}: {problem}")
            self._set(Link.RECONNECTING, problem)
        finally:
            self.source.close()
