"""Spectrum and waterfall. They draw what a source delivers and stay empty when there is nothing."""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..core.events import format_time
from ..core.radio import BINS, CHANNELS, FRAME_MS, SPAN_KHZ, channel_offset_khz
from ..core.scenarios import CELLS
from ..sources.base import Mode, Origin
from . import theme
from .lang import tr
from .session import Session

pg.setConfigOptions(background=theme.FIELD, foreground=theme.INK_2, antialias=False, imageAxisOrder="row-major")
DB_RANGE = (-110.0, 15.0)
MEASURED_RANGE = (-150.0, 5.0)
ROWS = 240
LEVELS = (-85.0, 0.0)


class OriginMark(QLabel):
    """Provenance on the plot itself, so that a screenshot of one panel still says what it shows."""

    def __init__(self, parent: QWidget, session: Session):
        super().__init__(parent)
        self.session, self.frame = session, None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        for signal in (tr.changed, session.state_changed, session.link_changed, session.reset):
            signal.connect(self.retranslate)
        self.retranslate()

    def retranslate(self):
        s, origin = self.session, self.session.origin
        if s.mode == Mode.SIMULATION or self.frame is not None and self.frame.origin == origin:
            text = f"{tr.ltr(origin)} · {tr(f'plot.mark.{origin}')}"
        else:
            text = tr("plot.none" if s.mode == Mode.LIVE_RF else "plot.no_spectrum")
        self.setStyleSheet(f"background: rgba(18, 22, 27, 225); color: {theme.ORIGIN[origin]}; border: 1px solid {theme.LINE_STRONG};"
                           " padding: 1px 6px; border-radius: 2px;")  # fmt: skip
        self.setText(text)
        self.adjustSize()
        self.place(self.parentWidget().width())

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
        self.mark = OriginMark(self, session)
        self.span_khz, self.bins, self.measured, self.centre_hz, self.unit = SPAN_KHZ, BINS, False, None, "dB (sim)"
        self.plot.setXRange(-SPAN_KHZ, SPAN_KHZ, padding=0)
        self.plot.setLimits(xMin=-SPAN_KHZ, xMax=SPAN_KHZ, minXRange=100)
        session.frame.connect(self._frame)
        session.reset.connect(self._reset)
        session.state_changed.connect(self.retranslate)
        tr.changed.connect(self.retranslate)

    def _reset(self):
        self.mark.frame = None
        self.mark.retranslate()
        self.clear()

    def _frame(self, frame):
        form = (frame.span_khz / 2, len(frame.power_db), frame.origin == Origin.MEASURED, frame.centre_hz, frame.unit)
        if form != (self.span_khz, self.bins, self.measured, self.centre_hz, self.unit):
            self.span_khz, self.bins, self.measured, self.centre_hz, self.unit = form
            self.plot.setLimits(xMin=-self.span_khz, xMax=self.span_khz, minXRange=self.span_khz / 20)
            self.plot.setXRange(-self.span_khz, self.span_khz, padding=0)
            self.clear()
            self.adapt(frame)
            self.retranslate()
        if self.mark.frame is None:
            self.mark.frame = frame
            self.mark.retranslate()
            self.retranslate()
        self.show_frame(frame)

    def adapt(self, frame):
        """The frames have a new form: another span, number of bins or unit."""

    @property
    def in_use(self) -> bool:
        """Without data, the axes of a source other than the simulation have no meaning, so they stay without labels."""
        return self.session.mode == Mode.SIMULATION or self.mark.frame is not None

    def offset_label(self) -> str:
        if not self.in_use:
            return ""
        return tr("plot.offset") if self.centre_hz is None else tr("plot.offset_measured", centre=f"{self.centre_hz / 1e6:.3f}")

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
        self.figures = pg.TextItem("", color=theme.INK, anchor=(0, 0), fill=(35, 42, 51, 230))
        self.figures.setFont(theme.mono_font(8))
        self.figures.hide()
        self.plot.addItem(self.figures, ignoreBounds=True)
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
        self.figures.setPos(self.plot.viewRange()[0][0], high)

    def adapt(self, frame):
        self.offsets = np.linspace(-self.span_khz, self.span_khz, self.bins)
        self.plot.setLimits(yMin=-220 if self.measured else -140)
        self.plot.setYRange(*(MEASURED_RANGE if self.measured else DB_RANGE), padding=0)
        self._top_labels()

    def clear(self):
        self.last = self._peak = None
        self.figures.hide()
        self.curve.setData([], [])
        self.hold.setData([], [])

    def show_frame(self, frame):
        self.last = frame
        self._peak = frame.power_db if self._peak is None else np.maximum(self._peak - 0.35, frame.power_db)
        if self.isVisible():
            self.curve.setData(self.offsets, frame.power_db)
            self.hold.setData(self.offsets, self._peak)
            self.noise.setValue(frame.noise_db)
            if q := frame.quality:
                self.figures.setText(f"{tr('quality.peak')} {q.peak_db:.1f} {frame.unit} @ {q.peak_offset_hz / 1000:+.1f} kHz\n"
                                     f"{tr('quality.noise')} {q.noise_db:.1f}  {tr('quality.ratio')} {q.peak_to_noise_db:.1f} dB\n"
                                     f"{tr('quality.width')} {q.occupied_hz / 1000:.1f} kHz")  # fmt: skip
                self.figures.show()

    def _hover(self, point):
        box = self.plot.getPlotItem().vb
        if self.last is None or not box.sceneBoundingRect().contains(point):
            self.cursor.hide()
            self.readout.hide()
            return
        x = box.mapSceneToView(point).x()
        i = int(np.clip(round((x + self.span_khz) / (2 * self.span_khz) * (self.bins - 1)), 0, self.bins - 1))
        (left, right), (low, high) = self.plot.viewRange()
        self.cursor.setValue(self.offsets[i])
        self.readout.setText(f"{self.offsets[i]:+.0f} kHz  {self.last.power_db[i]:.1f} {self.unit}")
        self.readout.setAnchor((1 if x > (left + right) / 2 else 0, 0))
        self.readout.setPos(self.offsets[i], high - (high - low) * 0.22)
        self.cursor.show()
        self.readout.show()

    def retranslate(self):
        self.plot.setLabel("left", tr.ltr(self.unit) if self.in_use else "")
        self.noise.setVisible(self.in_use)
        for label in self.labels:
            label.setVisible(self.in_use and not self.measured)
        self.plot.setLabel("bottom", self.offset_label())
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
        self.levels = LEVELS
        self.set_palette("blue")
        self.retranslate()

    def adapt(self, frame):
        self.data = np.full((ROWS, self.bins), -300.0, np.float32)
        self.levels = (frame.noise_db - 5, frame.noise_db + 50) if self.measured else LEVELS
        self.image.setImage(self.data, autoLevels=False, levels=self.levels)
        self.image.setRect(-self.span_khz, 0, 2 * self.span_khz, ROWS)

    def set_palette(self, name: str) -> None:
        colours = theme.PALETTES[name]
        steps = pg.ColorMap(np.linspace(0, 1, len(colours)), [QColor(c) for c in colours])
        self.image.setLookupTable(steps.getLookupTable(nPts=256))

    def _ticks(self, values, _scale, _spacing):
        """Rows are pictures, so the axis shows the simulation time of a row."""
        return [format_time(self.times[-1 - int(v)])[3:-2] if 0 <= v < len(self.times) else "" for v in values]

    def clear(self):
        self.data[:] = -300.0
        self.times = []
        self._draw()

    def show_frame(self, frame):
        if self.times and frame.t_ms < self.times[-1]:  # a replay was moved back
            self.data[:] = -300.0
            self.times = []
        elif not self.measured and self.times and frame.t_ms - self.times[-1] < FRAME_MS:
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
        self.image.setImage(self.data, autoLevels=False, levels=self.levels)
        axis = self.plot.getPlotItem().getAxis("left")
        axis.picture = None
        axis.update()

    def retranslate(self):
        self.plot.setLabel("left", tr("plot.time"))
        self.plot.setLabel("bottom", self.offset_label())

