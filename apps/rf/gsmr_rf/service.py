"""Runs an engine behind a pipe. Normally in its own process, so that neither the window nor the vendor's library can stop
the other: a slow window does not delay the driver's callback, and a crash in the library does not close the window."""

from __future__ import annotations

import contextlib
import logging
import signal
import sys
import threading
import time
from logging.handlers import RotatingFileHandler

from .engine import Engine

HEARTBEAT_S = 1.0
log = logging.getLogger(__name__)


class Heartbeat:
    """Sent by the control thread, so its absence shows that a call into the library hangs."""


def _send(connection, engine: Engine, halt: threading.Event) -> None:
    """Only this thread writes. If the application does not read, it waits here and the outbox keeps only the newest data."""
    try:
        while not halt.is_set():
            if engine.outbox.ready.wait(0.2):
                connection.send(engine.outbox.take())
    except (OSError, ValueError):
        pass  # the application is gone; the control thread notices it too


def serve(connection, options: dict) -> None:
    engine = Engine(options.get("library"), options.get("allow_untested_api", False))
    halt = threading.Event()
    sender = threading.Thread(target=_send, args=(connection, engine, halt), name="rf-sender", daemon=True)
    sender.start()
    beat = 0.0
    try:
        while True:
            busy = connection.poll(0.02)
            while busy:
                name, arguments = connection.recv()
                if name == "shutdown":
                    return
                engine.handle(name, *arguments)
                busy = connection.poll(0)
            engine.tick()
            if (now := time.perf_counter()) - beat > HEARTBEAT_S:
                beat = now
                engine.outbox.latest(Heartbeat())
    except (EOFError, OSError):
        log.warning("the application is gone; the device is released")
    finally:
        engine.close()
        halt.set()
        sender.join(1)
        with contextlib.suppress(OSError):
            connection.close()


def main(connection, options: dict) -> None:
    """Entry of the engine process."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)  # Ctrl+C in a console is for the application, which then stops the engine
    if options.get("log"):
        handler = RotatingFileHandler(options["log"], maxBytes=1_000_000, backupCount=2, encoding="utf-8", delay=True)
        logging.basicConfig(level=logging.INFO, handlers=[handler], format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    from .sysmon import raise_priority

    raise_priority()
    sys.setswitchinterval(0.0005)  # the callback waits at most this long for the interpreter while the analysis computes
    try:
        serve(connection, options)
    except Exception:
        log.exception("the engine stopped with an error")
        raise
