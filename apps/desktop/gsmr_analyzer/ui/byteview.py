"""Hex, binary and ASCII views of a demo frame, with a selection that is shared by all views."""

from __future__ import annotations

from PySide6.QtCore import QObject, QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFontMetricsF, QGuiApplication, QKeySequence, QPainter
from PySide6.QtWidgets import QAbstractScrollArea

from ..core.events import Event
from ..core.wire import Decoded, Field
from . import theme
from .lang import tr


class ByteSelection(QObject):
    """The inspected event and the selected field or bytes."""

    event_changed = Signal()
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.event: Event | None = None
        self.decoded: Decoded | None = None
        self.field: Field | None = None
        self.range = (0, 0)  # first byte, end

    def set_event(self, event: Event | None) -> None:
        self.event = event
        self.decoded = event.decoded() if event else None
        self.field, self.range = None, (0, 0)
        self.event_changed.emit()

    def set_field(self, field: Field | None) -> None:
        if field is not self.field or field and self.range != (field.offset, field.end):
            self.field = field
            self.range = (field.offset, field.end) if field else (0, 0)
            self.changed.emit()

    def set_bytes(self, first: int, last: int) -> None:
        """Select bytes. The smallest field that contains all of them becomes the selected field."""
        first, last = min(first, last), max(first, last)
        best = None
        if self.decoded:
            for f in self.decoded.walk():
                if f.offset <= first and last < f.end and (best is None or f.length <= best.length):
                    best = f
        if (first, last + 1) != self.range or best is not self.field:
            self.field, self.range = best, (first, last + 1)
            self.changed.emit()


