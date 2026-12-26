"""A scripted tour through the running application.

It checks the main functions, takes real screenshots and writes ``report.json``. The packaged application contains it, so
a build can be checked on a computer without Python.
"""

from __future__ import annotations

import json
import platform
import sys
import time
import traceback
from pathlib import Path

from PySide6.QtCore import QSize, Qt, qVersion
from PySide6.QtWidgets import QApplication

from . import __version__
from .core.engine import Simulation
from .core.scenarios import SCENARIOS
from .sources.base import Link, Mode, Origin
from .ui.dialogs import SettingsDialog
from .ui.lang import tr


class Tour:
    def __init__(self, window, folder: Path, size: QSize):
        self.w, self.s, self.folder, self.size = window, window.session, folder, size
        self.steps: list[dict] = []

    def wait(self, seconds: float = 0.05, until=None, limit: float = 30.0) -> None:
        end = time.perf_counter() + (limit if until else seconds)
        while time.perf_counter() < end:
            QApplication.processEvents()
            if until and until():
                return
            time.sleep(0.004)
        if until:
            raise TimeoutError("a step did not finish")

    def picture(self, name: str, widget=None) -> None:
        self.wait(0.35)
        target = widget or self.w
        if not target.grab().save(str(self.folder / f"{name}.png")):
            raise OSError(f"cannot write {name}.png")

    def step(self, name: str, action) -> None:
        begin = time.perf_counter()
        try:
            action()
            result = {"name": name, "ok": True}
        except Exception:
            result = {"name": name, "ok": False, "error": traceback.format_exc()}
        self.steps.append({**result, "seconds": round(time.perf_counter() - begin, 2)})

    # ---- steps
    def dashboard(self):
        self.wait(until=lambda: self.w.history_ready)
        self.w.set_language("en")
        self.w.choose("MIXED_UL_DL")
        self.s.set_speed(10.0)
        self.w.start()
        self.wait(until=lambda: len(self.s.events) > 700)
        assert self.s.frame is not None and self.w.waterfall.times, "no spectrum pictures"
        self.pick("CELL_CHANGE_ORDER")
        self.w.events.buttons["scroll"].setChecked(True)
        self.picture("01-dashboard-english")

    def pick(self, msg: str, status: str = "OK"):
        self.wait(until=lambda: any(e.msg == msg and e.status == status for e in self.s.events))
        event = next(e for e in reversed(self.s.events) if e.msg == msg and e.status == status)
        self.w.show_event(event.no)
        self.wait()
        assert self.s.current is event and self.w.selection.event is event
        return event

    def filters(self):
        self.s.pause()
        panel = self.w.events
        panel.search.setText("SIM-TRAIN-03")
        self.wait(0.4)
        self.wait(until=lambda: not panel.model.busy)
        rows = panel.model.rows
        assert rows and len(rows) < len(self.s.events), "the filter had no effect"
        panel.search.clear()
        self.wait(0.4)
        self.wait(until=lambda: not panel.model.busy)
        assert len(panel.model.rows) == len(self.s.events)

    def inspector(self):
        self.pick("ROLE_REGISTER")
        dock = self.w.docks["inspector"]
        self.w.inspector.set_mode("simple")
        self.picture("02-inspector-simple", dock)
        self.w.inspector.set_mode("advanced")
        self.picture("03-inspector-advanced", dock)
        self.w.inspector.set_mode("expert")
        field = next(f for f in self.w.selection.decoded.walk() if f.key == "role")
        self.w.selection.set_field(field)
        self.picture("04-inspector-expert")
        self.w.selection.set_bytes(field.offset + 3, field.offset + 3)
        assert self.w.selection.field is not field and field.offset <= self.w.selection.field.offset, "bytes do not select a field"

    def statistics(self):
        self.w.docks["statistics"].raise_()
        self.w.resizeDocks([self.w.docks["statistics"]], [260], Qt.Orientation.Vertical)
        self.picture("05-statistics")

    def record_and_replay(self):
        self.s.stop()
        self.w.choose("COVERAGE_LOSS")
        self.s.set_speed(10.0)
        self.w.record()
        self.wait(until=lambda: self.s.stats.last_ms > 60_000)
        self.w.record()
        self.wait(until=lambda: not self.w.storage.pending)
        self.s.stop()
        live = [(e.no, e.raw) for e in self.s.events]
        window = self.w.show_history()
        self.wait(until=lambda: len(window.rows) == 1)
        window.table.selectRow(0)
        self.picture("06-history", window)
        window.open()
        self.wait(until=lambda: self.s.mode == "REPLAY")
        stored = [(e.no, e.raw) for e in self.s.events]
        assert stored and stored == live[: len(stored)], "the stored experiment differs from the live one"
        again = Simulation(SCENARIOS["COVERAGE_LOSS"]).generate(len(stored))
        assert [e.raw for e in again] == [raw for _, raw in stored], "the scenario is not reproducible"
        self.w.docks["timeline"].raise_()
        self.w.inspector.set_mode("simple")
        self.s.seek(9_000)
        self.s.set_speed(2.0)
        self.w.start()
        self.wait(until=lambda: self.s.t_ms > 14_500)
        self.s.pause()
        self.picture("07-replay")

    def compare(self):
        for name in ("Weak signal A", "Weak signal B"):
            self.s.leave_replay()
            self.w.choose("WEAK_SIGNAL")
            if name.endswith("B"):
                self.s.seed += 1
            self.s.set_speed(10.0)
            self.w.start()
            self.wait(until=lambda: self.s.stats.last_ms > 40_000)
            self.s.stop()
            self.s.save(name)
            self.wait(until=lambda: not self.w.storage.pending)
        history = self.w.show_history()
        self.wait(until=lambda: len(history.rows) == 3)
        from .ui.history import CompareWindow

        view = CompareWindow(history, self.w.storage, history.rows, [r["id"] for r in history.rows[:2]])
        view.show()
        self.wait(until=lambda: view.result is not None)
        assert not view.result.identical
        self.picture("08-compare", view)
        view.close()
        history.close()

    def lab_live(self):
        """The feed is missing at first, then a producer appears, then it ends. Nothing else may appear in between."""
        w, s = self.w, self.s
        w.set_mode(Mode.LAB_LIVE)
        w.default_layout()
        w.start()
        self.wait(until=lambda: s.status.reason == "LAB_MISSING")
        self.wait(0.5)
        assert not s.events and not w.waterfall.times and w.notice.isVisible(), "data without a source"
        w.notice.toggle_producer()
        self.wait(until=lambda: len(s.events) > 60)
        assert {e.origin for e in s.events} == {Origin.LAB_GENERATED} and s.status.link == Link.CONNECTED
        s.select(s.events[-20])
        w.docks["scenario"].raise_()
        self.picture("14-lab-live")
        w.notice.toggle_producer()
        self.wait(until=lambda: s.state == "STOPPED")
        assert s.status.link == Link.ENDED and not s.status.counters.dropped

    def live_rf(self):
        w, s = self.w, self.s
        w.set_mode(Mode.LIVE_RF)
        w.start()
        self.wait(until=lambda: s.status.link == Link.UNAVAILABLE)
        self.wait(0.5)
        assert not s.events and w.spectrum.last is None and not w.waterfall.times, "data without a device"
        self.picture("15-live-rf")

    def laboratory(self):
        engines = self.w.open_lab("engines")
        assert "ACCEPTED" in engines.summary.text()
        for i in range(engines.choice.count()):
            engines.choice.setCurrentIndex(i)
            assert engines.tree.topLevelItemCount() >= 2
        engines.close()
        self.wait()
        panel = self.w.open_lab("etcs")
        panel.run.advance()
        assert panel.run.rows[0]["fixture"] == panel.samples[panel.combo.currentIndex()].id
        assert panel.items and panel.bits.toPlainText()
        self.picture("18-etcs", panel)
        panel.close()
        self.wait()
        s2 = self.w.open_lab("s2")
        assert len(s2.charts) == 40 and len(s2.experiments) == 10 and not s2.original.isNull()
        self.picture("20-s2", s2)
        s2.close()
        self.wait()
        rf = self.w.open_lab("rf")
        self.wait()
        assert rf.isVisible()
        self.picture("19-rf", rf)
        rf.close()
        self.wait()

    def hebrew(self):
        self.w.set_language("he")
        self.w.choose("VALIDATION_ERRORS")
        self.w.default_layout()
        self.s.set_speed(10.0)
        self.w.start()
        self.wait(until=lambda: len(self.s.events) > 400)
        self.pick("LEVEL_REPORT", "ERROR")
        assert self.w.isRightToLeft()
        self.w.inspector.set_mode("simple")
        self.picture("09-dashboard-hebrew")
        self.w.inspector.set_mode("advanced")
        self.picture("10-inspector-hebrew", self.w.docks["inspector"])
        self.settings("12-settings-hebrew")
        self.w.set_language("en")
        self.settings("11-settings-english")
        assert not self.w.isRightToLeft()

    def settings(self, name: str):
        dialog = SettingsDialog(self.w, self.w.config, r"C:\Users\demo\AppData\Local\GSMRAnalyzer")
        dialog.show()
        self.picture(name, dialog)
        dialog.close()

    def layouts(self):
        w = self.w
        w.default_layout()
        state = w.layout_state()
        w.docks["spectrum"].setFloating(True)
        w.docks["channels"].hide()
        self.wait()
        assert w.restore_layout(state) and not w.docks["spectrum"].isFloating() and w.docks["channels"].isVisible()

    def small_window(self):
        self.w.resize(1366, 728)  # a 1366x768 display without the taskbar
        self.w.default_layout()
        self.picture("13-dashboard-1366x728")
        self.w.resize(self.size)


def run(window, folder: Path) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    size = QSize(1600, 900)
    window.showNormal()
    window.resize(size)
    window.default_layout()
    tour = Tour(window, folder, size)
    tour.wait(0.3)
    for name in ("dashboard", "filters", "inspector", "statistics", "record_and_replay", "compare", "lab_live", "live_rf",
                 "hebrew", "layouts", "small_window", "laboratory"):
        tour.step(name, getattr(tour, name))
    screen = window.screen()
    report = {
        "application": __version__, "ok": all(s["ok"] for s in tour.steps), "steps": tour.steps, "platform": platform.platform(),
        "machine": platform.machine(), "python": platform.python_version(), "qt": qVersion(),
        "qt_platform": QApplication.platformName(), "packaged": bool(getattr(sys, "frozen", False)),
        "device_pixel_ratio": window.devicePixelRatio(), "screen": [screen.size().width(), screen.size().height()],
        "language_at_end": tr.code,
    }  # fmt: skip
    (folder / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    return 0 if report["ok"] else 1
