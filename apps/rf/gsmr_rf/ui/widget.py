"""The complete measurement panel. The standalone window shows it, and another Qt application can show it as one of its pages.

The panel owns no engine: it gets an ``RfSession``. The one who made the session closes it.
"""

from __future__ import annotations

import contextlib
import csv
import html
import json
import platform
import re
import time
from dataclasses import asdict, replace
from pathlib import Path

from PySide6.QtCore import QSignalBlocker, Qt, QTimer, Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .. import __version__, measure
from ..api import AGC_MODES, CONTRACT_VERSION, DeviceInfo, Notification, Performance, Severity, Source, SpectrumFrame, State, Status
from ..dsp import FFT_SIZES, WINDOWS
from ..recording import SUFFIX
from ..sources.sdrplay import SAMPLE_RATES, adc_bits, adc_plan, bandwidth_choices, lna_steps, setpoint_range
from ..sysmon import CpuMeter, memory_mb
from ..texts import explain
from . import theme
from .lang import tr
from .plots import SpectrumPlot, WaterfallPlot
from .session import RfSession

STALE_S = 1.5
MAX_MARKERS = 8
HEBREW = re.compile("[\u05d0-\u05ea]")
OVERLAPS = (0.0, 0.25, 0.5, 0.75)


def rate_text(hz: float) -> str:
    return f"{hz / 1e6:g} MS/s" if hz >= 1e6 else f"{hz / 1e3:g} kS/s"


def width_text(hz: float) -> str:
    return f"{hz / 1e6:.4f} MHz" if hz >= 1e6 else f"{hz / 1e3:.3f} kHz" if hz >= 1e3 else f"{hz:.1f} Hz"


def mhz(hz: float) -> str:
    return f"{hz / 1e6:.6f} MHz"


def rich(n: Notification) -> str:
    """The sentence with the address as a link. It opens in the browser, and only when someone clicks it."""
    link = rf'<a style="color: {theme.TRACE}" href="\1">\1</a>'
    return re.sub(r"(https://[\w./-]*[\w/])", link, html.escape(explain(n, tr.language)))


class Choice(QComboBox):
    """A list whose entries carry a value, and which does not change when the page is scrolled over it."""

    def __init__(self):
        super().__init__()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(12)

    def wheelEvent(self, event):
        event.accept() if self.hasFocus() else event.ignore()
        if self.hasFocus():
            super().wheelEvent(event)

    def fill(self, entries: list[tuple[str, object]], value=None) -> None:
        with QSignalBlocker(self):
            value = self.currentData() if value is None else value
            self.clear()
            for text, data in entries:  # numbers with units keep their order in a Hebrew window
                self.addItem(text if HEBREW.search(text) else f"\u2066{text}\u2069", data)
            self.select(value)

    def select(self, value) -> None:
        for k in range(self.count()):
            if self.itemData(k) == value:
                with QSignalBlocker(self):
                    self.setCurrentIndex(k)
                return


class Table(QWidget):
    """Names and values. Values are selectable and keep their own direction."""

    def __init__(self, keys: tuple[str, ...]):
        super().__init__()
        form = QFormLayout(self)
        form.setContentsMargins(8, 6, 8, 6)
        form.setVerticalSpacing(4)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.names, self.values = {}, {}
        for key in keys:
            name, value = QLabel(), QLabel("–")
            name.setStyleSheet(f"color: {theme.INK_2};")
            value.setFont(theme.mono_font())
            value.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.names[key], self.values[key] = name, value
            form.addRow(name, value)

    def retranslate(self):
        for key, name in self.names.items():
            name.setText(tr(key))

    def set(self, key: str, text: str, colour: str = theme.INK) -> None:
        label = self.values[key]
        if label.text() != text:
            label.setText(text)
            label.setFont(theme.ui_font() if HEBREW.search(text) else theme.mono_font())
        style = f"color: {colour};"
        if label.styleSheet() != style:
            label.setStyleSheet(style)

    def clear(self):
        for key in self.values:
            self.set(key, "–")


