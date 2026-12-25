"""Experiment history and the comparison of two experiments."""

from __future__ import annotations

import pyqtgraph as pg
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)  # fmt: skip

from ..core.events import format_time
from ..core.stats import Comparison, compare
from ..storage.service import StorageService
from . import theme
from .dialogs import ask_name, ask_text, labelled, message
from .lang import tr

COLUMNS = ("name", "scenario", "created", "events", "duration", "state", "notes")
LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter


class HistoryWindow(QDialog):
    open_requested = Signal(int)
    deleted = Signal(int)
    changed = Signal()

    def __init__(self, parent, storage: StorageService):
        super().__init__(parent)
        self.storage = storage
        self.rows: list[dict] = []
        self.busy_id = None  # the experiment that is being recorded cannot be deleted
        self.resize(900, 460)
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(22)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for i, w in enumerate((230, 130, 140, 70, 90, 90)):
            self.table.setColumnWidth(i, w)
        self.empty = QLabel()
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setWordWrap(True)
        self.buttons = {}
        row = QHBoxLayout()
        for key, action in (("open", self.open), ("rename", self.rename), ("notes", self.notes), ("compare", self.compare), ("delete", self.delete)):
            button = QPushButton()
            button.setAutoDefault(key == "open")
            button.clicked.connect(action)
            self.buttons[key] = button
            row.addWidget(button)
        row.addStretch(1)
        layout = QVBoxLayout(self)
        layout.addWidget(self.search)
        layout.addWidget(self.empty)
        layout.addWidget(self.table, 1)
        layout.addLayout(row)
        self._delay = QTimer(self, interval=200, singleShot=True)
        self._delay.timeout.connect(self.refresh)
        self.search.textChanged.connect(lambda: self._delay.start())
        self.table.itemSelectionChanged.connect(self._enable)
        self.table.doubleClicked.connect(lambda _: self.open())
        tr.changed.connect(self.retranslate)
        self.retranslate()

    def retranslate(self):
        self.setLayoutDirection(tr.direction)
        self.setWindowTitle(tr("history.title"))
        self.search.setPlaceholderText(tr("history.search"))
        self.table.setHorizontalHeaderLabels([tr(f"history.{c}") for c in COLUMNS])
        for key, button in self.buttons.items():
            button.setText(tr(f"history.{key}" if key != "notes" else "history.edit_notes"))
        self._fill()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def refresh(self) -> None:
        text = self.search.text()
        self.storage.run(lambda store: store.experiments(text), self._loaded)

    def _loaded(self, rows):
        keep = self.selected_ids()
        self.rows = rows
        self._fill()
        self.table.clearSelection()
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        for i, r in enumerate(rows):
            if r["id"] in keep:
                self.table.selectRow(i)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._enable()

    def _fill(self):
        self.table.setRowCount(len(self.rows))
        for i, r in enumerate(self.rows):
            length = (r["last_ms"] or 0) - (r["first_ms"] or 0)
            texts = (r["name"], tr(f"scenario.{r['scenario']}") if r["scenario"] else "", r["created_utc"][:16].replace("T", " "),
                     f"{r['event_count']:,}", format_time(length), tr(f"record.{r['state']}"), " ".join(r["notes"].split()))  # fmt: skip
            for j, text in enumerate(texts):
                item = QTableWidgetItem(text)
                item.setToolTip(text)
                if COLUMNS[j] in ("created", "events", "duration"):
                    item.setTextAlignment(LEFT)
                self.table.setItem(i, j, item)
        self.empty.setVisible(not self.rows)
        self.empty.setText(tr("history.no_match") if self.search.text() else tr("history.empty"))
        self._enable()

    def selected_ids(self) -> list[int]:
        return [self.rows[i.row()]["id"] for i in self.table.selectionModel().selectedRows() if i.row() < len(self.rows)]

    def _enable(self):
        chosen = self.selected_ids()
        idle = self.busy_id not in chosen
        for key in ("open", "rename", "notes", "delete"):
            self.buttons[key].setEnabled(len(chosen) == 1 and (idle or key in ("rename", "notes")))
        self.buttons["compare"].setEnabled(len(self.rows) >= 2)

    def _one(self) -> dict | None:
        ids = self.selected_ids()
        return next((r for r in self.rows if r["id"] == ids[0]), None) if len(ids) == 1 else None

    # ---- actions
    def open(self):
        r = self._one()
        if r and r["id"] != self.busy_id:
            self.open_requested.emit(r["id"])
            self.accept()

    def rename(self):
        r = self._one()
        name = ask_name(self, tr("history.rename"), r["name"]) if r else None
        if name:
            self.storage.run(lambda store: store.rename(r["id"], name), self._saved)

    def notes(self):
        r = self._one()
        text = ask_text(self, tr("history.edit_notes"), r["notes"]) if r else None
        if text is not None:
            self.storage.run(lambda store: store.set_notes(r["id"], text), self._saved)

    def _saved(self, _):
        self.changed.emit()
        self.refresh()

    def delete(self):
        r = self._one()
        if r and message(self, QMessageBox.Icon.Warning, tr("history.delete"), tr("history.confirm", name=r["name"], count=f"{r['event_count']:,}"),
                         "history.delete", "button.cancel"):  # fmt: skip
            self.storage.run(lambda store: store.delete(r["id"]), lambda _: (self.deleted.emit(r["id"]), self.refresh()))

    def compare(self):
        ids = self.selected_ids()
        window = CompareWindow(self, self.storage, self.rows, ids[:2] if len(ids) >= 2 else ids)
        window.show()


