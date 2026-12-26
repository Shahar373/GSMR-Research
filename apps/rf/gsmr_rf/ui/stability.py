"""Bounded receive-health observation. Does not start or configure a source."""
import json
import time

from PySide6.QtCore import QIODevice, QSaveFile, Qt, QTimer
from PySide6.QtWidgets import QDialog, QFileDialog, QLabel, QMessageBox, QProgressBar, QPushButton, QVBoxLayout

from ..api import Source, State
from .lang import tr

COUNTERS = ("samples_received", "frames", "lost_before_host", "lost_buffer_full", "skipped_analysis",
            "discarded_settling", "frames_replaced")


class Stability(QDialog):
    seconds = 30

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.session = parent.session
        self.initial = self.session.status
        self.first = self.last = None
        self.done = False
        self.seen = time.monotonic()
        self.data = {"schema": "rf-stability/1", "source": str(self.initial.source),
                     "target_s": self.seconds, "duration_s": 0, "observed_frames": 0,
                     "clipping": 0, "overload": 0, "incomplete": 0, "outcome": "RUNNING"}
        if self.initial.driver:
            self.data["api_version"] = self.initial.driver.api_version
        if self.initial.receiver:
            self.data["requested_sps"] = self.initial.receiver.sample_rate
        layout = QVBoxLayout(self)
        self.setWindowTitle(tr("stability"))
        self.heading = QLabel(tr("source." + str(self.initial.source)))
        self.progress = QProgressBar()
        self.progress.setRange(0, self.seconds * 1000)
        self.summary = QLabel()
        self.save = QPushButton(tr("stability.save"))
        self.save.setEnabled(False)
        self.save.clicked.connect(self.export)
        for w in (self.heading, self.progress, self.summary, self.save):
            layout.addWidget(w)
        self.watch = QTimer(self)
        self.watch.timeout.connect(self.watchdog)
        self.session.status_changed.connect(self.status)
        self.session.performance.connect(self.update_metrics)
        self.session.spectrum.connect(self.frame)
        self.watch.start(250)
        self.render()

    def status(self, s):
        if (s.state != State.STREAMING or s.source != self.initial.source or s.receiver != self.initial.receiver
                or s.analysis != self.initial.analysis or s.since != self.initial.since):
            self.finish("INTERRUPTED")

    def watchdog(self):
        if time.monotonic() - self.seen > 3:
            self.finish("INTERRUPTED")

    def frame(self, frame):
        if self.done or self.first is None:
            return
        meta = frame.meta
        if meta.source != self.initial.source:
            self.finish("INTERRUPTED")
            return
        self.data["observed_frames"] += 1
        for key in ("clipping", "overload", "incomplete"):
            self.data[key] += int(getattr(meta, key))

    def update_metrics(self, p):
        if self.done:
            return
        self.watchdog()
        if self.done:
            return
        self.seen = time.monotonic()
        if self.last and (p.running_s < self.last.running_s or p.running_s - self.last.running_s > 3
                          or any(getattr(p, k) < getattr(self.last, k) for k in COUNTERS)):
            self.finish("INTERRUPTED")
            return
        if self.first is None:
            self.first = p
        self.last = p
        d = self.data
        d.update({k: getattr(p, k) - getattr(self.first, k) for k in COUNTERS})
        elapsed = p.running_s - self.first.running_s
        d["duration_s"] = round(elapsed, 3)
        d["mean_sps"] = round(d["samples_received"] / elapsed) if elapsed else 0
        self.progress.setValue(min(self.progress.maximum(), int(1000 * elapsed)))
        if elapsed >= self.seconds:
            if not d["observed_frames"] or not d["samples_received"] or not d["frames"]:
                self.finish("NO_DATA")
            elif any(d[k] for k in ("lost_before_host", "lost_buffer_full", "skipped_analysis",
                                      "clipping", "overload", "incomplete")):
                self.finish("WARNINGS")
            else:
                self.finish("NO_FLAGS")
        self.render()

    def finish(self, outcome):
        if not self.done:
            self.done = True
            self.watch.stop()
            self.data["outcome"] = outcome
            self.save.setEnabled(True)
            self.render()

    def render(self):
        d = self.data
        def group(*keys):
            return " / ".join(f"{d.get(k, 0):,}" for k in keys)
        self.summary.setText("\n".join((
            tr("stability." + d["outcome"]),
            f'{d["duration_s"]:.1f} s   ·   {d.get("mean_sps", 0):,} samples/s',
            tr("stability.counts") + "   " + group("samples_received", "frames"),
            tr("stability.loss") + "   " + group("lost_before_host", "lost_buffer_full", "skipped_analysis"),
            tr("stability.flags") + "   " + group("clipping", "overload", "incomplete"))))

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, tr("stability.save"), "rf-stability.json", "*.json")
        if path:
            target = QSaveFile(path)
            payload = json.dumps(self.data, indent=2).encode()
            if not target.open(QIODevice.WriteOnly) or target.write(payload) != len(payload) or not target.commit():
                QMessageBox.warning(self, tr("stability"), target.errorString())


def start_check(window):
    current = window.findChild(Stability)
    if current:
        current.raise_()
        current.activateWindow()
        return
    status = window.session.status
    if status.state != State.STREAMING or status.source == Source.REPLAY:
        QMessageBox.information(window, tr("stability"), tr("stability.start"))
        return
    Stability(window).show()
