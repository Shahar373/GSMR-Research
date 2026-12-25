"""Spectrum and waterfall. The source is written into each plot, so that a picture of a plot still says what it shows."""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..api import WATERFALL_COLUMNS, SpectrumFrame, WaterfallFrame
from ..dsp import reduce_max
from . import theme
from .lang import tr

pg.setConfigOptions(background=theme.FIELD, foreground=theme.INK_2, antialias=False, imageAxisOrder="row-major")
ROWS = 300


class Plot(QWidget):
    def __init__(self):
        super().__init__()
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.view = pg.PlotWidget()
        self.view.setMenuEnabled(False)
        self.view.hideButtons()
        item = self.view.getPlotItem()
        for side in ("left", "bottom"):
            axis = item.getAxis(side)
            axis.setPen(theme.LINE_STRONG)
            axis.setTextPen(theme.INK_2)
            axis.enableAutoSIPrefix(False)
        item.getAxis("left").setWidth(56)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)
        self.mark = QLabel(self)
        self.mark.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.mark.hide()

    def set_mark(self, text: str, source: str) -> None:
        back, ink = theme.SOURCES[source]
        self.mark.setText(text)
        self.mark.setStyleSheet(f"background: {back}; color: {ink}; padding: 2px 8px; border-radius: 3px; font-weight: 600;")
        self.mark.show()
        self._place()

    def _place(self):
        self.mark.adjustSize()
        self.mark.move(max(60, self.width() - self.mark.width() - 14), 8)
        self.mark.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._place()


