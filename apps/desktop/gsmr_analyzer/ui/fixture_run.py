"""Paced, local fixture playback. The display clock is independent of RF."""
import csv
import io
import hashlib
import json
import time
from collections import Counter
from datetime import datetime, timezone

from PySide6.QtCore import Qt, QTimer, QSaveFile, QIODevice
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel,
                               QMessageBox, QPushButton, QTreeWidget, QTreeWidgetItem,
                               QVBoxLayout, QWidget)
from .lang import tr
from .schedule import RecordedRun, Schedule, content_id


def rf_snapshot(window, now):
    """Latest aggregate level only. No attribution of a fixture to a signal."""
    if window is None:
        return {}
    frame = window.panel.frame
    if frame is None or window.session.status.state != "STREAMING":
        return {}
    m = frame.meta
    age = now - m.time_utc
    if not 0 <= age <= 1 or m.source != window.session.status.source:
        return {}
    return dict(rf_source=str(m.source), rf_age_ms=round(age*1000, 2),
                band_dbfs=round(frame.measurements.total_power_db, 2),
                rf_incomplete=m.incomplete, rf_clipping=m.clipping, rf_overload=m.overload,
                rf_sequence=getattr(m, "sequence", ""), rf_center_hz=getattr(m, "center_hz", ""),
                rf_sample_rate=getattr(m, "sample_rate", ""))


