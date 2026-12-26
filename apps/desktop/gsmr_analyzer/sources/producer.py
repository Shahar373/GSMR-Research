"""A test producer for LAB LIVE. It writes demo frames into the feed at the pace of the clock.

It runs on its own thread or, with ``--lab-producer``, as its own process, and talks to the reading side only through the
file. The frames come from the demo engine; the header says so.
"""

from __future__ import annotations

import logging
import threading
import time
import uuid
from pathlib import Path

from ..core.engine import Simulation
from ..core.scenarios import SCENARIOS
from .lab import LabFeedWriter

log = logging.getLogger(__name__)
PRODUCER = "GSMR Analyzer built-in test producer"
AUTHORISATION = "Self-generated fictional DEMO-TLV frames"


def produce(path: Path, stop: threading.Event, seconds: float = 3600.0, scenario: str = "MIXED_UL_DL") -> int:
    """Write until ``stop`` is set or the time is over. Returns the number of events."""
    sim, count = Simulation(SCENARIOS[scenario]), 0
    feed = LabFeedWriter(path, PRODUCER, AUTHORISATION, uuid.uuid4().hex[:12])
    begin = beat = time.monotonic()
    try:
        while not stop.wait(0.05) and time.monotonic() - begin < seconds:
            for event in sim.advance_to((time.monotonic() - begin) * 1000):
                if event.status != "LOST":  # a lost frame never reaches a feed
                    feed.send(event.raw)
                    count += 1
            if time.monotonic() - beat > 0.5:
                beat = time.monotonic()
                feed.heartbeat()
        feed.end()
    finally:
        feed.close()
    return count


class TestProducer:
    __test__ = False  # not a test case

    def __init__(self, path: Path):
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, args=(path,), name="lab-test-producer", daemon=True)
        self._thread.start()

    def _run(self, path: Path) -> None:
        try:
            produce(path, self._stop)
        except OSError:
            log.exception("test producer failed")

    @property
    def running(self) -> bool:
        return self._thread.is_alive()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(2.0)