class CompareWindow(QDialog):
    def __init__(self, parent, storage: StorageService, rows: list[dict], chosen: list[int]):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setLayoutDirection(tr.direction)
        self.setWindowTitle(tr("compare.title"))
        self.resize(860, 560)
        self.storage = storage
        self.result: Comparison | None = None
        self._ticket = 0
        self.boxes = []
        choice = QHBoxLayout()
        for i, letter in enumerate("AB"):
            box = QComboBox()
            for r in rows:
                box.addItem(f"{r['name']}  ({r['event_count']:,})", r["id"])
            others = [r["id"] for r in rows if r["id"] not in chosen]
            wanted = (chosen + others)[i]
            box.setCurrentIndex(box.findData(wanted))
            box.currentIndexChanged.connect(self.run)
            self.boxes.append(box)
            choice.addLayout(labelled(tr.ltr(letter), box), 1)
        self.verdict = QLabel()
        self.verdict.setWordWrap(True)
        self.plot = pg.PlotWidget()
        self.plot.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.setMenuEnabled(False)
        self.plot.hideButtons()
        self.plot.showGrid(x=False, y=True, alpha=0.12)
        self.plot.addLegend(offset=(6, 2), labelTextColor=theme.INK_2)
        self.plot.setLabel("left", tr("stats.rate"))
        self.plot.setLabel("bottom", tr("stats.seconds"))
        self.curves = [self.plot.plot(pen=pg.mkPen(theme.DIRECTION["DL"], width=2), name="A"),
                       self.plot.plot(pen=pg.mkPen(theme.DIRECTION["UL"], width=2, style=Qt.PenStyle.DashLine), name="B")]  # fmt: skip
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([tr("compare.group"), tr("compare.item"), "A", "B", "B − A"])
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(20)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        layout = QVBoxLayout(self)
        layout.addLayout(choice)
        layout.addWidget(self.verdict)
        layout.addWidget(self.plot, 2)
        layout.addWidget(self.table, 3)
        self.run()

    def run(self):
        a, b = (box.currentData() for box in self.boxes)
        self._ticket += 1
        ticket = self._ticket
        self.verdict.setText(tr("compare.working"))

        def work(store):
            return compare(store.load(a)[1], store.load(b)[1])

        self.storage.run(work, lambda result: ticket == self._ticket and self._show(result),
                         lambda error: self.verdict.setText(f"{type(error).__name__}: {error}"))  # fmt: skip

    def _show(self, result: Comparison):
        self.result = result
        i = result.first_difference
        self.verdict.setText(tr("compare.identical") if i is None else tr("compare.differs", number=f"{i + 1:,}"))
        top = 1
        for curve, stats in zip(self.curves, (result.a, result.b)):
            start = (stats.first_ms or 0) // 1000
            x, y, _ = stats.rate_series()
            curve.setData(x[start:] - start, y[start:])
            top = max(top, y.max(initial=1))
        self.plot.setYRange(0, top * 1.35, padding=0)  # room for the legend
        rows = result.rows()
        self.table.setRowCount(len(rows))
        for r, (section, key, a, b) in enumerate(rows):
            if section == "summary":
                name = tr(f"compare.{key}")
            elif section == "status":
                name = tr(f"status.{key}")
            else:
                name = f"DEMO_{key}" if section == "message" else key
            number = "{:,.0f}" if section != "summary" or key == "total" else "{:,.2f}"
            signed = number.replace(":,", ":+,")
            texts = (tr(f"compare.{section}"), name, number.format(a), number.format(b), signed.format(b - a) if a != b else "0")
            for c, text in enumerate(texts):
                item = QTableWidgetItem(text)
                if c > 1:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)
