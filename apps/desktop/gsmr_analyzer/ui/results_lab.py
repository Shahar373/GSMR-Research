"""Browse the S2 reference run and calculate a separate, ideal Doppler estimate."""
import json
from pathlib import Path
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QHBoxLayout, QLabel,
                               QMainWindow, QPlainTextEdit, QTabWidget, QVBoxLayout, QWidget)
from .lang import tr


class ResultsLab(QMainWindow):
    def __init__(self):
        super().__init__()
        if getattr(sys, "frozen", False):
            root = Path(sys._MEIPASS) / "s2"
        else:
            root = Path(__file__).resolve().parents[4] / "simulations/rf-dsp"
        self.experiments = sorted((root / "results").glob("e*.json"))
        self.charts = sorted((root / "figures/png").glob("fig*.png"))
        if not self.experiments or not self.charts:
            raise FileNotFoundError(str(root))
        self.resize(1000, 720)
        self.setWindowTitle("S2 • RF Laboratory")
        body = QWidget()
        self.setCentralWidget(body)
        layout = QVBoxLayout(body)
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        gallery = QWidget()
        page = QVBoxLayout(gallery)
        self.chart = QComboBox()
        self.chart.addItems([p.stem.replace("_", " ") for p in self.charts])
        page.addWidget(self.chart)
        self.image = QLabel()
        self.image.setMinimumSize(150, 120)
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        page.addWidget(self.image, 1)
        self.tabs.addTab(gallery, "")
        results = QWidget()
        page = QVBoxLayout(results)
        self.experiment = QComboBox()
        self.experiment.addItems([p.stem.replace("_", " ") for p in self.experiments])
        page.addWidget(self.experiment)
        self.raw = QPlainTextEdit()
        self.raw.setReadOnly(True)
        page.addWidget(self.raw)
        self.tabs.addTab(results, "")
        controls = QHBoxLayout()
        self.speed, self.freq = QDoubleSpinBox(), QDoubleSpinBox()
        for box, unit, xmax, initial in ((self.speed, " km/h", 500, 160), (self.freq, " MHz", 6000, 1000)):
            box.setRange(0 if box is self.speed else 0.01, xmax)
            box.setValue(initial)
            box.setSuffix(unit)
            box.valueChanged.connect(self.recalculate)
            controls.addWidget(box)
        self.estimate = QLabel()
        controls.addWidget(self.estimate, 1)
        layout.addLayout(controls)
        self.chart.currentIndexChanged.connect(self.plot)
        self.tabs.currentChanged.connect(self.plot)
        self.experiment.currentIndexChanged.connect(self.read)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        tr.changed.connect(self.translate)
        self.translate()
        self.read()
        self.plot()

    def translate(self):
        self.note.setText("תוצאות שמורות של ניסויים מדומים. מחשבון הדופלר עצמאי ואינו משנה את הגרפים."
                          if tr.rtl else "Saved simulation results • The Doppler calculator is independent of these charts.")
        self.tabs.setTabText(0, "גרפים" if tr.rtl else "Figures")
        self.tabs.setTabText(1, "תוצאות" if tr.rtl else "Results")

    def read(self):
        self.raw.setPlainText(json.dumps(json.loads(self.experiments[self.experiment.currentIndex()].read_text(
            encoding="utf-8")), indent=2, ensure_ascii=False))

    def recalculate(self):
        speed = self.speed.value() / 3.6
        wavelength = 299792458 / (self.freq.value()*1e6)
        self.estimate.setText(f"λ = {wavelength:.4f} m     |     max |Doppler| = {speed/wavelength:.2f} Hz")

    def plot(self):
        self.original = QPixmap(str(self.charts[self.chart.currentIndex()]))
        self.fit()
        self.recalculate()

    def fit(self):
        self.image.setPixmap(self.original.scaled(self.image.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "original"):
            self.fit()
