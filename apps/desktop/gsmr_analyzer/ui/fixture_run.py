"""Paced, local fixture playback. The display clock is independent of RF."""
import csv
import time
from collections import Counter
from datetime import datetime, timezone

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel,
                               QMessageBox, QPushButton, QTreeWidget, QTreeWidgetItem,
                               QVBoxLayout, QWidget)
from .lang import tr
from .schedule import Schedule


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
                rf_incomplete=m.incomplete, rf_clipping=m.clipping, rf_overload=m.overload)


class FixtureRun(QWidget):
    columns = ("index", "sample", "scheduled_ms", "host_utc", "direction", "fixture", "origin", "verdict",
               "decode_ms", "rf_source", "rf_age_ms", "band_dbfs", "rf_incomplete", "rf_clipping", "rf_overload")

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
        self.note = QLabel()
        self.note.setWordWrap(True)
        controls = QHBoxLayout()
        for w in (self.kind, self.rate, self.play, self.step, self.clear, self.feed, self.export, self.stats):
            controls.addWidget(w)
        controls.addStretch()
        self.events = QTreeWidget()
        self.events.setRootIsDecorated(False)
        self.events.setHeaderLabels(["t (lab)", "Dir", "Fixture", "Verdict", "Parse ms", "RF source", "Band dBFS", "Age ms"])
        for i, width in enumerate((74, 48, 280, 118, 88, 108, 96, 80)):
            self.events.setColumnWidth(i, width)
        self.events.currentItemChanged.connect(self.seek)
        self.events.setMinimumHeight(85)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(controls)
        layout.addWidget(self.note)
        layout.addWidget(self.events)
        tr.changed.connect(self.refresh)
        self.reset()

    def attach(self):
        path, _ = QFileDialog.getOpenFileName(self, "Fixture schedule", "", "CSV (*.csv)")
        if path:
            try:
                source = Schedule(path, self.records)
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, "CSV", str(exc))
                return
            self.reset()
            self.source = source
            self.kind.setEnabled(False)
            self.toggle()

    def reset(self):
        self.timer.stop()
        self.source = None
        self.finished = False
        self.kind.setEnabled(True)
        self.events.clear()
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

    def toggle(self):
        if self.timer.isActive():
            self.timer.stop()
        else:
            self.timer.start()
        self.refresh()

    def seek(self, item, previous=None):
        if item is not None:
            self.timer.stop()
            self.viewer.combo.setCurrentIndex(item.data(0, Qt.UserRole))
            self.refresh()

    def advance(self):
        i = len(self.rows)
        if self.source:
            try:
                r = self.source.poll()
            except (StopIteration, OSError, ValueError, csv.Error) as exc:
                self.finished = True
                self.timer.stop()
                self.refresh()
                if not isinstance(exc, StopIteration):
                    QMessageBox.warning(self, "CSV", str(exc))
                return
            if r is None:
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
        row = dict(index=i, sample=r.no, scheduled_ms=i*1000, host_utc=datetime.fromtimestamp(now, timezone.utc).isoformat(),
                   direction=r.direction if r.container == "RADIO" else "—", fixture=r.fixture_id,
                   origin=r.origin, verdict=str(result.verdict), decode_ms=elapsed, **snapshot)
        self.rows.append(row)
        self.counts[row["verdict"]] += 1
        item = QTreeWidgetItem([f"{i} s", row["direction"], r.fixture_id, row["verdict"], str(elapsed),
                                *[str(row.get(k, "—")) for k in ("rf_source", "band_dbfs", "rf_age_ms")]])
        item.setData(0, Qt.UserRole, r.no)
        item.setToolTip(2, row["host_utc"]+" • "+r.origin)
        self.events.addTopLevelItem(item)
        self.events.scrollToBottom()
        self.viewer.combo.setCurrentIndex(r.no)
        if not self.source and len(self.rows) == len(self.queue):
            self.timer.stop()
        self.refresh()

    def save(self):
        self.timer.stop()
        self.refresh()
        path, _ = QFileDialog.getSaveFileName(self, "CSV", "fixture-run.csv", "CSV (*.csv)")
        if path:
            try:
                from pathlib import Path
                if self.source and Path(path).exists() and self.source.path.samefile(path):
                    raise ValueError("Choose a different output file")
                with open(path, "w", encoding="utf-8-sig", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=self.columns + ("last",))
                    writer.writeheader()
                    writer.writerows(dict(row, last=int(i == len(self.rows)-1)) for i, row in enumerate(self.rows))

            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, "CSV", str(exc))