class FixtureRun(QWidget):
    columns = ("index", "sample", "scheduled_ms", "host_utc", "direction", "fixture", "origin", "verdict",
               "decode_ms", "rf_source", "rf_age_ms", "band_dbfs", "rf_incomplete", "rf_clipping", "rf_overload", "comparison",
               "rf_sequence", "rf_center_hz", "rf_sample_rate", "content_id", "field_digest")

    def __init__(self, inspector, windows):
        super().__init__()
        from railproto.records import timeline
        self.viewer = inspector
        self.windows = windows
        self.records = list(timeline(inspector.samples))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.play = QPushButton()
        self.play.clicked.connect(self.toggle)
        self.step = QPushButton()
        self.step.clicked.connect(self.advance)
        self.clear = QPushButton()
        self.clear.clicked.connect(self.reset)
        self.feed = QPushButton("CSV → ETCS")
        self.feed.clicked.connect(self.attach)
        self.recorded = QPushButton()
        self.recorded.clicked.connect(lambda: self.attach(True))
        self.export = QPushButton("CSV")
        self.export.clicked.connect(self.save)
        self.rate = QComboBox()
        for rate in (1, 2, 5, 10):
            self.rate.addItem(f"{rate}×", 1000 // rate)
        self.rate.currentIndexChanged.connect(lambda: self.timer.setInterval(self.rate.currentData()))
        self.timer.setInterval(1000)
        self.kind = QComboBox()
        self.kind.addItems(["RADIO", "BALISE", "LOOP", "ALL"])
        self.kind.currentIndexChanged.connect(self.reset)
        self.stats = QLabel()
        self.rf = QPushButton()
        self.results = QPushButton()
        self.metrics = QLabel()
        self.note = QLabel()
        self.note.setTextFormat(Qt.PlainText)
        self.note.setWordWrap(True)
        controls = QHBoxLayout()
        for w in (self.kind, self.rate, self.play, self.step, self.clear, self.feed, self.recorded, self.export, self.stats):
            controls.addWidget(w)
        controls.addStretch()
        self.events = QTreeWidget()
        self.events.setRootIsDecorated(False)
        self.events.setUniformRowHeights(True)
        self.events.setHeaderLabels(["t (lab)", "Dir", "Fixture", "Verdict", "Parse ms", "RF source", "Band dBFS", "Age ms", "Replay"])
        for i, width in enumerate((74, 48, 280, 118, 88, 108, 96, 80)):
            self.events.setColumnWidth(i, width)
        self.events.currentItemChanged.connect(self.seek)
        self.events.setMinimumHeight(85)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(controls)
        tools = QHBoxLayout()
        for widget in (self.rf, self.results, self.metrics):
            tools.addWidget(widget)
        tools.addStretch()
        layout.addLayout(tools)
        layout.addWidget(self.note)
        layout.addWidget(self.events)
        tr.changed.connect(self.refresh)
        self.reset()

    def pause(self):
        if self.timer.isActive() and isinstance(self.source, RecordedRun):
            self.remaining = max(1, self.timer.remainingTime())
        self.timer.stop()
        self.refresh()

    def attach(self, timed=False):
        self.pause()
        path, _ = QFileDialog.getOpenFileName(self, "Fixture schedule", "", "CSV (*.csv)")
        if path:
            try:
                source = (RecordedRun if timed else Schedule)(path, self.records)
            except (OSError, ValueError, csv.Error, OverflowError) as exc:
                QMessageBox.warning(self, "CSV", ("שגיאת קובץ · " if tr.rtl else "") + str(exc))
                return
            if len(self.rows) > self.saved_count:
                answer = QMessageBox.question(self, "CSV",
                    "להחליף תוצאות שלא נשמרו?" if tr.rtl else "Replace unsaved results?",
                    QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Cancel)
                if answer != QMessageBox.Discard:
                    return
            self.reset()
            self.source = source
            if timed:
                self.rate.setEnabled(False)
                self.remaining = source.delay()
            self.kind.setEnabled(False)
            self.toggle()

    def reset(self):
        self.timer.stop()
        self.source = None
        self.rate.setEnabled(True)
        self.timer.setInterval(self.rate.currentData())
        self.finished = False
        self.status = "ready"
        self.quality = Counter()
        self.kind.setEnabled(True)
        self.events.setUpdatesEnabled(False)
        self.events.blockSignals(True)
        try:
            self.events.setCurrentItem(None)
            self.events.clear()
        finally:
            self.events.blockSignals(False)
            self.events.setUpdatesEnabled(True)
        self.saved_count = 0
        self.rows = []
        self.counts = Counter()
        self.queue = [r for r in self.records if self.kind.currentText() in ("ALL", r.container)]
        self.refresh()

    def refresh(self):
        active = self.timer.isActive()
        done = self.finished if self.source else len(self.rows) >= len(self.queue)
        self.step.setEnabled(not active and not done)
        self.play.setEnabled(not done)
        self.export.setEnabled(bool(self.rows))
        self.play.setText(("השהיה" if tr.rtl else "Pause") if active else ("הרצה" if tr.rtl else "Play"))
        self.step.setText("צעד" if tr.rtl else "Step")
        self.clear.setText("איפוס" if tr.rtl else "Reset")
        self.stats.setText(f"{len(self.rows)}/{len(self.queue)}   " +
                           "   ".join(f"{k} {v}" for k, v in sorted(self.counts.items())))
        self.note.setText("הרצת דוגמאות בלבד. הכיוון והזמן שייכים לתרחיש. עוצמת RF מוצגת בנפרד לפי שעון המחשב."
                          if tr.rtl else "Fixture replay • time and direction belong to the scenario. RF is an independent host-time snapshot.")

        if self.source:
            self.stats.setText(f"CSV · {len(self.rows)}" + (" · END" if done else ""))
            self.note.setText(("בחירת דוגמאות מקובץ. מדידת הרדיו נפרדת." if tr.rtl else
                               "CSV selects bundled examples. RF is independent.") + " " + self.source.path.name)

        self.recorded.setText("תזמון מקורי" if tr.rtl else "Recorded timing")
        if isinstance(self.source, RecordedRun):
            self.note.setText(("מרווחי זמן מקוריים · מדידות חדשות · " if tr.rtl else
                               "Recorded intervals · fresh measurements · ") + self.source.path.name)
        if getattr(self.source, "partial", False):
            self.note.setText(self.note.text() + (" · שורה חלקית" if tr.rtl else " · the last row has no line end yet"))
        self.events.setHeaderLabels(["זמן", "כיוון", "דוגמה", "החלטה", "משך (ms)", "מקור RF", "עוצמה", "גיל (ms)", "השוואה"]
                                    if tr.rtl else ["t (lab)", "Dir", "Fixture", "Verdict", "Parse ms", "RF source", "Band dBFS", "Age ms", "Replay"])
        self.rf.setText("מדידות RF" if tr.rtl else "RF measurements")
        self.results.setText("ניסויים" if tr.rtl else "Experiments")
        labels = {"ready": "מוכן", "waiting": "ממתין", "error": "שגיאה", "done": "הסתיים",
                  "running": "פעיל", "paused": "מושהה"}
        state = self.status
        if state != "error":
            if done:
                state = "done"
            elif active:
                state = "waiting" if state == "waiting" else "running"
            else:
                state = "paused" if self.rows or self.source else "ready"
        q = self.quality
        summary = (f"מדידות RF {q['rf']} · אזהרות {q['flag']} · נבדקו {q['checked']} · שינויים {q['changed']}"
                   if tr.rtl else f"RF samples {q['rf']} · flagged {q['flag']} · compared {q['checked']} · changed {q['changed']}")
        self.metrics.setText((labels[state] if tr.rtl else state.upper()) + "   " + summary)
        if self.source and state == "error":
            self.stats.setText(f"CSV · {len(self.rows)} · ERROR")

    def toggle(self):
        if self.timer.isActive():
            self.pause()
        elif isinstance(self.source, RecordedRun):
            self.deadline = time.monotonic() + self.remaining / 1000
            self.timer.start(self.remaining)
        else:
            self.timer.start()
        self.refresh()

    def seek(self, item, previous=None):
        if item is not None:
            self.pause()
            self.viewer.combo.setCurrentIndex(item.data(0, Qt.UserRole))
            self.refresh()

    def advance(self):
        i = len(self.rows)
        if self.source:
            try:
                r = self.source.poll()
            except (StopIteration, OSError, ValueError, csv.Error) as exc:
                self.status = "done" if isinstance(exc, StopIteration) else "error"
                self.finished = True
                self.timer.stop()
                self.refresh()
                if not isinstance(exc, StopIteration):
                    QMessageBox.warning(self, "CSV", ("שגיאת קובץ · " if tr.rtl else "") + str(exc))
                return
            if r is None:
                self.status = "waiting"
                self.refresh()
                return
        else:
            if i >= len(self.queue):
                return
            r = self.queue[i]
        now = time.time()
        snapshot = rf_snapshot(self.windows.get("rf"), now)
        start = time.perf_counter_ns()
        result = r.decoded()
        elapsed = round((time.perf_counter_ns()-start)/1e6, 4)
        scheduled = i * 1000
        if isinstance(self.source, RecordedRun):
            scheduled = (self.rows[-1]["scheduled_ms"] if i else 0) + self.source.events[i][2]
        row = dict(index=i, sample=r.no, scheduled_ms=scheduled, host_utc=datetime.fromtimestamp(now, timezone.utc).isoformat(timespec="microseconds"),
                   direction=r.direction if r.container == "RADIO" else "—", fixture=r.fixture_id,
                   origin=r.origin, verdict=str(result.verdict), decode_ms=elapsed, **snapshot)
        self.status = "running"
        expected = self.source.expected if self.source else None
        row["comparison"] = ("MATCH" if expected == row["verdict"] else "CHANGED") if expected else ""
        row["content_id"] = content_id(r)
        fields = json.dumps([f.to_dict() for f in result.leaves()], sort_keys=True, ensure_ascii=False)
        row["field_digest"] = hashlib.sha256(fields.encode()).hexdigest()
        if expected and self.source.fingerprint and self.source.fingerprint != row["field_digest"]:
            row["comparison"] = "CHANGED"
        self.quality["checked"] += int(bool(expected))
        self.quality["changed"] += int(row["comparison"] == "CHANGED")
        self.quality["rf"] += int(bool(snapshot))
        self.quality["flag"] += int(any(snapshot.get(k) for k in ("rf_incomplete", "rf_clipping", "rf_overload")))
        self.rows.append(row)
        self.counts[row["verdict"]] += 1
        item = QTreeWidgetItem([f"{scheduled/1000:g} s", row["direction"], r.fixture_id, row["verdict"], str(elapsed),
                                *[str(row.get(k, "—")) for k in ("rf_source", "band_dbfs", "rf_age_ms", "comparison")]])
        item.setData(0, Qt.UserRole, r.no)
        item.setToolTip(2, row["host_utc"]+" • "+r.origin)
        self.events.addTopLevelItem(item)
        self.events.blockSignals(True)
        self.events.setCurrentItem(item)
        self.events.blockSignals(False)
        self.events.scrollToBottom()
        self.viewer.combo.setCurrentIndex(r.no)
        if isinstance(self.source, RecordedRun) and not self.source.last:
            self.remaining = self.source.delay()
            if self.timer.isActive():
                self.deadline += self.source.events[i+1][2] / 1000
                self.timer.start(max(1, round((self.deadline - time.monotonic()) * 1000)))
        if self.source and self.source.last:
            self.finished = True
            self.timer.stop()
        if not self.source and len(self.rows) == len(self.queue):
            self.timer.stop()
        self.refresh()

    def save(self):
        self.pause()
        self.refresh()
        path, _ = QFileDialog.getSaveFileName(self, "CSV", "fixture-run.csv", "CSV (*.csv)")
        if path:
            try:
                from pathlib import Path
                if self.source and Path(path).exists() and self.source.path.samefile(path):
                    raise ValueError("Choose a different output file")
                with io.StringIO(newline="") as f:
                    complete = self.finished if self.source else len(self.rows) == len(self.queue)
                    state = "error" if self.status == "error" else "complete" if complete else "partial"
                    writer = csv.DictWriter(f, fieldnames=self.columns + ("run_state", "last"))
                    writer.writeheader()
                    writer.writerows(dict(row, run_state=state, last=int(i == len(self.rows)-1)) for i, row in enumerate(self.rows))
                    payload = f.getvalue().encode("utf-8-sig")
                target = QSaveFile(path)
                if not target.open(QIODevice.OpenModeFlag.WriteOnly):
                    raise OSError(target.errorString())
                if target.write(payload) != len(payload) or not target.commit():
                    raise OSError(target.errorString())
                self.saved_count = len(self.rows)

            except (OSError, ValueError, csv.Error, OverflowError) as exc:
                QMessageBox.warning(self, "CSV", ("שגיאת קובץ · " if tr.rtl else "") + str(exc))
