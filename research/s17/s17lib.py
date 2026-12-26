"""Helpers of the S17 review. They use only public entry points of the application and never change it."""

from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _part in ("apps/desktop", "apps/rf", "decoder"):
    if str(ROOT / _part) not in sys.path:
        sys.path.append(str(ROOT / _part))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

HEADER = "index,sample,fixture"


def fixtures() -> list:
    from railproto.fixtures import load_file

    return [f for p in sorted((ROOT / "decoder/fixtures").glob("*.json")) for f in load_file(p)]


def records() -> list:
    from railproto.records import timeline

    return list(timeline(fixtures()))


def rows(recs: list, samples, start: int = 0) -> str:
    """Schedule lines for these sample numbers, with consecutive indices from ``start``."""
    return "".join(f"{start + i},{n},{recs[n].fixture_id}\n" for i, n in enumerate(samples))


def percentiles(values) -> dict:
    """Nearest-rank percentiles, so each number is a value that was really measured."""
    v = sorted(values)
    if not v:
        return {"n": 0}
    rank = lambda p: v[min(len(v) - 1, max(0, -(-len(v) * p // 100) - 1))]  # noqa: E731
    return {"n": len(v), "mean": sum(v) / len(v), "p50": rank(50), "p95": rank(95), "p99": rank(99), "max": v[-1]}


def rounded(x, digits: int = 4):
    if isinstance(x, float):
        return round(x, digits)
    if isinstance(x, dict):
        return {k: rounded(v, digits) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [rounded(v, digits) for v in x]
    return x


def rss_mb() -> float:
    import psutil

    return psutil.Process().memory_info().rss / 1e6


def environment() -> dict:
    from importlib.metadata import version

    from gsmr_analyzer import __version__

    commit = subprocess.run(["git", "log", "-1", "--format=%H", "--", "apps", "decoder"], cwd=ROOT, capture_output=True, text=True)
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")),
               platform.processor()) if Path("/proc/cpuinfo").exists() else platform.processor()  # fmt: skip
    return {"application": __version__, "last_commit_of_production_code": commit.stdout.strip(), "python": platform.python_version(), "system": platform.platform(),
            "processor": cpu, "logical_processors": os.cpu_count(), "qt_platform": os.environ["QT_QPA_PLATFORM"],
            "packages": {n: version(n) for n in ("PySide6-Essentials", "numpy", "pyqtgraph")}, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}  # fmt: skip


def write_result(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rounded(data), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(rounded(data), indent=1, ensure_ascii=False))


class Pulse:
    """A 5 ms timer in the main thread. The gap between two ticks is the time the window could not react."""

    def __init__(self):
        from PySide6.QtCore import Qt, QTimer

        self.gaps: list[float] = []
        self.last = time.perf_counter()
        self.timer = QTimer(interval=5)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self._tick)
        self.timer.start()

    def _tick(self):
        now = time.perf_counter()
        self.gaps.append((now - self.last) * 1000)
        self.last = now

    def clear(self):
        self.gaps, self.last = [], time.perf_counter()


def spin(app, until=None, limit: float = 10.0) -> bool:
    """Run the event loop until the condition holds or the limit is over."""
    end = time.perf_counter() + limit
    while time.perf_counter() < end:
        app.processEvents()
        if until and until():
            return True
        time.sleep(0.0005)
    return not until


def attach(run, path, monkeypatch=None) -> None:
    """Choose a schedule file as the user would, without the file dialog."""
    from PySide6.QtWidgets import QFileDialog

    answer = staticmethod(lambda *a, **k: (str(path), ""))
    if monkeypatch:
        monkeypatch.setattr(QFileDialog, "getOpenFileName", answer)
    else:
        QFileDialog.getOpenFileName = answer
    run.attach()


def pump(run, ticks: int = 100_000) -> None:
    """Do what the timer does, without waiting. Stops where the application itself would stop."""
    run.timer.stop()
    for _ in range(ticks):
        if run.finished:
            return
        before = len(run.rows)
        run.advance()
        run.timer.stop()
        if run.status == "waiting" and len(run.rows) == before:
            size = run.source.path.stat().st_size if run.source.path.exists() else -1
            if run.source.offset >= size or not run.source.path.read_bytes()[run.source.offset :].count(b"\n"):
                return
