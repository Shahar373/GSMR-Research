"""Event monitor: a model over plain Python lists, with filtering in short slices so that the window stays responsive."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field

from PySide6.QtCore import QAbstractTableModel, QItemSelection, QItemSelectionModel, QModelIndex, QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMenu,
                               QTableView, QToolButton, QVBoxLayout, QWidget)  # fmt: skip

from ..core.catalogue import DIRECTIONS, LAYERS, STATUSES
from ..core.events import Event, format_time
from . import theme
from .lang import tr
from .session import Session

COLUMNS = ("mark", "time", "origin", "id", "direction", "layer", "category", "message", "endpoint", "status", "description")
WIDTHS = (28, 96, 104, 90, 50, 62, 92, 146, 98, 78, 60)
TECHNICAL = {"time", "origin", "id", "direction", "layer", "message", "endpoint"}  # always left to right
SLICE_S = 0.008
LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter
START = Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignVCenter


def cell_text(event: Event, column: str, marks: dict, provenance: str = "") -> str:
    """``provenance`` replaces the origin of the event, for a replay."""
    if column == "origin":
        return provenance or event.origin
    if column == "time":
        return format_time(event.t_ms)
    if column == "id":
        return event.uid
    if column == "direction":
        return theme.DIRECTION_MARK[event.direction]
    if column == "layer":
        return event.layer
    if column == "category":
        return tr(f"category.{event.category}")
    if column == "message":
        return event.name
    if column == "endpoint":
        return event.endpoint
    if column == "status":
        return f"{theme.STATUS_MARK[event.status]} {tr(f'status.{event.status}')}"
    if column == "description":
        return tr.describe(event)
    bookmark, note = marks.get(event.no, (False, ""))
    return ("★" if bookmark else "") + ("✎" if note else "")


@dataclass
class Filter:
    search: str = ""
    direction: str = ""
    layer: str = ""
    status: str = ""
    marked: bool = False
    columns: dict[str, str] = field(default_factory=dict)

    def active(self) -> bool:
        return bool(self.search or self.direction or self.layer or self.status or self.marked or self.columns)

    def predicate(self, marks: dict, provenance: str = "") -> Callable[[Event], bool]:
        search, key = self.search.casefold(), f"search-{tr.code}-{provenance}"
        columns = [(c, t.casefold()) for c, t in self.columns.items() if t]

        def accept(e: Event) -> bool:
            if self.direction and e.direction != self.direction or self.layer and e.layer != self.layer:
                return False
            if self.status and e.status != self.status or self.marked and e.no not in marks:
                return False
            if search:
                text = e.cache.get(key)
                if text is None:
                    text = e.cache[key] = "\n".join(cell_text(e, c, {}, provenance) for c in COLUMNS[1:]).casefold()
                if search not in text and search not in marks.get(e.no, (False, ""))[1].casefold():
                    return False
            return all(t in cell_text(e, c, marks, provenance).casefold() for c, t in columns)

        return accept


class EventModel(QAbstractTableModel):
    count_changed = Signal()
    busy_changed = Signal(bool)

    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        self.rows: list[Event] = []
        self.filter = Filter()
        self.frozen = False
        self.frozen_at = 0  # number of the last event before the freeze
        self.cleared_at = 0  # events up to this number were cleared from the display
        self.trimming = False  # rows leave because the buffer is full, not because the user moved the selection
        self._sort = (-1, False)
        self._scan = None
        self._resort = False
        self._timer = QTimer(self, interval=0)
        self._timer.timeout.connect(self._scan_slice)
        self._sorter = QTimer(self, interval=400, singleShot=True)
        self._sorter.timeout.connect(self._sort_rows)
        self._brush = {k: QBrush(QColor(c)) for k, c in {**theme.DIRECTION, **theme.STATUS, **theme.ORIGIN}.items()}
        self._mono = theme.mono_font()
        self._strong = QFont(theme.ui_font())
        self._strong.setBold(True)
        session.reset.connect(self._reset)
        session.added.connect(self._add)
        session.trimmed.connect(self._trim)
        session.marks_changed.connect(self._mark)
        tr.changed.connect(self.refresh)

    @property
    def provenance(self) -> str:
        return "" if self.session.live else self.session.origin

    # ---- Qt model interface
    def rowCount(self, parent=QModelIndex()):  # noqa: B008
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):  # noqa: B008
        return 0 if parent.isValid() else len(COLUMNS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return tr(f"column.{COLUMNS[section]}")
        return None

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        row, column = index.row(), COLUMNS[index.column()]
        if not 0 <= row < len(self.rows):
            return None
        event = self.rows[row]
        if role == Qt.ItemDataRole.DisplayRole:
            text = cell_text(event, column, self.session.marks, self.provenance)
            return tr.ltr(text) if column in TECHNICAL else text
        if role == Qt.ItemDataRole.ForegroundRole:
            if column == "direction":
                return self._brush[event.direction]
            if column == "status":
                return self._brush[event.status]
            if column == "origin":
                return self._brush[self.provenance or event.origin]
        elif role == Qt.ItemDataRole.FontRole:
            return self._mono if column in TECHNICAL else self._strong if column == "status" else None
        elif role == Qt.ItemDataRole.TextAlignmentRole:
            return LEFT if column in TECHNICAL else START
        elif role == Qt.ItemDataRole.ToolTipRole:
            note = self.session.marks.get(event.no, (False, ""))[1]
            return note or (tr.describe(event) if column == "description" else None)
        return None

    def sort(self, column, order=Qt.SortOrder.AscendingOrder):
        self._sort = (column, order == Qt.SortOrder.DescendingOrder)
        if COLUMNS[column] in ("time", "id") and not self._sort[1]:
            self._sort = (-1, False)
        self._sort_rows()

    # ---- content
    def _key(self):
        column, marks = COLUMNS[self._sort[0]], self.session.marks
        if self._sort[0] < 0 or column in ("time", "id"):
            return lambda e: e.no
        if column == "description":
            return tr.describe
        if column == "status":
            return lambda e: STATUSES.index(e.status)
        return lambda e: cell_text(e, column, marks, self.provenance)

    def _sort_rows(self):
        if self._scan is not None:
            return  # the scan sorts its own result
        self.layoutAboutToBeChanged.emit()  # the selection makes its persistent indexes now, so read the list afterwards
        old = self.persistentIndexList()
        events = [self.rows[i.row()] if i.row() < len(self.rows) else None for i in old]
        self.rows.sort(key=lambda e: e.no)
        self.rows.sort(key=self._key(), reverse=self._sort[1])
        wanted = {id(e) for e in events if e is not None}
        place = {id(e): i for i, e in enumerate(self.rows) if id(e) in wanted} if wanted else {}
        new = [self.index(place[id(e)], i.column()) if e is not None else QModelIndex() for i, e in zip(old, events)]
        self.changePersistentIndexList(old, new)
        self.layoutChanged.emit()

    def set_filter(self, new: Filter) -> None:
        self.filter = new
        self.refresh()

    def refresh(self) -> None:
        """Apply the filter to all events, in slices. The old rows stay visible until the result is complete."""
        self.headerDataChanged.emit(Qt.Orientation.Horizontal, 0, len(COLUMNS) - 1)
        last = self.frozen_at if self.frozen else 1 << 62
        self._scan = (iter(list(self.session.events)), [], self.filter.predicate(self.session.marks, self.provenance), self.cleared_at, last)
        self.busy_changed.emit(True)
        self._timer.start()
        self._scan_slice()

    def finish(self) -> None:
        """Complete a running scan at once."""
        while self._scan is not None:
            self._scan_slice()

    @property
    def busy(self) -> bool:
        return self._scan is not None

    def _scan_slice(self):
        if self._scan is None:
            self._timer.stop()
            return
        source, found, accept, cleared, last = self._scan
        end = time.perf_counter() + SLICE_S
        while time.perf_counter() < end:
            for _ in range(200):
                e = next(source, None)
                if e is None:
                    break
                if cleared < e.no <= last and accept(e):
                    found.append(e)
            else:
                continue
            self._timer.stop()
            self._scan = None
            if self._sort[0] >= 0:
                found.sort(key=self._key(), reverse=self._sort[1])
            self.beginResetModel()
            self.rows = found
            self.endResetModel()
            self.busy_changed.emit(False)
            self.count_changed.emit()
            return

    def _reset(self):
        self._scan, self.frozen_at, self.cleared_at = None, 0, 0
        self.beginResetModel()
        self.rows = []
        self.endResetModel()
        self.busy_changed.emit(False)
        self.count_changed.emit()
        if self.session.events:
            self.refresh()

    def _add(self, batch: list):
        if self.frozen:
            self.count_changed.emit()
            return
        accept = self.filter.predicate(self.session.marks, self.provenance)
        new = [e for e in batch if accept(e)] if self.filter.active() else batch
        if self._scan is not None:  # the scan works on a copy that ends before this batch
            self._scan = (_chain(self._scan[0], batch), *self._scan[1:])
            return
        if new:
            n = len(self.rows)
            self.beginInsertRows(QModelIndex(), n, n + len(new) - 1)
            self.rows += new
            self.endInsertRows()
            if self._sort[0] >= 0 and not self._sorter.isActive():
                self._sorter.start()
        self.count_changed.emit()

    def _trim(self, _count: int):
        if self.frozen or self._scan is not None:
            return  # the frozen picture may keep older events
        first = self.session.events[0].no if self.session.events else 1 << 62
        if self._sort[0] >= 0:
            self.beginResetModel()
            self.rows = [e for e in self.rows if e.no >= first]
            self.endResetModel()
            return
        n = 0
        while n < len(self.rows) and self.rows[n].no < first:
            n += 1
        if n:
            self.trimming = True
            self.beginRemoveRows(QModelIndex(), 0, n - 1)
            del self.rows[:n]
            self.endRemoveRows()
            self.trimming = False

    def _mark(self, _no: int):
        if self.filter.marked or self.filter.search:
            self.refresh()
        elif self.rows:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.rows) - 1, 0))

    def set_frozen(self, frozen: bool) -> None:
        self.frozen = frozen
        if frozen:
            self.frozen_at = self.session.events[-1].no if self.session.events else 0
        else:
            self.refresh()
        self.count_changed.emit()

    @property
    def waiting(self) -> int:
        """Events that arrived while the display was frozen."""
        return self.session.events[-1].no - self.frozen_at if self.frozen and self.session.events else 0

    def clear(self) -> None:
        """Empty the display. Events stay in the buffer and in a recording."""
        self.cleared_at = self.session.events[-1].no if self.session.events else 0
        self.refresh()

    def restore(self) -> None:
        self.cleared_at = 0
        self.refresh()


def _chain(first, second):
    yield from first
    yield from second


class ColumnFilters(QWidget):
    """One input under each column header, aligned with the columns."""

    changed = Signal()

    def __init__(self, view: QTableView):
        super().__init__(view.parentWidget())
        self.view = view
        self.edits = {}
        for i, column in enumerate(COLUMNS[1:], 1):
            edit = QLineEdit(self)
            edit.setClearButtonEnabled(False)
            edit.textChanged.connect(self.changed)
            if column in TECHNICAL:
                edit.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            self.edits[i] = edit
        header = view.horizontalHeader()
        header.sectionResized.connect(self.align)
        header.geometriesChanged.connect(self.align)
        header.sectionMoved.connect(self.align)
        view.horizontalScrollBar().valueChanged.connect(self.align)
        self.setFixedHeight(24)

    def texts(self) -> dict[str, str]:
        return {COLUMNS[i]: e.text() for i, e in self.edits.items() if e.text()}

    def clear(self):
        for e in self.edits.values():
            e.clear()

    def align(self, *_):
        header = self.view.horizontalHeader()
        offset = header.mapTo(self.view, QPoint(0, 0)).x()
        for i, edit in self.edits.items():
            edit.setGeometry(offset + header.sectionViewportPosition(i), 1, max(0, header.sectionSize(i) - 1), 22)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.align()

    def showEvent(self, event):
        super().showEvent(event)
        self.align()

    def retranslate(self):
        for i, edit in self.edits.items():
            edit.setPlaceholderText("…")
            edit.setToolTip(tr("filter.column", column=tr(f"column.{COLUMNS[i]}")))
            edit.setAccessibleName(edit.toolTip())


class EventPanel(QWidget):
    export_requested = Signal(str)
    note_requested = Signal(object)

    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        self.model = EventModel(session)
        self.view = view = QTableView()
        view.setModel(self.model)
        view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        view.setAlternatingRowColors(True)
        view.setShowGrid(False)
        view.setWordWrap(False)
        view.setTabKeyNavigation(False)
        view.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        view.verticalHeader().hide()
        view.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        view.verticalHeader().setDefaultSectionSize(20)
        header = view.horizontalHeader()
        header.setSectionsClickable(True)
        header.setSectionsMovable(True)
        header.setSortIndicatorShown(True)
        header.setSortIndicator(1, Qt.SortOrder.AscendingOrder)
        header.setStretchLastSection(True)
        header.setDefaultAlignment(START)
        header.setTextElideMode(Qt.TextElideMode.ElideRight)
        for i, width in enumerate(WIDTHS):
            view.setColumnWidth(i, width)
        view.setSortingEnabled(True)
        view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        view.customContextMenuRequested.connect(self._menu)
        view.selectionModel().currentRowChanged.connect(self._current)
        view.doubleClicked.connect(self._double)

        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(90)
        self.combos: dict[str, QComboBox] = {}
        self.row1 = row = QHBoxLayout()
        row.setContentsMargins(5, 4, 5, 3)
        row.setSpacing(4)
        row.addWidget(self.search, 1)
        for name, values in (("direction", DIRECTIONS), ("layer", LAYERS), ("status", STATUSES)):
            box = QComboBox()
            box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
            box.setMinimumWidth(56)
            for value in ("", *values):
                box.addItem("", value)
            box.currentIndexChanged.connect(self._filter)
            self.combos[name] = box
            row.addWidget(box)
        self.buttons: dict[str, QToolButton] = {}
        for name, checkable in (("bookmark", True), ("filter", True), ("scroll", True), ("freeze", True), ("clear", False), ("export", False)):
            button = QToolButton()
            button.setIcon(theme.icon(name))
            button.setCheckable(checkable)
            self.buttons[name] = button
            row.addWidget(button)
        self.info = QLabel()
        self.info.setProperty("role", "muted")
        self.info.setMinimumWidth(1)
        self.column_filters = ColumnFilters(view)
        self.column_filters.hide()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(row)
        layout.addWidget(self.column_filters)
        layout.addWidget(view, 1)
        row.addWidget(self.info)

        self._delay = QTimer(self, interval=180, singleShot=True)
        self._delay.timeout.connect(self._filter)
        self.search.textChanged.connect(lambda: self._delay.start())
        self.column_filters.changed.connect(lambda: self._delay.start())
        self.buttons["bookmark"].toggled.connect(self._filter)
        self.buttons["filter"].toggled.connect(self._toggle_columns)
        self.buttons["scroll"].setChecked(True)
        self.buttons["scroll"].toggled.connect(lambda on: on and self.view.scrollToBottom())
        self.buttons["freeze"].toggled.connect(self.model.set_frozen)
        self.buttons["clear"].clicked.connect(self._clear)
        self.buttons["export"].clicked.connect(self._export_menu)
        self.model.count_changed.connect(self._info)
        self.model.rowsInserted.connect(self._scroll)
        self.model.rowsRemoved.connect(self._after_trim)
        self.model.modelReset.connect(self._after_reset)
        session.selected.connect(self._show_selected)
        for keys, action in ((QKeySequence.StandardKey.Copy, self.copy), (QKeySequence("Ctrl+B"), self.toggle_bookmark),
                             (QKeySequence("Ctrl+N"), self.edit_note)):  # fmt: skip
            QShortcut(keys, view, action, context=Qt.ShortcutContext.WidgetWithChildrenShortcut)
        QShortcut(QKeySequence.StandardKey.Find, self, lambda: self.search.setFocus(), context=Qt.ShortcutContext.WindowShortcut)
        tr.changed.connect(self.retranslate)
        self.retranslate()

    # ---- texts
    def retranslate(self):
        self.search.setPlaceholderText(tr("filter.search"))
        self.search.setAccessibleName(tr("filter.search"))
        for name, box in self.combos.items():
            for i in range(box.count()):
                value = box.itemData(i)
                shown = tr(f"filter.all_{name}") if not value else tr(f"status.{value}") if name == "status" else value
                box.setItemText(i, shown)
            box.setAccessibleName(tr(f"column.{name}"))
        for name, button in self.buttons.items():
            button.setToolTip(tr(f"table.{name}"))
            button.setAccessibleName(tr(f"table.{name}"))
        self.column_filters.retranslate()
        self._info()

    def _info(self):
        shown, total = len(self.model.rows), len(self.session.events)
        text = tr("table.count", shown=f"{shown:,}", total=f"{total:,}")
        if self.model.frozen:
            text = tr("table.frozen", count=f"{self.model.waiting:,}")
        self.info.setText(text)

    # ---- filters
    def _toggle_columns(self, on: bool):
        self.column_filters.setVisible(on)
        if not on:
            self.column_filters.clear()

    def _filter(self, *_):
        c = {k: b.currentData() or "" for k, b in self.combos.items()}
        self.model.set_filter(Filter(self.search.text().strip(), c["direction"], c["layer"], c["status"],
                                     self.buttons["bookmark"].isChecked(), self.column_filters.texts()))  # fmt: skip

    def _clear(self):
        self.model.clear()

    # ---- scrolling and selection
    def _scroll(self, *_):
        if self.buttons["scroll"].isChecked() and self.session.live:
            self.view.scrollToBottom()

    def _after_reset(self):
        self._scroll()
        self._show_selected(self.session.current)

    def _after_trim(self, *_):
        """Qt moves the current row when its event leaves the buffer. The inspector keeps the event, so show no row instead."""
        index = self.view.currentIndex()
        if index.isValid() and self.model.rows[index.row()] is not self.session.current:
            self._following = True
            self.view.selectionModel().clear()
            self._following = False

    def _current(self, index, _previous):
        if index.isValid() and not self._following and not self.model.trimming:
            event = self.model.rows[index.row()]
            if not self.session.live and self.session.state != "RUNNING":
                self.session.select(event)
                self.session.seek_to(event)
            else:
                self.session.select(event)

    _following = False

    def _show_selected(self, event):
        if event is None:
            return
        index = self.view.currentIndex()
        if index.isValid() and index.row() < len(self.model.rows) and self.model.rows[index.row()] is event:
            return
        row = self.row_of(event)
        if row is None:
            return
        self._following = True
        target = self.model.index(row, 1)
        flags = QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows
        self.view.selectionModel().setCurrentIndex(target, flags)
        if not self.session.live or not self.buttons["scroll"].isChecked():
            self.view.scrollTo(target)
        self._following = False

    def row_of(self, event: Event) -> int | None:
        rows = self.model.rows
        if self.model._sort[0] >= 0:
            return next((i for i, e in enumerate(rows) if e is event), None)
        low, high = 0, len(rows)
        while low < high:
            mid = (low + high) // 2
            if rows[mid].no < event.no:
                low = mid + 1
            else:
                high = mid
        return low if low < len(rows) and rows[low] is event else None

    def _double(self, index):
        if COLUMNS[index.column()] == "mark":
            self.toggle_bookmark()

    def selected_events(self) -> list[Event]:
        rows = sorted(i.row() for i in self.view.selectionModel().selectedRows())
        return [self.model.rows[r] for r in rows]

    def select_rows(self, first: int, last: int) -> None:
        selection = QItemSelection(self.model.index(first, 0), self.model.index(last, len(COLUMNS) - 1))
        self.view.selectionModel().select(selection, QItemSelectionModel.SelectionFlag.ClearAndSelect)

    # ---- actions
    def copy(self):
        lines = ["\t".join(tr(f"column.{c}") for c in COLUMNS[1:])]
        lines += ["\t".join(cell_text(e, c, self.session.marks, self.model.provenance) for c in COLUMNS[1:]) for e in self.selected_events()]
        QGuiApplication.clipboard().setText("\n".join(lines))

    def toggle_bookmark(self):
        for e in self.selected_events()[:500]:
            on, note = self.session.marks.get(e.no, (False, ""))
            self.session.set_mark(e.no, not on, note)

    def edit_note(self):
        chosen = self.selected_events()
        if chosen:
            self.note_requested.emit(chosen[0])

    def _export_menu(self):
        menu = QMenu(self)
        for kind in ("csv", "json"):
            menu.addAction(tr(f"export.{kind}"), lambda k=kind: self.export_requested.emit(k))
        button = self.buttons["export"]
        menu.exec(button.mapToGlobal(button.rect().bottomLeft()))

    def _menu(self, point):
        menu = QMenu(self)
        some = bool(self.selected_events())
        for key, icon, action in (("table.copy", "copy", self.copy), ("table.toggle_bookmark", "bookmark", self.toggle_bookmark),
                                  ("table.note", "settings", self.edit_note)):  # fmt: skip
            item = menu.addAction(tr(key), action)
            if key != "table.note":
                item.setIcon(theme.icon(icon))
            item.setEnabled(some)
        if self.model.cleared_at:
            menu.addSeparator()
            menu.addAction(tr("table.restore"), self.model.restore)
        menu.exec(self.view.viewport().mapToGlobal(point))


def wait_for_filter(panel: EventPanel) -> None:
    """For tests and automated screenshots."""
    panel.model.finish()
    QApplication.processEvents()
