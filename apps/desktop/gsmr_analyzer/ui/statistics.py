"""Statistics of the buffer or of the opened experiment."""

from __future__ import annotations

import pyqtgraph as pg
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)  # fmt: skip

from ..core.catalogue import DIRECTIONS, LAYERS, STATUSES
from ..core.stats import Stats
from . import theme
from .lang import tr
from .session import LIVE, Session

KPIS = ("total", "rate", "problems", "duration")


class ShareTable(QTableWidget):
    """Counts with their share. The table is the accessible form of the numbers; no colour is needed to read it."""

    def __init__(self):
        super().__init__(0, 3)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(18)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setShowGrid(False)
        self.setAlternatingRowColors(True)
        self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.horizontalHeader().setMinimumSectionSize(20)
        self.setColumnWidth(1, 52)
        self.setColumnWidth(2, 48)
        self.setMinimumWidth(170)

    def fill(self, rows: list[tuple[str, int]], total: int) -> None:
        self.setRowCount(len(rows))
        for i, (name, count) in enumerate(rows):
            for j, text in enumerate((name, f"{count:,}", f"{100 * count / total:.1f}%" if total else "")):
                item = self.item(i, j)
                if item is None:
                    item = QTableWidgetItem()
                    if j:
                        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter)
                    self.setItem(i, j, item)
                item.setText(text)


class StatisticsPanel(QWidget):
    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        layout = QHBoxLayout(self)
        layout.setSizeConstraint(QHBoxLayout.SizeConstraint.SetNoConstraint)
        self.setMinimumSize(200, 80)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(8)
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(2)
        self.names, self.values = {}, {}
        for i, key in enumerate(KPIS):
            name, value = QLabel(), QLabel()
            name.setProperty("role", "muted")
            value.setProperty("role", "kpi")
            grid.addWidget(name, i // 2 * 2, i % 2)
            grid.addWidget(value, i // 2 * 2 + 1, i % 2)
            self.names[key], self.values[key] = name, value
        left = QVBoxLayout()
        left.addLayout(grid)
        left.addStretch(1)
        layout.addLayout(left)
        self.plot = pg.PlotWidget()
        self.plot.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.setMenuEnabled(False)
        self.plot.hideButtons()
        self.plot.showGrid(x=False, y=True, alpha=0.12)
        self.plot.setMinimumSize(140, 60)
        self.legend = self.plot.addLegend(offset=(6, 2), labelTextColor=theme.INK_2)
        self.all = self.plot.plot(pen=pg.mkPen(theme.ACCENT, width=2), name=" ")
        self.bad = self.plot.plot(pen=pg.mkPen(theme.STATUS["ERROR"], width=2, style=Qt.PenStyle.DashLine), name=" ")
        self.now = pg.InfiniteLine(angle=90, pen=pg.mkPen(theme.STATUS["WARNING"], width=1))
        self.plot.addItem(self.now, ignoreBounds=True)
        layout.addWidget(self.plot, 3)
        self.shares, self.messages = ShareTable(), ShareTable()
        layout.addWidget(self.shares, 1)
        layout.addWidget(self.messages, 2)
        self._timer = QTimer(self, interval=500)
        self._timer.timeout.connect(self._refresh)
        self._timer.start()
        self._seen = None
        session.reset.connect(self._force)
        tr.changed.connect(self.retranslate)
        self.retranslate()

    def retranslate(self):
        for key in KPIS:
            self.names[key].setText(tr(f"stats.{key}"))
        for table, key in ((self.shares, "stats.group"), (self.messages, "column.message")):
            table.setHorizontalHeaderLabels([tr(key), tr("stats.count"), "%"])
        self.legend.clear()
        self.legend.addItem(self.all, tr("stats.all"))
        self.legend.addItem(self.bad, tr("stats.bad"))
        self.plot.setLabel("bottom", tr("stats.seconds"))
        self._force()

    def _force(self):
        self._seen = None
        self._refresh()

    def _refresh(self):
        s: Stats = self.session.stats
        state = (id(s), s.total, self.session.t_ms)
        if state == self._seen or not self.isVisible() and self._seen is not None:
            return
        self._seen = state
        live = self.session.mode == LIVE
        self.values["total"].setText(f"{s.total:,}")
        self.values["rate"].setText(f"{s.mean_rate:.1f}")
        self.values["problems"].setText(f"{100 * s.problem_share:.1f}%")
        self.values["duration"].setText(f"{s.duration_s:.0f} s")
        until = int(self.session.t_ms // 1000) - 1 if live and self.session.t_ms >= 1000 else None  # the last second is incomplete
        if s.total:
            x, y, bad = s.rate_series(300 if live else None, until)
            self.all.setData(x, y)
            self.bad.setData(x, bad)
            self.plot.setYRange(0, max(1, y.max(initial=1)) * 1.35, padding=0)  # room for the legend
        else:
            self.all.setData([], [])
            self.bad.setData([], [])
        self.now.setVisible(not live)
        self.now.setValue(self.session.t_ms / 1000)
        rows = [(theme.DIRECTION_MARK[k], s.direction[k]) for k in DIRECTIONS] + [(k, s.layer[k]) for k in LAYERS]
        rows += [(f"{theme.STATUS_MARK[k]} {tr(f'status.{k}')}", s.status[k]) for k in STATUSES]
        self.shares.fill(rows, s.total)
        self.messages.fill([(f"DEMO_{k}", n) for k, n in s.message.most_common()], s.total)

    def showEvent(self, event):
        super().showEvent(event)
        self._force()

    def resizeEvent(self, event):
        """In a narrow dock the tables give way to the plot."""
        super().resizeEvent(event)
        self.messages.setVisible(self.width() >= 720)
        self.shares.setVisible(self.width() >= 440)

    def sizeHint(self):
        return QSize(420, 150)
