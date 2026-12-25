"""Synthetic spectrum and waterfall."""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..core.events import format_time
from ..core.radio import BINS, CHANNELS, FRAME_MS, SPAN_KHZ, channel_offset_khz
from ..core.scenarios import CELLS
from . import theme
from .lang import tr
from .session import Session

pg.setConfigOptions(background=theme.FIELD, foreground=theme.INK_2, antialias=False, imageAxisOrder="row-major")
DB_RANGE = (-110.0, 15.0)
ROWS = 240
LEVELS = (-85.0, 0.0)


class SyntheticMark(QLabel):
    """Always visible on plots, so that a screenshot of one panel still says what it shows."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setStyleSheet("background: rgba(74, 53, 0, 210); color: #ffd978; padding: 1px 6px; border-radius: 2px;")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        tr.changed.connect(self.retranslate)
        self.retranslate()

    def retranslate(self):
        self.setText(tr("synthetic.plot"))
        self.adjustSize()

    def place(self, width: int):
        self.move(max(0, width - self.width() - 8), 5)
        self.raise_()


class PlotPanel(QWidget):
    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.plot = pg.PlotWidget()
        self.plot.setMenuEnabled(False)
        self.plot.hideButtons()
        self.plot.setMinimumSize(120, 60)
        item = self.plot.getPlotItem()
        item.setContentsMargins(2, 4, 8, 2)
        for side in ("left", "bottom"):
            axis = item.getAxis(side)
            axis.setPen(theme.LINE_STRONG)
            axis.setTextPen(theme.INK_2)
            axis.setStyle(tickFont=theme.ui_font(), tickLength=-4)
            axis.enableAutoSIPrefix(False)
        item.getAxis("left").setWidth(52)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.plot)
        self.mark = SyntheticMark(self)
        self.plot.setXRange(-SPAN_KHZ, SPAN_KHZ, padding=0)
        self.plot.setLimits(xMin=-SPAN_KHZ, xMax=SPAN_KHZ, minXRange=100)
        session.frame.connect(self.show_frame)
        session.reset.connect(self.clear)
        tr.changed.connect(self.retranslate)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.mark.place(self.width())


class SpectrumPanel(PlotPanel):
    def __init__(self, session: Session):
        super().__init__(session)
        self.offsets = np.linspace(-SPAN_KHZ, SPAN_KHZ, BINS)
        self.plot.setYRange(*DB_RANGE, padding=0)
        self.plot.setLimits(yMin=-140, yMax=60)
        self.plot.showGrid(x=False, y=True, alpha=0.12)
        self.hold = self.plot.plot(pen=pg.mkPen(theme.INK_3, width=1))
        self.curve = self.plot.plot(pen=pg.mkPen(theme.ACCENT, width=1.5), fillLevel=-140, brush=(51, 140, 237, 45))
        self.noise = pg.InfiniteLine(angle=0, pen=pg.mkPen(theme.STATUS["WARNING"], width=1, style=Qt.PenStyle.DashLine),
                                     label="", labelOpts={"position": 0.03, "color": theme.STATUS["WARNING"], "anchors": [(0, 1), (0, 1)]})  # fmt: skip
        self.plot.addItem(self.noise)
        self.labels = []
        for c in range(1, CHANNELS + 1):
            label = pg.TextItem(f"{c:02d}", color=theme.DIRECTION["DL" if c <= len(CELLS) else "UL"], anchor=(0.5, 0))
            label.setFont(theme.mono_font(8))
            label.setPos(channel_offset_khz(c), DB_RANGE[1] - 14)
            self.plot.addItem(label, ignoreBounds=True)
            self.labels.append(label)
        self.cursor = pg.InfiniteLine(angle=90, pen=pg.mkPen(theme.INK_2, width=1))
        self.cursor.hide()
        self.readout = pg.TextItem("", color=theme.INK, anchor=(0, 0), fill=(35, 42, 51, 230))
        self.readout.setFont(theme.mono_font(8))
        self.readout.hide()
        self.plot.addItem(self.cursor, ignoreBounds=True)
        self.plot.addItem(self.readout, ignoreBounds=True)
        self.plot.scene().sigMouseMoved.connect(self._hover)
        self.last = None
        self._peak = None
        self.plot.sigRangeChanged.connect(self._top_labels)
        self.retranslate()

    def _top_labels(self, *_):
        (_, _), (low, high) = self.plot.viewRange()
        for c, label in enumerate(self.labels, 1):
            label.setPos(channel_offset_khz(c), high - (high - low) * 0.12)

    def clear(self):
        self.last = self._peak = None
        self.curve.setData([], [])
        self.hold.setData([], [])

    def show_frame(self, frame):
        self.last = frame
        self._peak = frame.power_db if self._peak is None else np.maximum(self._peak - 0.35, frame.power_db)
        if self.isVisible():
            self.curve.setData(self.offsets, frame.power_db)
            self.hold.setData(self.offsets, self._peak)
            self.noise.setValue(frame.noise_db)

    def _hover(self, point):
        box = self.plot.getPlotItem().vb
        if self.last is None or not box.sceneBoundingRect().contains(point):
            self.cursor.hide()
            self.readout.hide()
            return
        x = box.mapSceneToView(point).x()
        i = int(np.clip(round((x + SPAN_KHZ) / (2 * SPAN_KHZ) * (BINS - 1)), 0, BINS - 1))
        (left, right), (low, high) = self.plot.viewRange()
        self.cursor.setValue(self.offsets[i])
        self.readout.setText(f"{self.offsets[i]:+.0f} kHz  {self.last.power_db[i]:.1f} dB (sim)")
        self.readout.setAnchor((1 if x > (left + right) / 2 else 0, 0))
        self.readout.setPos(self.offsets[i], high - (high - low) * 0.22)
        self.cursor.show()
        self.readout.show()

    def retranslate(self):
        self.plot.setLabel("left", tr("plot.level"))
        self.plot.setLabel("bottom", tr("plot.offset"))
        self.noise.label.setFormat(tr("plot.noise"))


class WaterfallPanel(PlotPanel):
    def __init__(self, session: Session):
        super().__init__(session)
        self.image = pg.ImageItem()
        self.plot.addItem(self.image)
        self.data = np.full((ROWS, BINS), DB_RANGE[0], np.float32)
        self.times: list[int] = []
        self.plot.setYRange(0, ROWS, padding=0)
        self.plot.setLimits(yMin=0, yMax=ROWS, minYRange=20)
        self.plot.getPlotItem().invertY(True)
        axis = self.plot.getPlotItem().getAxis("left")
        axis.tickStrings = self._ticks
        self.image.setImage(self.data, autoLevels=False, levels=LEVELS)
        self.image.setRect(-SPAN_KHZ, 0, 2 * SPAN_KHZ, ROWS)  # after the first picture, because it scales by its size
        axis.setStyle(maxTickLevel=0)
        axis.setWidth(74)
        self.set_palette("blue")
        self.retranslate()

    def set_palette(self, name: str) -> None:
        colours = theme.PALETTES[name]
        steps = pg.ColorMap(np.linspace(0, 1, len(colours)), [QColor(c) for c in colours])
        self.image.setLookupTable(steps.getLookupTable(nPts=256))

    def _ticks(self, values, _scale, _spacing):
        """Rows are pictures, so the axis shows the simulation time of a row."""
        return [format_time(self.times[-1 - int(v)])[3:-2] if 0 <= v < len(self.times) else "" for v in values]

    def clear(self):
        self.data[:] = DB_RANGE[0]
        self.times = []
        self._draw()

    def show_frame(self, frame):
        if self.times and frame.t_ms < self.times[-1]:  # a replay was moved back
            self.data[:] = DB_RANGE[0]
            self.times = []
        elif self.times and frame.t_ms - self.times[-1] < FRAME_MS:
            return
        self.data[1:] = self.data[:-1].copy()
        self.data[0] = frame.power_db
        self.times = [*self.times[-(ROWS - 1) :], frame.t_ms]
        if self.isVisible():
            self._draw()

    def showEvent(self, event):
        super().showEvent(event)
        self._draw()

    def _draw(self):
        self.image.setImage(self.data, autoLevels=False, levels=LEVELS)
        axis = self.plot.getPlotItem().getAxis("left")
        axis.picture = None
        axis.update()

    def retranslate(self):
        self.plot.setLabel("left", tr("plot.time"))
        self.plot.setLabel("bottom", tr("plot.offset"))

