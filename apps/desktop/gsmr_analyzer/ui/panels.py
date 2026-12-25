"""Left side: simulated channels, scenario status, laboratory controls."""

from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFormLayout, QHBoxLayout, QHeaderView, QLabel, QPushButton,
                               QScrollArea, QSlider, QSpinBox, QStyledItemDelegate, QTableView, QVBoxLayout, QWidget)  # fmt: skip

from ..core.events import format_time
from ..core.radio import ACTIVITY_MS, CHANNELS
from ..core.scenarios import CELLS, MOBILITY_MODELS, SCENARIOS, LabParams
from . import theme
from .lang import tr
from .session import LIVE, RUNNING, SPEEDS, STOPPED, Session

CHANNEL_COLUMNS = ("channel", "user", "level", "events", "last")


class ChannelModel(QAbstractTableModel):
    def __init__(self, session: Session):
        super().__init__()
        self.session = session

    def rowCount(self, parent=QModelIndex()):  # noqa: B008
        return 0 if parent.isValid() else CHANNELS

    def columnCount(self, parent=QModelIndex()):  # noqa: B008
        return 0 if parent.isValid() else len(CHANNEL_COLUMNS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return tr(f"channels.{CHANNEL_COLUMNS[section]}")
        return None

    def user(self, channel: int) -> str:
        if channel <= len(CELLS):
            return CELLS[channel - 1]
        terminal = channel - len(CELLS)
        return f"SIM-TRAIN-{terminal:02d}" if terminal <= SCENARIOS[self.session.scenario].terminals else "–"

    def activity(self, channel: int) -> tuple[float, bool]:
        """Last level, and whether the channel was used just now."""
        last = self.session.channel_last.get(channel)
        if last is None:
            return -120.0, False
        return last.level_db, 0 <= self.session.t_ms - last.t_ms <= ACTIVITY_MS and self.session.state == RUNNING

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        channel, column = index.row() + 1, CHANNEL_COLUMNS[index.column()]
        last = self.session.channel_last.get(channel)
        if role == Qt.ItemDataRole.DisplayRole:
            if column == "channel":
                mark = "▼" if channel <= len(CELLS) else "▲"
                return tr.ltr(f"{mark} {channel:02d}")
            if column == "user":
                return self.user(channel)
            if column == "events":
                return f"{self.session.channel_counts.get(channel, 0):,}"
            if column == "last":
                return last.name.removeprefix("DEMO_") if last else ""
            return ""
        if role == Qt.ItemDataRole.ForegroundRole and column == "channel":
            return QColor(theme.DIRECTION["DL" if channel <= len(CELLS) else "UL"])
        if role == Qt.ItemDataRole.FontRole:
            return theme.mono_font(8.5)
        if role == Qt.ItemDataRole.TextAlignmentRole:
            side = Qt.AlignmentFlag.AlignRight if column == "events" else Qt.AlignmentFlag.AlignLeft
            return side | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter
        if role == Qt.ItemDataRole.UserRole and column == "level":
            return self.activity(channel)
        return None

    def update(self):
        self.dataChanged.emit(self.index(0, 0), self.index(CHANNELS - 1, len(CHANNEL_COLUMNS) - 1))


class LevelDelegate(QStyledItemDelegate):
    def paint(self, painter: QPainter, option, index):
        super().paint(painter, option, index)
        level, active = index.data(Qt.ItemDataRole.UserRole)
        r = option.rect.adjusted(4, 6, -4, -6)
        painter.fillRect(r, QColor(theme.FIELD))
        if level > -100:
            share = min(1.0, max(0.0, (level + 100) / 110))
            painter.fillRect(QRect(r.x(), r.y(), round(r.width() * share), r.height()), QColor(theme.ACCENT if active else theme.LINE_STRONG))


class ChannelPanel(QWidget):
    def __init__(self, session: Session):
        super().__init__()
        self.model = ChannelModel(session)
        self.view = view = QTableView()
        view.setModel(self.model)
        view.setItemDelegateForColumn(2, LevelDelegate(view))
        view.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        view.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        view.setShowGrid(False)
        view.setAlternatingRowColors(True)
        view.verticalHeader().hide()
        view.verticalHeader().setDefaultSectionSize(19)
        view.horizontalHeader().setStretchLastSection(True)
        view.horizontalHeader().setMinimumSectionSize(24)
        view.horizontalHeader().setTextElideMode(Qt.TextElideMode.ElideRight)
        view.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignVCenter)
        view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for i, w in enumerate((42, 86, 46, 54, 30)):
            view.setColumnWidth(i, w)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(view)
        self._timer = QTimer(self, interval=150, singleShot=True)
        self._timer.timeout.connect(self.model.update)
        for signal in (session.time_changed, session.state_changed, session.reset):
            signal.connect(lambda *_: self._timer.isActive() or self._timer.start())
        tr.changed.connect(self.retranslate)

    def retranslate(self):
        self.model.headerDataChanged.emit(Qt.Orientation.Horizontal, 0, len(CHANNEL_COLUMNS) - 1)
        self.model.update()

    def sizeHint(self):
        return QSize(290, 300)


