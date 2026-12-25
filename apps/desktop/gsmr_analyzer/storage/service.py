"""Runs all database work on one background thread and returns results to the Qt main thread."""

from __future__ import annotations

import logging
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal

from .store import Store

log = logging.getLogger(__name__)


class StorageService(QObject):
    failed = Signal(str)
    pending_changed = Signal(int)
    _done = Signal(object, object, object, object)  # then, on_error, result, error

    def __init__(self, path: Path | str, parent: QObject | None = None):
        super().__init__(parent)
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="storage")
        self._store: Store | None = None
        self._pending = 0
        self._closed = False
        self._done.connect(self._deliver, Qt.ConnectionType.QueuedConnection)
        self._path = path

    def open(self, then: Callable[[Store], None], on_error: Callable[[Exception], None]) -> None:
        def work():
            self._store = Store(self._path)
            return self._store.set_aside, self._store.recovered

        self._submit(work, then, on_error)

    def run(self, work: Callable[[Store], object], then: Callable | None = None, on_error: Callable | None = None) -> None:
        """Call ``work(store)`` in the background, then ``then(result)`` in the main thread."""

        def job():
            if self._store is None:
                raise RuntimeError("the experiment history is not available")
            return work(self._store)

        self._submit(job, then, on_error)

    def compute(self, work: Callable[[], object], then: Callable, on_error: Callable | None = None) -> None:
        """Background work that does not need the database, in the same queue."""
        self._submit(work, then, on_error)

    @property
    def pending(self) -> int:
        return self._pending

    def _submit(self, job, then, on_error) -> None:
        if self._closed:
            return
        self._pending += 1
        self.pending_changed.emit(self._pending)

        def finished(future: Future):
            error = future.exception()
            self._done.emit(then, on_error, None if error else future.result(), error)

        self._pool.submit(job).add_done_callback(finished)

    def _deliver(self, then, on_error, result, error) -> None:
        self._pending -= 1
        self.pending_changed.emit(self._pending)
        if error is not None:
            log.error("background work failed", exc_info=error)
            (on_error or (lambda e: self.failed.emit(f"{type(e).__name__}: {e}")))(error)
        elif then is not None:
            then(result)

    def close(self) -> None:
        """Finish queued writes, then close the file. Blocks; call at shutdown only."""
        if self._closed:
            return
        self._closed = True

        def work():
            if self._store is not None:
                self._store.close()

        self._pool.submit(work).result()
        self._pool.shutdown()