class SpectrumPlot(Plot):
    marker_wanted = Signal(float)  # Hz
    cursors_moved = Signal()

    def __init__(self):
        super().__init__()
        self.frame: SpectrumFrame | None = None
        self.show_hold = True
        self._band = None
        self.view.showGrid(x=True, y=True, alpha=0.15)
        self.view.setMouseEnabled(x=True, y=False)
        self.hold = self.view.plot(pen=pg.mkPen(theme.HOLD, width=1))
        self.curve = self.view.plot(pen=pg.mkPen(theme.TRACE, width=1.2))
        self.noise = pg.InfiniteLine(angle=0, pen=pg.mkPen(theme.WARNING, width=1, style=Qt.PenStyle.DashLine))
        self.obw = pg.LinearRegionItem(movable=False, brush=(51, 140, 237, 38), pen=pg.mkPen(theme.ACCENT, width=1))
        self.obw.setZValue(-10)
        self.obw.hide()
        for item in (self.noise, self.obw):
            self.view.addItem(item, ignoreBounds=True)
        self.cursors = []
        for name in "AB":
            line = pg.InfiniteLine(angle=90, movable=True, pen=pg.mkPen(theme.CURSOR, width=1.5), hoverPen=pg.mkPen(theme.CURSOR, width=3), label=name,
                                   labelOpts={"position": 0.94, "color": theme.CURSOR, "fill": theme.FIELD})  # fmt: skip
            line.sigPositionChanged.connect(lambda *_: self.cursors_moved.emit())
            line.hide()
            self.view.addItem(line, ignoreBounds=True)
            self.cursors.append(line)
        self.markers: list[pg.TargetItem] = []
        self.set_levels(-20, 100)
        self.view.scene().sigMouseClicked.connect(self._clicked)
        self.view.sigXRangeChanged.connect(lambda *_: self.draw())
        self.retranslate()

    def retranslate(self):
        self.view.setLabel("left", tr("axis.level"))
        self.view.setLabel("bottom", tr("axis.frequency"))

    def set_levels(self, top: float, span: float) -> None:
        self.view.setYRange(top - span, top, padding=0)

    def show_frame(self, frame: SpectrumFrame) -> None:
        self.frame = frame
        m = frame.meta
        band = (m.center_hz, m.sample_rate)
        if band != self._band:
            before, self._band = self._band, band
            low, high = (m.center_hz - m.sample_rate / 2) / 1e6, (m.center_hz + m.sample_rate / 2) / 1e6
            self.view.setLimits(xMin=low, xMax=high, minXRange=m.sample_rate / 1e6 / 2000)
            self.view.setXRange(low, high, padding=0)
            if before is None or not all(low < c.value() < high for c in self.cursors):
                self.cursors[0].setValue(low + 0.4 * (high - low))
                self.cursors[1].setValue(low + 0.6 * (high - low))
        self.draw()

    def clear(self) -> None:
        self.frame = None
        self.curve.setData([], [])
        self.hold.setData([], [])
        self.obw.hide()
        self.noise.hide()

    def draw(self) -> None:
        """Only the visible part, reduced to about two points per pixel, with every peak kept."""
        f = self.frame
        if f is None or not self.isVisible():
            return
        m = f.meta
        low, high = (x * 1e6 for x in self.view.viewRange()[0])
        first = int(np.clip((low - m.center_hz) / m.bin_hz + m.fft_size // 2 - 1, 0, m.fft_size - 2))
        last = int(np.clip((high - m.center_hz) / m.bin_hz + m.fft_size // 2 + 2, first + 2, m.fft_size))
        trace = reduce_max(f.trace_db[first:last], max(400, 2 * self.width()))
        step = -(-(last - first) // len(trace))
        x = (m.center_hz + (first + (step - 1) / 2 + step * np.arange(len(trace)) - m.fft_size // 2) * m.bin_hz) / 1e6
        self.curve.setData(x, trace)
        if self.show_hold:
            self.hold.setData(x, reduce_max(f.peak_hold_db[first:last], max(400, 2 * self.width())))
        self.hold.setVisible(self.show_hold)
        r = f.measurements
        self.noise.setValue(r.noise_floor_db)
        self.noise.show()
        self.obw.setVisible(r.obw_hz is not None)
        if r.obw_hz is not None:
            self.obw.setRegion((r.obw_low_hz / 1e6, r.obw_high_hz / 1e6))

    def dim(self, stale: bool) -> None:
        self.curve.setPen(pg.mkPen(theme.INK_3 if stale else theme.TRACE, width=1.2))

    def cursor_range(self) -> tuple[float, float]:
        a, b = (c.value() * 1e6 for c in self.cursors)
        return min(a, b), max(a, b)

    def set_markers(self, positions: list[tuple[float, float | None]]) -> None:
        while len(self.markers) > len(positions):
            self.view.removeItem(self.markers.pop())
        while len(self.markers) < len(positions):
            item = pg.TargetItem(size=9, symbol="t", pen=pg.mkPen(theme.MARKER), brush=theme.MARKER, movable=False, label=str(len(self.markers) + 1),
                                 labelOpts={"color": theme.MARKER, "offset": (5, -12)})  # fmt: skip
            self.view.addItem(item, ignoreBounds=True)
            self.markers.append(item)
        for item, (hz, level) in zip(self.markers, positions, strict=True):
            item.setVisible(level is not None)
            if level is not None:
                item.setPos(hz / 1e6, level)

    def _clicked(self, event):
        box = self.view.getPlotItem().vb
        if event.double() and box.sceneBoundingRect().contains(event.scenePos()):
            self.marker_wanted.emit(box.mapSceneToView(event.scenePos()).x() * 1e6)


class WaterfallPlot(Plot):
    def __init__(self):
        super().__init__()
        self.image = pg.ImageItem()
        self.view.addItem(self.image)
        self.view.setMouseEnabled(x=False, y=False)
        self.view.getPlotItem().invertY(True)
        self.view.getPlotItem().getAxis("left").tickStrings = self._ticks
        self.view.getPlotItem().getAxis("left").setTickSpacing(levels=[(50, 0)])
        self.levels = (-120.0, -20.0)
        self._data = np.zeros((ROWS, 1), np.float32)
        self._times = np.zeros(ROWS)
        self._band = None
        stops = np.linspace(0, 1, len(theme.PALETTE))
        self.image.setLookupTable(pg.ColorMap(stops, [QColor(c) for c in theme.PALETTE]).getLookupTable(nPts=256))
        self.retranslate()

    def retranslate(self):
        self.view.setLabel("left", tr("axis.time"))

    def _ticks(self, values, _scale, _spacing):
        return ["" if not 0 <= v < ROWS or not self._times[int(v)] else f"{self._times[0] - self._times[int(v)]:.1f}" for v in values]

    def set_levels(self, top: float, span: float) -> None:
        self.levels = (top - span, top)
        self.draw()

    def clear(self) -> None:
        self._band = None
        self._times[:] = 0
        self._data[:] = -200
        self.draw()

    def add(self, rows: list[WaterfallFrame]) -> None:
        m = rows[-1].meta
        band = (m.center_hz, m.sample_rate, len(rows[-1].row_db))
        rows = [r for r in rows if (r.meta.center_hz, r.meta.sample_rate, len(r.row_db)) == band][-ROWS:]
        if band != self._band:  # lines of another band would stand under wrong frequencies
            self._band = band
            self._data = np.full((ROWS, min(band[2], WATERFALL_COLUMNS)), -200, np.float32)
            self._times[:] = 0
            low, high = (m.center_hz - m.sample_rate / 2) / 1e6, (m.center_hz + m.sample_rate / 2) / 1e6
            self.image.setImage(self._data, autoLevels=False, levels=self.levels)
            self.image.setRect(low, 0, high - low, ROWS)
            self.view.setLimits(xMin=low, xMax=high, yMin=0, yMax=ROWS)
            self.view.setXRange(low, high, padding=0)
            self.view.setYRange(0, ROWS, padding=0)
        n = len(rows)
        self._data[n:], self._times[n:] = self._data[: ROWS - n].copy(), self._times[: ROWS - n].copy()
        for k, r in enumerate(reversed(rows)):
            self._data[k], self._times[k] = r.row_db, r.meta.time_utc
        self.draw()

    def draw(self) -> None:
        if self.isVisible() and self._band:
            self.image.setImage(self._data, autoLevels=False, levels=self.levels)
            axis = self.view.getPlotItem().getAxis("left")
            axis.picture = None
            axis.update()