class ScenarioPanel(QScrollArea):
    """What is being simulated, and the state of the fictional terminals."""

    ROWS = ("scenario", "source", "seed", "time", "state", "calibration")

    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumWidth(150)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        body = QWidget()
        self.setWidget(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(8, 6, 8, 6)
        self.description = QLabel()
        self.description.setWordWrap(True)
        self.description.setMinimumWidth(80)
        layout.addWidget(self.description)
        form = QFormLayout()
        form.setSpacing(3)
        self.names, self.values = {}, {}
        for row in self.ROWS:
            self.names[row], self.values[row] = QLabel(), QLabel()
            self.names[row].setProperty("role", "muted")
            self.values[row].setWordWrap(True)
            form.addRow(self.names[row], self.values[row])
        layout.addLayout(form)
        self.heading = QLabel()
        self.heading.setWordWrap(True)
        self.heading.setProperty("role", "muted")
        layout.addWidget(self.heading)
        self.terminals = QLabel()
        self.terminals.setFont(theme.mono_font(8.5))
        self.terminals.setTextFormat(Qt.TextFormat.RichText)
        self.terminals.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.terminals.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute)
        layout.addWidget(self.terminals)
        layout.addStretch(1)
        session.state_changed.connect(self.update_state)
        session.reset.connect(self.update_state)
        session.time_changed.connect(lambda t: self.values["time"].setText(tr.ltr(format_time(t))))
        session.terminals.connect(self.show_terminals)
        tr.changed.connect(self.retranslate)
        self._shown = []
        self.retranslate()

    def retranslate(self):
        side = Qt.AlignmentFlag.AlignRight if tr.rtl else Qt.AlignmentFlag.AlignLeft
        for row in self.ROWS:
            self.names[row].setText(tr(f"scenario.{row}"))
            self.values[row].setAlignment(side | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter)
        self.heading.setText(tr("scenario.terminals"))
        self.values["calibration"].setText(tr("scenario.uncalibrated"))
        self.update_state()
        self.show_terminals(self._shown)

    def update_state(self):
        s = self.session
        self.description.setText(tr(f"scenario.{s.scenario}.d"))
        self.values["scenario"].setText(tr(f"scenario.{s.scenario}"))
        self.values["seed"].setText(tr.ltr(s.seed))
        self.values["state"].setText(tr(f"state.{s.state}"))
        self.values["time"].setText(tr.ltr(format_time(s.t_ms)))
        source = tr("scenario.live") if s.mode == LIVE else tr("scenario.replay", name=(s.experiment or {}).get("name", ""))
        self.values["source"].setText(source)

    def show_terminals(self, views):
        self._shown = views
        rows = []
        for v in views:
            colour = theme.STATUS["OK" if v.linked and v.snr_db > 10 else "WARNING" if v.linked else "ERROR"]
            mark = "●" if v.linked else "○"
            rows.append(f'<tr><td><span style="color:{colour}">{mark}</span> {v.name}&nbsp;</td><td>{v.cell or "–"}&nbsp;</td>'
                        f'<td align="right">{v.snr_db:.0f} dB</td></tr>')  # fmt: skip
        self.terminals.setText(f"<table cellspacing='1'>{''.join(rows)}</table>")