class ByteView(QAbstractScrollArea):
    """``mode`` is hex, bin or ascii. The hex mode has an ASCII column."""

    PER_ROW = {"hex": 16, "bin": 8, "ascii": 32}
    CELL = {"hex": 3, "bin": 9, "ascii": 1}

    def __init__(self, mode: str, selection: ByteSelection):
        super().__init__()
        self.mode, self.selection = mode, selection
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFont(theme.mono_font(9.5))
        self.setMinimumSize(80, 40)
        self._anchor = 0
        self._per_row = self.PER_ROW[mode]
        selection.event_changed.connect(self._event)
        selection.changed.connect(self._selection)
        self._measure()

    def _measure(self):
        metrics = QFontMetricsF(self.font())
        self._w, self._h = metrics.horizontalAdvance("0"), round(metrics.height() * 1.15)
        self._ascent = metrics.ascent()

    @property
    def _raw(self) -> bytes:
        return self.selection.event.raw if self.selection.event else b""

    def _event(self):
        self._layout()
        self.verticalScrollBar().setValue(0)
        self.viewport().update()

    def _selection(self):
        first, end = self.selection.range
        if end > first:
            row = first // self._per_row
            top, page = self.verticalScrollBar().value(), max(1, self.viewport().height() // self._h - 1)
            if not top <= row < top + page:
                self.verticalScrollBar().setValue(row)
        self.viewport().update()

    def _columns(self, per_row: int) -> float:
        width = 6 + per_row * self.CELL[self.mode]
        return width + (2 + per_row if self.mode == "hex" else 0)

    def _layout(self):
        per_row = self.PER_ROW[self.mode]
        while per_row > 4 and self._columns(per_row) * self._w + 10 > self.viewport().width():
            per_row //= 2
        self._per_row = per_row
        rows = -(-len(self._raw) // per_row)
        page = max(1, self.viewport().height() // self._h - 1)  # one line is the ruler
        self.verticalScrollBar().setPageStep(page)
        self.verticalScrollBar().setRange(0, max(0, rows - page))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._layout()

    def _cell(self, i: int) -> QRect:
        row, col = divmod(i, self._per_row)
        n = self.CELL[self.mode]
        x = 5 + (6 + col * n) * self._w
        width = (n - 1 if n > 1 else 1) * self._w
        return QRect(round(x), (row - self.verticalScrollBar().value() + 1) * self._h, round(width), self._h)

    def _gutter(self, i: int) -> QRect:
        row, col = divmod(i, self._per_row)
        x = 5 + (6 + self._per_row * 3 + 1 + col) * self._w
        return QRect(round(x), (row - self.verticalScrollBar().value() + 1) * self._h, round(self._w), self._h)

    def byte_at(self, point: QPoint) -> int | None:
        for i in range(len(self._raw)):
            if self._cell(i).adjusted(-3, 0, 3, 0).contains(point) or self.mode == "hex" and self._gutter(i).contains(point):
                return i
        return None

    def cell_center(self, i: int) -> QPoint:
        return self._cell(i).center()

    def paintEvent(self, _event):
        painter = QPainter(self.viewport())
        painter.fillRect(self.viewport().rect(), QColor(theme.PANEL))
        raw = self._raw
        if not raw:
            painter.setPen(QColor(theme.INK_3))
            painter.setFont(theme.ui_font())
            painter.drawText(self.viewport().rect(), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, tr("bytes.none"))
            return
        first, end = self.selection.range
        bad = [False] * len(raw)
        for f in self.selection.decoded.walk():
            if not f.valid and not f.children:
                bad[f.offset : f.end] = [True] * f.length
        ink, dim, warn, back = QColor(theme.INK), QColor(theme.INK_3), QColor(theme.STATUS["ERROR"]), QColor(theme.ACCENT)
        painter.setPen(dim)
        base = self._ascent + (self._h - self._ascent) / 4
        n = self.CELL[self.mode]
        for col in range(0, self._per_row, 1 if n > 1 else 8):
            painter.drawText(round(5 + (6 + col * n) * self._w), round(base), f"{col:02X}")
        top = self.verticalScrollBar().value()
        last = min(len(raw), (top + self.viewport().height() // self._h + 1) * self._per_row)
        for i in range(top * self._per_row, last):
            cell, value = self._cell(i), raw[i]
            if i % self._per_row == 0:
                painter.setPen(dim)
                painter.drawText(5, round(cell.y() + base), f"{i:04X}")
            chosen = first <= i < end
            char = chr(value) if 32 <= value < 127 else "·"
            if chosen:
                grow = round(self._w) if i + 1 < end and (i + 1) % self._per_row and n > 1 else 0
                painter.fillRect(cell.adjusted(0, 0, grow, 0), back)
            painter.setPen(QColor("#ffffff") if chosen else warn if bad[i] else ink if self.mode != "ascii" or char != "·" else dim)
            shown = f"{value:02X}" if self.mode == "hex" else f"{value:08b}" if self.mode == "bin" else char
            painter.drawText(cell.x(), round(cell.y() + base), shown)
            if bad[i]:  # underlined as well, so that the mark does not depend on colour
                painter.drawLine(cell.x(), cell.bottom(), cell.right(), cell.bottom())
            if self.mode == "hex":
                gutter = self._gutter(i)
                if chosen:
                    painter.fillRect(gutter, back)
                painter.setPen(QColor("#ffffff") if chosen else dim if char == "·" else ink)
                painter.drawText(gutter.x(), round(gutter.y() + base), char)

    # ---- input
    def mousePressEvent(self, event):
        i = self.byte_at(event.position().toPoint())
        if i is not None:
            if not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                self._anchor = i
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                self.selection.set_bytes(self._anchor, i)
            else:
                self.selection.set_field(self.selection.decoded.field_at(i))

    def mouseMoveEvent(self, event):
        i = self.byte_at(event.position().toPoint())
        if i is not None and i != self._anchor and event.buttons() & Qt.MouseButton.LeftButton:
            self.selection.set_bytes(self._anchor, i)

    def keyPressEvent(self, event):
        steps = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1, Qt.Key.Key_Up: -self._per_row, Qt.Key.Key_Down: self._per_row}
        if event.matches(QKeySequence.StandardKey.Copy):
            first, end = self.selection.range
            part = self._raw[first:end] or self._raw
            text = {"hex": part.hex(" ").upper(), "bin": " ".join(f"{b:08b}" for b in part)}
            QGuiApplication.clipboard().setText(text.get(self.mode) or "".join(chr(b) if 32 <= b < 127 else "." for b in part))
        elif event.key() in steps and self._raw:
            i = min(max(self._anchor + steps[event.key()], 0), len(self._raw) - 1)
            self._anchor = i
            self.selection.set_bytes(i, i)
        else:
            super().keyPressEvent(event)

    def sizeHint(self):
        return QSize(420, 140)