class RfMeasurementWidget(QWidget):
    """Controls, spectrum, waterfall, measurements, performance and messages."""

    source_label_changed = Signal(str, str)  # text and source ("" while nothing current is shown), for a window title

    def __init__(self, session: RfSession, parent: QWidget | None = None):
        super().__init__(parent)
        self.session = session
        self.frame: SpectrumFrame | None = None
        self.last_performance = Performance()
        self._last_frame_at = 0.0
        self._devices: list[DeviceInfo] | None = None
        self._messages: list[Notification] = []
        self._markers: list[float] = []
        self._shown = self._shown_before = 0
        self._cpu = CpuMeter()
        self._replay_file: str | None = None
        self._label = None
        self._build()
        self._retranslate()
        tr.changed.connect(self._retranslate)
        session.status_changed.connect(self._on_status)
        session.spectrum.connect(self._on_spectrum)
        session.waterfall.connect(self.waterfall.add)
        session.notification.connect(self._on_notification)
        session.devices.connect(self._on_devices)
        session.performance.connect(self._on_performance)
        self._watch = QTimer(self)
        self._watch.setInterval(250)
        self._watch.timeout.connect(self._update_label)
        self._watch.start()
        self.choose_source(Source.LIVE_RF)

    # ---- building
    def _build(self):
        self.badge = QLabel()
        self.badge.setObjectName("sourceBadge")
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.state = QLabel()
        self.state.setObjectName("state")
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.setTextFormat(Qt.TextFormat.RichText)
        self.message.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.message.setOpenExternalLinks(True)
        self.message.hide()
        self.spectrum, self.waterfall = SpectrumPlot(), WaterfallPlot()
        self.waterfall.view.setXLink(self.spectrum.view)
        plots = QSplitter(Qt.Orientation.Vertical)
        plots.addWidget(self.spectrum)
        plots.addWidget(self.waterfall)
        plots.setSizes([420, 260])
        middle = QWidget()
        column = QVBoxLayout(middle)
        column.setContentsMargins(6, 6, 6, 6)
        head = QHBoxLayout()
        head.addWidget(self.badge)
        head.addWidget(self.state, 1)
        column.addLayout(head)
        column.addWidget(self.message)
        column.addWidget(plots, 1)
        split = QSplitter()
        split.addWidget(self._build_controls())
        split.addWidget(middle)
        split.addWidget(self._build_results())
        split.setStretchFactor(1, 1)
        split.setSizes([330, 750, 360])
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(split)
        self.spectrum.marker_wanted.connect(self.add_marker)
        self.spectrum.cursors_moved.connect(self._cursors_changed)

    def _group(self, key: str, *rows) -> QGroupBox:
        box = QGroupBox()
        form = QFormLayout(box)
        form.setVerticalSpacing(5)
        for row in rows:
            if isinstance(row, tuple):
                name = QLabel()
                self._names[row[0]] = name
                form.addRow(name, row[1])
            else:
                form.addRow(row)
        self._groups[key] = box
        return box

    def _build_controls(self) -> QWidget:
        self._names, self._groups = {}, {}
        self.source, self.device = Choice(), Choice()
        self.search, self.file, self.go = QPushButton(), QPushButton(), QPushButton()
        self.go.setObjectName("start")
        self.center = QDoubleSpinBox()
        self.center.setRange(0.001, 2000)
        self.center.setDecimals(6)
        self.center.setSuffix(" MHz")
        self.center.setSingleStep(0.1)
        self.center.setKeyboardTracking(False)
        self.rate, self.bandwidth, self.lna, self.agc = Choice(), Choice(), Choice(), Choice()
        self.ifgr, self.setpoint = QSlider(Qt.Orientation.Horizontal), QSpinBox()
        self.ifgr.setRange(20, 59)
        self.ifgr_value = QLabel()
        self.ifgr_value.setMinimumWidth(42)
        gain = QWidget()
        row = QHBoxLayout(gain)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.ifgr, 1)
        row.addWidget(self.ifgr_value)
        self.setpoint.setSuffix(" dBFS")
        self.setpoint.setKeyboardTracking(False)
        self.ppm = QDoubleSpinBox()
        self.ppm.setRange(-100, 100)
        self.ppm.setDecimals(2)
        self.ppm.setSuffix(" ppm")
        self.ppm.setKeyboardTracking(False)
        self.rf_notch, self.dab_notch = QCheckBox(), QCheckBox()
        self.fft, self.window_, self.overlap = Choice(), Choice(), Choice()
        self.fft.fill([(f"{n}", n) for n in FFT_SIZES], 4096)
        self.window_.fill([(n, n) for n in WINDOWS], "blackman-harris")
        self.overlap.fill([(f"{100 * o:g} %", o) for o in OVERLAPS], 0.5)
        self.averages = QSpinBox()
        self.averages.setRange(1, 500)
        self.averages.setValue(8)
        self.averages.setKeyboardTracking(False)
        self.hold, self.hold_reset = QCheckBox(), QPushButton()
        self.hold.setChecked(True)
        hold = QWidget()
        row = QHBoxLayout(hold)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.hold, 1)
        row.addWidget(self.hold_reset)
        self.top, self.span = QSpinBox(), QSpinBox()
        self.top.setRange(-150, 20)
        self.top.setValue(-20)
        self.top.setSuffix(" dBFS")
        self.span.setRange(10, 180)
        self.span.setValue(100)
        self.span.setSuffix(" dB")
        for box in (self.top, self.span):
            box.setSingleStep(5)
        self.fit = QPushButton()
        self.cursors_on, self.cursors_limit = QCheckBox(), QCheckBox()
        self.cursors_limit.setEnabled(False)

        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(6, 6, 6, 6)
        for box in (
            self._group("source", ("source", self.source), ("device", self.device), self.search, self.file, self.go),
            self._group("receiver", ("center", self.center), ("rate", self.rate), ("bandwidth", self.bandwidth), ("lna", self.lna), ("agc", self.agc),
                        ("ifgr", gain), ("setpoint", self.setpoint), ("ppm", self.ppm), self.rf_notch, self.dab_notch),
            self._group("analysis", ("fft", self.fft), ("window", self.window_), ("averages", self.averages), ("overlap", self.overlap), hold),
            self._group("display", ("reference", self.top), ("range", self.span), self.fit, self.cursors_on, self.cursors_limit),
        ):  # fmt: skip
            layout.addWidget(box)
        layout.addStretch(1)
        area = QScrollArea()
        area.setWidget(inner)
        area.setWidgetResizable(True)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setMinimumWidth(inner.sizeHint().width() + 16)

        self.source.activated.connect(lambda _: self.choose_source(self.source.currentData()))
        self.device.activated.connect(self._device_chosen)
        self.search.clicked.connect(self.session.list_devices)
        self.file.clicked.connect(lambda: self.choose_file())
        self.go.clicked.connect(self.toggle)
        self.center.valueChanged.connect(self._receiver_changed)
        self.ifgr.valueChanged.connect(self._receiver_changed)
        self.setpoint.valueChanged.connect(self._receiver_changed)
        self.ppm.valueChanged.connect(self._receiver_changed)
        for box in (self.rate, self.bandwidth, self.lna, self.agc):
            box.activated.connect(self._receiver_changed)
        for box in (self.rf_notch, self.dab_notch):
            box.toggled.connect(self._receiver_changed)
        for box in (self.fft, self.window_, self.overlap):
            box.activated.connect(self._analysis_changed)
        self.averages.valueChanged.connect(self._analysis_changed)
        self.hold.toggled.connect(self._hold_toggled)
        self.hold_reset.clicked.connect(self.session.client.reset_hold)
        self.top.valueChanged.connect(self._levels_changed)
        self.span.valueChanged.connect(self._levels_changed)
        self.fit.clicked.connect(self.fit_levels)
        self.cursors_on.toggled.connect(self._cursors_toggled)
        self.cursors_limit.toggled.connect(self._cursors_changed)
        return area

    def _build_results(self) -> QWidget:
        self.results = Table(("m.peak", "m.level", "m.snr", "m.noise", "m.density", "m.total", "m.obw", "m.rbw", "m.gain", "m.system", "m.flags"))
        self.cursor_table = Table(("c.a", "c.b", "c.delta", "c.power"))
        self.system = Table(("p.rate", "p.received", "p.lost", "p.skipped", "p.buffer", "p.callback", "p.work", "p.latency", "p.frames", "p.cpu", "p.memory", "p.driver"))
        self.marker_text = QLabel()
        self.marker_text.setFont(theme.mono_font())
        self.marker_text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.marker_hint = QLabel()
        self.marker_hint.setWordWrap(True)
        self.marker_hint.setStyleSheet(f"color: {theme.INK_3};")
        self.marker_peak, self.marker_clear = QPushButton(), QPushButton()
        buttons = QHBoxLayout()
        buttons.addWidget(self.marker_peak)
        buttons.addWidget(self.marker_clear)
        measuring = QWidget()
        layout = QVBoxLayout(measuring)
        layout.setContentsMargins(4, 4, 4, 4)
        for key, parts in (("measurements", (self.results,)), ("cursors", (self.cursor_table,)), ("markers", (self.marker_text, self.marker_hint, buttons))):
            box = QGroupBox()
            inner = QVBoxLayout(box)
            inner.setContentsMargins(4, 8, 4, 6)
            for part in parts:
                inner.addLayout(part) if isinstance(part, QHBoxLayout) else inner.addWidget(part)
            self._groups[key] = box
            layout.addWidget(box)
        layout.addStretch(1)
        first = QScrollArea()
        first.setWidget(measuring)
        first.setWidgetResizable(True)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(500)
        second = QWidget()
        layout = QVBoxLayout(second)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self.system)
        self.log_name = QLabel()
        layout.addWidget(self.log_name)
        layout.addWidget(self.log, 1)
        self.tabs = QTabWidget()
        self.tabs.addTab(first, "")
        self.tabs.addTab(second, "")
        self.tabs.setMinimumWidth(340)
        self.marker_peak.clicked.connect(self.marker_at_peak)
        self.marker_clear.clicked.connect(self.clear_markers)
        return self.tabs

    def _retranslate(self):
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if tr.language == "he" else Qt.LayoutDirection.LeftToRight)
        for key, box in self._groups.items():
            box.setTitle(tr(key))
        for key, label in self._names.items():
            label.setText(tr(key))
        for key, widget in (("device.refresh", self.search), ("notch.rf", self.rf_notch), ("notch.dab", self.dab_notch), ("hold", self.hold), ("hold.reset", self.hold_reset),
                            ("auto.level", self.fit), ("cursors", self.cursors_on), ("cursors.limit", self.cursors_limit), ("marker.hint", self.marker_hint),
                            ("marker.peak", self.marker_peak), ("marker.clear", self.marker_clear), ("messages", self.log_name)):  # fmt: skip
            widget.setText(tr(key))
        self.tabs.setTabText(0, tr("tab.measure"))
        self.tabs.setTabText(1, tr("tab.system"))
        self.source.fill([(tr(f"source.{s}"), s) for s in Source])
        self.agc.fill([(tr(f"agc.{m}"), m) for m in AGC_MODES], self.session.receiver.agc)
        for table in (self.results, self.cursor_table, self.system):
            table.retranslate()
        self.spectrum.retranslate()
        self.waterfall.retranslate()
        self._fill_devices()
        self._show_receiver()
        self._show_file()
        self._show_state(self.session.status)
        self._show_measurements()
        self.log.clear()
        for n in self._messages:
            self._write(n)
        if not self.message.isHidden() and self._messages:
            self.message.setText(rich(self._messages[-1]))
        self._label = None
        self._update_label()

    # ---- source
    def choose_source(self, source: Source, argument: str | None = None) -> None:
        """Select a source. It starts only with the start button."""
        source = Source(source)  # a Qt list gives back a plain string
        self.source.select(source)
        if source is Source.REPLAY:
            self._replay_file = argument or self._replay_file
            argument = self._replay_file
        elif source is Source.LIVE_RF:
            argument = argument or self.device.currentData()
        self.session.set_source(source, argument)
        self._forget()
        for widget, wanted in ((self.device, Source.LIVE_RF), (self.search, Source.LIVE_RF), (self.file, Source.REPLAY)):
            widget.setVisible(source is wanted)
        self._names["device"].setVisible(source is Source.LIVE_RF)
        self._groups["receiver"].setEnabled(source is not Source.REPLAY)
        self._groups["analysis"].setEnabled(True)
        for widget in (self.fft, self.window_, self.averages, self.overlap):
            widget.setEnabled(source is not Source.REPLAY)  # fixed when the recording was made
        self._show_file()

    def choose_file(self, path: str | None = None) -> None:
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, tr("file.choose"), "", f"GSMR RF (*{SUFFIX})")
        if path:
            self.choose_source(Source.REPLAY, path)

    def _show_file(self):
        self.file.setText(Path(self._replay_file).name if self._replay_file else tr("file.choose"))

    def _device_chosen(self, _index):
        self.session.set_source(Source.LIVE_RF, self.device.currentData())
        self._forget()

    def _fill_devices(self):
        entries = [(tr("device.first"), None)]
        for d in self._devices or []:
            note = "" if d.supported else f" ({tr('device.unsupported')})"
            entries.append((f"{d.model} {d.serial}{note}", d.serial))
        if self._devices == []:
            entries[0] = (tr("device.none"), None)
        chosen = self.device.currentData()
        if chosen and chosen not in [data for _, data in entries]:
            entries.append((chosen, chosen))  # a chosen device stays chosen while it is away
        self.device.fill(entries, chosen)

    def _on_devices(self, devices: list[DeviceInfo]):
        self._devices = devices
        self._fill_devices()

    def toggle(self) -> None:
        if self.session.running:
            self.session.stop()
        else:
            self.message.hide()
            self._forget()
            self.session.start()

    def _forget(self):
        """Nothing of another source may stay on the screen."""
        self.frame, self._last_frame_at = None, 0.0
        self.spectrum.clear()
        self.waterfall.clear()
        self.results.clear()
        self.cursor_table.clear()
        self._show_markers()
        self._label = None
        self._update_label()

    # ---- settings
    def _show_receiver(self):
        """Show the settings that are in use, without sending them back."""
        c = self.session.receiver
        blocked = [QSignalBlocker(w) for w in (self.center, self.ifgr, self.setpoint, self.ppm, self.rf_notch, self.dab_notch)]
        if not self.center.hasFocus():
            self.center.setValue(c.center_hz / 1e6)
        self.rate.fill([(rate_text(r), r) for r in SAMPLE_RATES], c.sample_rate)
        self.rate.setToolTip(tr("rate.tip", bits=adc_bits(adc_plan(c.sample_rate)[0])))
        self.bandwidth.fill([(tr("bandwidth.auto"), 0), *((f"{b} kHz", b) for b in bandwidth_choices(c.sample_rate))], c.bandwidth_khz)
        self.lna.fill([(f"{k}   (−{r} dB)", k) for k, r in enumerate(lna_steps(c.center_hz))], c.lna_state)
        self.agc.select(c.agc)
        self.ifgr.setValue(c.if_gain_reduction_db)
        self.ifgr_value.setText(f"{c.if_gain_reduction_db} dB")
        low, high = setpoint_range(adc_plan(c.sample_rate)[0])
        self.setpoint.setRange(low, high)
        self.setpoint.setValue(c.agc_setpoint_dbfs)
        if not self.ppm.hasFocus():
            self.ppm.setValue(c.ppm)
        self.rf_notch.setChecked(c.rf_notch)
        self.dab_notch.setChecked(c.dab_notch)
        self.ifgr.setEnabled(c.agc == "OFF")
        self.setpoint.setEnabled(c.agc != "OFF")
        for b in blocked:
            b.unblock()

    def _receiver_changed(self, *_):
        rate = self.rate.currentData()
        center = self.center.value() * 1e6
        bandwidth = self.bandwidth.currentData()
        self.session.set_receiver(replace(
            self.session.receiver, center_hz=center, sample_rate=rate, bandwidth_khz=bandwidth if bandwidth in bandwidth_choices(rate) else 0,
            lna_state=min(self.lna.currentData(), len(lna_steps(center)) - 1), agc=self.agc.currentData(), if_gain_reduction_db=self.ifgr.value(),
            agc_setpoint_dbfs=self.setpoint.value(), ppm=self.ppm.value(), rf_notch=self.rf_notch.isChecked(), dab_notch=self.dab_notch.isChecked()))  # fmt: skip
        self._show_receiver()

    def _analysis_changed(self, *_):
        span = self.spectrum.cursor_range() if self.cursors_on.isChecked() and self.cursors_limit.isChecked() and self.frame else None
        self.session.set_analysis(replace(
            self.session.analysis, fft_size=self.fft.currentData(), window=self.window_.currentData(), averages=self.averages.value(),
            overlap=self.overlap.currentData(), span_hz=span))  # fmt: skip

    def _hold_toggled(self, on: bool):
        self.spectrum.show_hold = on
        self.spectrum.draw()

    def _levels_changed(self, *_):
        self.spectrum.set_levels(self.top.value(), self.span.value())
        self.waterfall.set_levels(self.top.value(), self.span.value())

    def fit_levels(self) -> None:
        if self.frame:
            m = self.frame.measurements
            top = 5 * round((max(m.peak_db, m.noise_floor_db + 30) + 10) / 5)
            self.top.setValue(top)
            self.span.setValue(max(40, top - 5 * round((m.noise_floor_db - 15) / 5)))

    # ---- cursors and markers
    def _cursors_toggled(self, on: bool):
        for c in self.spectrum.cursors:
            c.setVisible(on)
        self.cursors_limit.setEnabled(on)
        self._cursors_changed()

    def _cursors_changed(self, *_):
        self._show_cursors()
        wanted = self.spectrum.cursor_range() if self.cursors_on.isChecked() and self.cursors_limit.isChecked() and self.frame else None
        if wanted != self.session.analysis.span_hz:
            self._analysis_changed()

    def add_marker(self, hz: float) -> None:
        if len(self._markers) < MAX_MARKERS:
            self._markers.append(hz)
            self._show_markers()

    def marker_at_peak(self) -> None:
        if self.frame:
            self.add_marker(measure.marker_to_peak(self.frame).frequency_hz)

    def clear_markers(self) -> None:
        self._markers.clear()
        self._show_markers()

    # ---- results
    def _on_spectrum(self, frame: SpectrumFrame):
        self.frame, self._last_frame_at = frame, time.perf_counter()
        self._shown += 1
        self.spectrum.show_frame(frame)
        self._show_measurements()
        self._update_label()

    def _show_measurements(self):
        f = self.frame
        if f is None:
            return
        m, r, t = f.meta, f.measurements, self.results
        t.set("m.peak", mhz(r.peak_hz))
        t.set("m.level", f"{r.peak_db:.2f} dBFS")
        t.set("m.snr", f"{r.peak_db - r.noise_floor_db:.1f} dB")
        t.set("m.noise", f"{r.noise_floor_db:.1f} dBFS")
        t.set("m.density", f"{r.noise_density_db:.1f} dBFS/Hz")
        t.set("m.total", f"{r.total_power_db:.2f} dBFS")
        t.set("m.obw", width_text(r.obw_hz) if r.obw_hz is not None else tr("m.obw.none"))
        t.set("m.rbw", width_text(m.rbw_hz))
        t.set("m.gain", "–" if m.gain_reduction_db is None else f"{m.gain_reduction_db:g} dB / {m.lna_state}")
        t.set("m.system", "–" if m.system_gain_db is None else f"{m.system_gain_db:.1f} dB")
        flags = [tr(f"flag.{name}") for name in ("overload", "clipping", "incomplete") if getattr(m, name)]
        t.set("m.flags", ", ".join(flags) or tr("flag.none"), theme.WARNING if flags else theme.INK)
        self._show_cursors()
        self._show_markers()

    def _show_cursors(self):
        t = self.cursor_table
        c = measure.cursors(self.frame, *self.spectrum.cursor_range()) if self.frame and self.cursors_on.isChecked() else None
        if c is None:
            t.clear()
            if not self.cursors_on.isChecked():
                t.set("c.a", tr("c.off"), theme.INK_3)
            return
        t.set("c.a", f"{mhz(c.low.frequency_hz)}\n{c.low.level_db:.2f} dBFS")
        t.set("c.b", f"{mhz(c.high.frequency_hz)}\n{c.high.level_db:.2f} dBFS")
        t.set("c.delta", f"{width_text(c.delta_hz)}\n{c.delta_db:+.2f} dB")
        t.set("c.power", f"{c.band_power_db:.2f} dBFS")

    def _show_markers(self):
        readings = [(hz, measure.marker(self.frame, hz) if self.frame else None) for hz in self._markers]
        self.marker_text.setText("\n".join(f"\u2066{k}  {mhz(hz)}  " + (f"{r.level_db:7.2f} dBFS" if r else tr("marker.outside") if self.frame else "–") + "\u2069"
                                           for k, (hz, r) in enumerate(readings, 1)))  # fmt: skip
        self.marker_text.setVisible(bool(readings))
        self.spectrum.set_markers([(hz, r.level_db if r else None) for hz, r in readings])

    # ---- status
    def _on_status(self, status: Status):
        if status.state is State.STREAMING:
            self._show_receiver()
            a = status.analysis
            self.fft.select(a.fft_size)
            if self.message.property("severity") == "ERROR":
                self.message.hide()
        if status.driver:
            self.system.set("p.driver", f"{status.driver.name} {status.driver.api_version}")
        self._show_state(status)
        self._update_label()

    def _show_state(self, status: Status):
        text = tr(f"state.{status.state}", n=status.reconnect_attempts) if status.state is State.RECONNECTING else tr(f"state.{status.state}")
        if status.device:
            text += f"  ·  \u2066{status.device.model} {status.device.serial}\u2069"
        if status.recording:
            text += f"  ·  ● {tr('recording')}"
        self.state.setText(text)
        colour = {State.STREAMING: theme.INK_2, State.STOPPED: theme.INK_2, State.STARTING: theme.INK}.get(status.state, theme.ERROR)
        self.state.setStyleSheet(f"color: {colour}; padding: 0 8px;")
        running = self.session.running
        self.go.setText(tr("stop" if running else "start"))
        self.go.setProperty("running", running)
        self.go.style().unpolish(self.go)
        self.go.style().polish(self.go)

    def _update_label(self):
        """What the picture shows: which source, and whether it is current."""
        status, f = self.session.status, self.frame
        current = f is not None and status.state is State.STREAMING and time.perf_counter() - self._last_frame_at < STALE_S
        if current and f.meta.source is Source.LIVE_RF:
            text, source = tr("badge.live"), "LIVE RF"
        elif current and f.meta.source is Source.REPLAY:
            text, source = tr("badge.replay", origin=f.meta.origin), "REPLAY"
        elif current:
            text, source = tr("badge.sim"), "SIMULATION"
        else:
            text, source = tr("badge.none", source=status.source), ""
        if (text, source) == self._label:
            return
        self._label = (text, source)
        back, ink = theme.SOURCES[source]
        self.badge.setText(text)
        self.badge.setStyleSheet(f"background: {back}; color: {ink}; padding: 5px 12px; border-radius: 3px; font-weight: 700;")
        mark = text
        if not current and f is not None:
            mark = f"{f.meta.source} · " + tr("stale", time=time.strftime("%H:%M:%S", time.localtime(f.meta.time_utc)))
        for plot in (self.spectrum, self.waterfall):
            plot.set_mark(mark, source)
        self.spectrum.dim(not current)
        self.source_label_changed.emit(text, source)

    def _on_notification(self, n: Notification):
        self._messages = [*self._messages[-199:], n]
        self._write(n)
        if n.severity is not Severity.INFO or n.code in ("RECORDING_SAVED", "SETTINGS_ADJUSTED", "RECONNECTED"):
            colour = {Severity.ERROR: theme.ERROR, Severity.WARNING: theme.WARNING}.get(n.severity, theme.ACCENT)
            self.message.setText(rich(n))
            self.message.setProperty("severity", str(n.severity))
            self.message.setStyleSheet(f"background: {theme.RAISED}; color: {theme.INK}; border-left: 4px solid {colour}; padding: 7px 10px;")
            self.message.show()

    def _write(self, n: Notification):
        clock = time.strftime("%H:%M:%S", time.localtime(n.time_utc))
        self.log.appendPlainText(f"{clock}  {n.code}\n{explain(n, tr.language)}" + (f"\n\u2066[{n.detail}]\u2069" if n.detail else "") + "\n")
        self.log.moveCursor(QTextCursor.MoveOperation.End)

    def _on_performance(self, p: Performance):
        before, self.last_performance = self.last_performance, p
        shown = (self._shown - self._shown_before) / (p.time_utc - before.time_utc) if p.time_utc > before.time_utc > 0 else 0.0
        self._shown_before = self._shown
        t = self.system
        t.set("p.rate", f"{p.measured_rate / 1e6:.4f} MS/s")
        t.set("p.received", f"{p.samples_received:,}")
        t.set("p.lost", f"{p.lost_before_host:,} / {p.lost_buffer_full:,}", theme.ERROR if p.lost else theme.INK)
        t.set("p.skipped", f"{p.skipped_analysis:,} / {p.discarded_settling:,}", theme.WARNING if p.skipped_analysis else theme.INK)
        t.set("p.buffer", f"{100 * p.buffer_fill:.1f} % / {100 * p.buffer_peak:.1f} %")
        t.set("p.callback", f"{p.callback_mean_us:.0f} µs / {p.callback_max_us:.0f} µs")
        t.set("p.work", f"{p.processing_mean_ms:.1f} / {p.processing_p95_ms:.1f} / {p.processing_max_ms:.1f} ms")
        t.set("p.latency", f"{p.latency_mean_ms:.1f} / {p.latency_max_ms:.1f} ms")
        t.set("p.frames", f"{p.frame_rate:.1f} / {shown:.1f}")
        t.set("p.cpu", f"{p.engine_cpu_percent:.0f} % / {self._cpu.percent():.0f} %")
        t.set("p.memory", f"{p.engine_memory_mb:.0f} MB / {memory_mb():.0f} MB")

    # ---- files
    def save_csv(self, path: str) -> None:
        f = self.frame
        if f is None:
            raise ValueError(tr("no.frame"))
        m = f.meta
        with open(path, "w", newline="", encoding="utf-8") as out:
            for key, value in (("source", m.source), ("origin", m.origin), ("device", m.device), ("utc", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(m.time_utc))),
                               ("unit", m.unit), ("calibrated", m.calibrated), ("center_hz", m.center_hz), ("sample_rate", m.sample_rate), ("window", m.window),
                               ("rbw_hz", m.rbw_hz), ("averages", m.averages), ("incomplete", m.incomplete), ("overload", m.overload)):  # fmt: skip
                out.write(f"# {key}: {value}\n")
            w = csv.writer(out)
            w.writerow(("frequency_hz", "level_dbfs", "peak_hold_dbfs"))
            w.writerows((f"{hz:.3f}", f"{a:.3f}", f"{b:.3f}") for hz, a, b in zip(m.frequencies(), f.trace_db, f.peak_hold_db, strict=True))

    def report(self) -> dict:
        """What someone needs who looks into a problem: versions, settings, counters and messages, no measured data."""
        s = self.session.status
        return {"application": __version__, "contract": CONTRACT_VERSION, "system": platform.platform(), "processor": platform.processor(), "status": asdict(s),
                "performance": asdict(self.last_performance), "messages": [asdict(n) for n in self._messages]}  # fmt: skip

    def save_report(self, path: str) -> None:
        Path(path).write_text(json.dumps(self.report(), indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")

    # ---- remembering
    def settings(self) -> dict:
        return {"receiver": asdict(self.session.receiver), "analysis": {**asdict(self.session.analysis), "span_hz": None}, "top": self.top.value(), "range": self.span.value(),
                "hold": self.hold.isChecked(), "language": tr.language}  # fmt: skip

    def restore(self, saved: dict) -> None:
        """Settings from the last time. Anything unusable is left out. The source is always LIVE RF, stopped."""
        for name, apply in (("receiver", self.session.set_receiver), ("analysis", self.session.set_analysis)):
            present = getattr(self.session, name)
            values = saved.get(name) if isinstance(saved.get(name), dict) else {}
            good = {k: v for k, v in values.items() if k in present.__dataclass_fields__ and type(v) in (type(getattr(present, k)), int) and not isinstance(v, bool) ^ isinstance(getattr(present, k), bool)}
            apply(replace(present, **good))
        r, a = self.session.receiver, self.session.analysis
        if r.sample_rate not in SAMPLE_RATES or r.agc not in AGC_MODES:
            self.session.set_receiver(replace(r, sample_rate=2e6, agc="OFF"))
        self.session.flush()
        self.fft.select(a.fft_size)
        self.window_.select(a.window)
        self.overlap.select(a.overlap)
        with QSignalBlocker(self.averages):
            self.averages.setValue(a.averages)
        with contextlib.suppress(TypeError, ValueError):
            self.top.setValue(int(saved.get("top", -20)))
            self.span.setValue(int(saved.get("range", 100)))
        self.hold.setChecked(bool(saved.get("hold", True)))
        tr.set(saved.get("language", tr.language))
        self._show_receiver()