class ControlPanel(QScrollArea):
    """Laboratory controls. They act on the running simulation; a replay shows the stored values."""

    SLIDERS = {"noise_db": "dB (sim)", "strength_db": "dB (sim)", "speed_kmh": "km/h (sim)", "fading_db": "dB (sim)"}

    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumWidth(150)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        body = QWidget()
        self.setWidget(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(3)
        self.names, self.sliders, self.readings = {}, {}, {}
        for name, _unit in self.SLIDERS.items():
            low, high = LabParams.LIMITS[name]
            head = QHBoxLayout()
            self.names[name], self.readings[name] = QLabel(), QLabel()
            self.readings[name].setFont(theme.mono_font(8.5))
            head.addWidget(self.names[name])
            head.addStretch(1)
            head.addWidget(self.readings[name])
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            slider.setRange(int(low), int(high))
            slider.setPageStep(10)
            slider.valueChanged.connect(self._changed)
            self.sliders[name] = slider
            layout.addLayout(head)
            layout.addWidget(slider)
        form = QFormLayout()
        form.setSpacing(4)
        self.mobility = QComboBox()
        for m in MOBILITY_MODELS:
            self.mobility.addItem("", m)
        self.mobility.currentIndexChanged.connect(self._changed)
        self.seed = QSpinBox()
        self.seed.setRange(0, 2_000_000_000)
        self.seed.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.seed.valueChanged.connect(self._seed)
        self.speed = QComboBox()
        self.speed.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        for s in SPEEDS:
            self.speed.addItem(f"{s:g}x", s)
        self.speed.currentIndexChanged.connect(lambda: self._quiet or session.set_speed(self.speed.currentData()))
        self.form_names = {}
        for name, widget in (("mobility", self.mobility), ("seed", self.seed), ("speed", self.speed)):
            self.form_names[name] = QLabel()
            self.form_names[name].setBuddy(widget)
            form.addRow(self.form_names[name], widget)
        layout.addLayout(form)
        self.defaults = QPushButton()
        self.defaults.clicked.connect(self._defaults)
        layout.addWidget(self.defaults)
        self.note = QLabel()
        self.note.setProperty("role", "muted")
        self.note.setWordWrap(True)
        self.note.setMinimumWidth(80)
        layout.addWidget(self.note)
        layout.addStretch(1)
        self._quiet = False
        session.state_changed.connect(self.load)
        session.reset.connect(self.load)
        tr.changed.connect(self.retranslate)
        self.retranslate()

    def retranslate(self):
        for name in self.SLIDERS:
            self.names[name].setText(tr(f"controls.{name}"))
            self.sliders[name].setAccessibleName(tr(f"controls.{name}"))
        for name, label in self.form_names.items():
            label.setText(tr(f"controls.{name}"))
        self._quiet = True
        for i, m in enumerate(MOBILITY_MODELS):
            self.mobility.setItemText(i, tr(f"mobility.{m}"))
        self._quiet = False
        self.defaults.setText(tr("controls.defaults"))
        self.note.setText(tr("controls.note"))
        self.load()

    def load(self):
        """Show the values of the session."""
        self._quiet = True
        p, s = self.session.params, self.session
        for name, slider in self.sliders.items():
            slider.setValue(round(getattr(p, name)))
        self.mobility.setCurrentIndex(MOBILITY_MODELS.index(p.mobility))
        self.seed.setValue(s.seed)
        self.speed.setCurrentIndex(SPEEDS.index(s.speed))
        live = s.mode == LIVE
        for w in (*self.sliders.values(), self.mobility, self.defaults):
            w.setEnabled(live)
        self.seed.setEnabled(live and s.state == STOPPED)  # a new seed needs a new run
        self._quiet = False
        self._read()

    def _read(self):
        for name, unit in self.SLIDERS.items():
            self.readings[name].setText(tr.ltr(f"{self.sliders[name].value()} {unit}"))

    def _changed(self, *_):
        self._read()
        if not self._quiet:
            values = {name: float(s.value()) for name, s in self.sliders.items()}
            self.session.set_params(LabParams(mobility=self.mobility.currentData(), **values))

    def _seed(self, value: int):
        if not self._quiet:
            self.session.seed = value
            self.session.state_changed.emit()

    def _defaults(self):
        self.session.set_params(SCENARIOS[self.session.scenario].params)
        if self.session.state == STOPPED:
            self.session.seed = SCENARIOS[self.session.scenario].seed
        self.session.state_changed.emit()

