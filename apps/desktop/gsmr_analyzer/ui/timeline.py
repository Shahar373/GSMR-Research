"""Timeline with one lane per demo layer, and the replay controls."""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFontMetrics, QPainter
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QSizePolicy, QSlider, QToolButton, QVBoxLayout, QWidget

from ..core.catalogue import LAYERS
from ..core.events import format_time, parse_time
from . import theme
from .lang import tr
from .session import RUNNING, SPEEDS, Session

LIVE_WINDOW_MS = 60_000


class Lanes(QWidget):
    MARGIN, RULER = 70, 16

    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.setMinimumSize(160, 74)
        self.setMouseTracking(True)
        self._size = 0
        self._t = np.zeros(4096, np.int64)
        self._lane = np.zeros(4096, np.int8)
        self._bad = np.zeros(4096, bool)
        self._index = {k: i for i, k in enumerate(LAYERS)}
        self._timer = QTimer(self, interval=100, singleShot=True)
        self._timer.timeout.connect(self.update)
        session.reset.connect(self._reset)
        session.added.connect(self._add)
        session.trimmed.connect(self._trim)
        session.time_changed.connect(lambda _: self._timer.isActive() or self._timer.start())
        session.selected.connect(lambda _: self._timer.isActive() or self._timer.start())

    def _reset(self):
        self._size = 0
        self._add(self.session.events)
        self.update()

    def _add(self, events):
        need = self._size + len(events)
        if need > len(self._t):
            grow = max(need, 2 * len(self._t))
            for name in ("_t", "_lane", "_bad"):
                old = getattr(self, name)
                new = np.zeros(grow, old.dtype)
                new[: self._size] = old[: self._size]
                setattr(self, name, new)
        if events:
            part = slice(self._size, need)
            self._t[part] = [e.t_ms for e in events]
            self._lane[part] = [self._index[e.layer] for e in events]
            self._bad[part] = [e.status != "OK" for e in events]
            self._size = need

    def _trim(self, n: int):
        for a in (self._t, self._lane, self._bad):
            a[: self._size - n] = a[n : self._size].copy()
        self._size -= n

    def window(self) -> tuple[float, float]:
        if not self.session.live:
            first, last = self.session.span
            return first, max(last, first + 1000)
        end = max(self.session.t_ms, LIVE_WINDOW_MS)
        return end - LIVE_WINDOW_MS, end

    def _x(self, t: float) -> float:
        start, end = self.window()
        return self.MARGIN + (t - start) / (end - start) * (self.width() - self.MARGIN - 8)

    def time_at(self, x: float) -> float:
        start, end = self.window()
        return start + (x - self.MARGIN) / max(1, self.width() - self.MARGIN - 8) * (end - start)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(theme.PANEL))
        painter.setFont(theme.mono_font(8))
        start, end = self.window()
        width, height = self.width() - self.MARGIN - 8, (self.height() - self.RULER) / len(LAYERS)
        bins = max(1, width // 3)
        a, b = np.searchsorted(self._t[: self._size], (start, end + 1))
        t, lane, bad = self._t[a:b], self._lane[a:b], self._bad[a:b]
        for i in range(1, len(LAYERS), 2):
            painter.fillRect(QRectF(0, i * height, self.width(), height), QColor("#1e242c"))
        self._ruler(painter, start, end)
        for i, name in enumerate(LAYERS):
            y = i * height
            painter.setPen(QColor(theme.INK_2))
            painter.drawText(QRectF(6, y, self.MARGIN - 8, height), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, name)
            for mask, colour, part in ((lane == i, theme.ACCENT, 1.0), ((lane == i) & bad, theme.STATUS["ERROR"], 0.45)):
                counts, _ = np.histogram(t[mask], bins=bins, range=(start, end))
                top = counts.max(initial=0)
                for k in np.flatnonzero(counts):
                    full = (height - 4) * part
                    h = full * (0.35 + 0.65 * counts[k] / top)
                    painter.fillRect(QRectF(self.MARGIN + k * width / bins, y + height - 2 - h, max(1.0, width / bins - 1), h), QColor(colour))
        painter.setPen(QColor(theme.STATUS["WARNING"]))
        x = self._x(self.session.t_ms)
        if not self.session.live:
            painter.drawLine(round(x), 0, round(x), self.height() - self.RULER)
        event = self.session.current
        if event is not None and start <= event.t_ms <= end:
            painter.setPen(QColor(theme.INK))
            x = round(self._x(event.t_ms))
            painter.drawLine(x, 0, x, self.height() - self.RULER)

    def _ruler(self, painter, start, end):
        y = self.height() - self.RULER
        span = end - start
        step = next((s for s in (1e3, 2e3, 5e3, 1e4, 3e4, 6e4, 3e5, 6e5, 1.8e6, 3.6e6) if span / s <= max(2, self.width() / 95)), span)
        t = np.ceil(start / step) * step
        while t <= end:
            x = self._x(t)
            painter.setPen(QColor(theme.LINE))
            painter.drawLine(round(x), 0, round(x), y)
            painter.setPen(QColor(theme.INK_2))
            painter.drawText(QRectF(min(x - 35, self.width() - 66), y, 70, self.RULER), Qt.AlignmentFlag.AlignCenter, format_time(t)[:-4])
            t += step

    def mousePressEvent(self, event):
        self._go(event.position().x())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._go(event.position().x())
        else:
            self.setToolTip(format_time(max(0, self.time_at(event.position().x()))))

    def _go(self, x):
        t = self.time_at(x)
        if not self.session.live:
            self.session.seek(t)
        elif self._size:
            i = int(np.clip(np.searchsorted(self._t[: self._size], t), 0, self._size - 1))
            self.session.select(self.session.events[i])

    def sizeHint(self):
        return QSize(500, 130)


class ReplayBar(QWidget):
    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        row = QHBoxLayout(self)
        row.setContentsMargins(5, 3, 5, 3)
        row.setSpacing(3)
        self.buttons = {}
        for name, icon, action in (("previous", "previous", lambda: session.step(-1)), ("play", "play", self._play),
                                   ("stop", "stop", session.stop), ("next", "next", lambda: session.step(1))):  # fmt: skip
            button = QToolButton()
            button.setIcon(theme.icon(icon))
            button.clicked.connect(action)
            self.buttons[name] = button
            row.addWidget(button)
        self._icons = theme.icon("play"), theme.icon("pause")
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimumWidth(60)
        self.slider.valueChanged.connect(lambda v: self._quiet or session.seek(session.span[0] + v * self._unit))
        row.addWidget(self.slider, 1)
        self.time = QLineEdit()
        self.time.setFont(theme.mono_font())
        self.time.setFixedWidth(QFontMetrics(self.time.font()).horizontalAdvance("00:00:00.000") + 20)
        self.time.returnPressed.connect(self._jump)
        self.total = QLabel()
        self.total.setFont(theme.mono_font())
        self.speed = QComboBox()
        for s in SPEEDS:
            self.speed.addItem(f"{s:g}x", s)
        self.speed.currentIndexChanged.connect(lambda: self._quiet or session.set_speed(self.speed.currentData()))
        for w in (self.time, self.total, self.speed):
            row.addWidget(w)
        self._quiet = False
        self._unit = 1  # ms per step of the slider, which has 31 bits
        session.state_changed.connect(self.load)
        session.time_changed.connect(self._time)
        tr.changed.connect(self.retranslate)
        self.retranslate()
        self.load()

    def retranslate(self):
        for name, button in self.buttons.items():
            button.setToolTip(tr(f"replay.{name}"))
            button.setAccessibleName(tr(f"replay.{name}"))
        self.time.setToolTip(tr("replay.seek"))
        self.speed.setToolTip(tr("controls.speed"))
        self.slider.setAccessibleName(tr("replay.seek"))

    def load(self):
        self._quiet = True
        first, last = self.session.span
        length = max(last - first, 0)
        self._unit = length // 1_000_000_000 + 1
        self.slider.setRange(0, length // self._unit)
        self.slider.setPageStep(max(1, length // self._unit // 20))
        self.total.setText(f"/ {format_time(last)}")
        self.speed.setCurrentIndex(SPEEDS.index(self.session.speed))
        self.buttons["play"].setIcon(self._icons[self.session.state == RUNNING])
        self._quiet = False
        self._time(self.session.t_ms)

    def _time(self, t):
        if self.session.live:
            return
        self._quiet = True
        self.slider.setValue(int(t - self.session.span[0]) // self._unit)
        if not self.time.hasFocus() or self.session.state == RUNNING:
            self.time.setText(format_time(t))
        self._quiet = False

    def _play(self):
        self.session.pause() if self.session.state == RUNNING else self.session.start()

    def _jump(self):
        try:
            self.session.seek(parse_time(self.time.text()))
            self.time.setStyleSheet("")
        except ValueError:
            self.time.setStyleSheet(f"border-color: {theme.STATUS['ERROR']};")


class TimelinePanel(QWidget):
    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        self.lanes, self.bar = Lanes(session), ReplayBar(session)
        self.lanes.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.bar)
        layout.addWidget(self.lanes, 1)
        session.state_changed.connect(self._mode)
        session.reset.connect(self._mode)
        self._mode()

    def _mode(self):
        self.bar.setVisible(not self.session.live)
        self.bar.load()
