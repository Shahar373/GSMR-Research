"""Main window: docks, toolbar, menus, status bar, workspace layouts."""

from __future__ import annotations

import sys
from dataclasses import asdict
from datetime import datetime
from importlib import resources
from pathlib import Path

from PySide6.QtCore import QByteArray, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import (QApplication, QComboBox, QDockWidget, QFileDialog, QFrame, QHBoxLayout, QLabel, QMainWindow, QMenu,
                               QMessageBox, QPushButton, QSizePolicy, QTabBar, QToolBar, QToolButton, QVBoxLayout, QWidget)  # fmt: skip

from .. import APP_NAME, __version__
from ..core.events import format_time
from ..core.export import export_csv, export_json
from ..core.scenarios import SCENARIOS
from ..i18n import LANGUAGES, describe
from ..sources.base import Link, Mode
from ..sources.producer import TestProducer
from ..storage.service import StorageService
from ..storage.store import NewerDatabase, SettingsStore
from . import theme
from .byteview import ByteSelection, ByteView
from .dialogs import DEFAULTS, AboutDialog, SettingsDialog, ask_name, ask_text, message
from .event_table import EventPanel
from .history import HistoryWindow
from .inspector import Inspector
from .lang import tr
from .panels import ChannelPanel, ControlPanel, SourcePanel
from .plots import SpectrumPanel, WaterfallPanel
from .session import PAUSED, RUNNING, STOPPED, Session
from .statistics import StatisticsPanel
from .timeline import TimelinePanel

LAYOUT_VERSION = 2
AREA = Qt.DockWidgetArea


def memory_mb() -> float | None:
    """Resident memory of this process, or None where it is not available."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
                (n, ctypes.c_size_t) for n in ("peak", "working", "a", "b", "c", "d", "pagefile", "peak_pagefile")]  # fmt: skip

        counters = Counters(cb=ctypes.sizeof(Counters))
        kernel = ctypes.WinDLL("kernel32")
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        query = kernel.K32GetProcessMemoryInfo
        query.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        return counters.working / 1e6 if query(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb) else None
    try:
        return int(Path("/proc/self/statm").read_text().split()[1]) * 4096 / 1e6
    except (OSError, ValueError, IndexError):
        return None


class NoticeBar(QFrame):
    """State of a live source in words, above the events. It says why there is no data; nothing takes the place of the data."""

    def __init__(self, session: Session):
        super().__init__()
        self.session = session
        self.producer: TestProducer | None = None
        self.setProperty("role", "notice")
        self.text = QLabel()
        self.text.setWordWrap(True)
        self.text.setMinimumWidth(80)
        self.test = QPushButton()
        self.test.clicked.connect(self.toggle_producer)
        row = QHBoxLayout(self)
        row.setContentsMargins(8, 4, 8, 4)
        row.addWidget(self.text, 1)
        row.addWidget(self.test)
        for signal in (session.state_changed, session.link_changed, session.reset, tr.changed):
            signal.connect(self.update_state)
        self._timer = QTimer(self, interval=500)
        self._timer.timeout.connect(self.update_state)
        self._timer.start()
        self.update_state()

    def toggle_producer(self):
        if self.producer and self.producer.running:
            self.producer.stop()
        else:
            self.producer = TestProducer(self.session.feed_path)
        self.update_state()

    def stop_producer(self):
        if self.producer:
            self.producer.stop()

    def words(self) -> str:
        s, status = self.session, self.session.status
        if s.mode == Mode.SIMULATION or not s.live:
            return f"{tr(f'link.{status.link}')}: {status.detail}" if status.link == Link.FAILED else ""
        parts = [tr(f"link.{status.link}")]
        if status.link == Link.IDLE:
            parts.append(tr(f"notice.{s.mode}"))
        if status.reason:
            parts.append(tr(f"link.reason.{status.reason}"))
            if status.detail:
                parts.append(tr.ltr(status.detail))
        if status.attempts:
            parts.append(tr("notice.attempts", count=status.attempts))
        text = ". ".join(p.rstrip(".") for p in parts) + "."
        return text if status.link in (Link.IDLE, Link.CONNECTED, Link.ENDED) else f"{text} {tr('notice.nothing')}"

    def update_state(self):
        text, lab = self.words(), self.session.mode == Mode.LAB_LIVE
        if self.text.text() != text:
            self.text.setText(text)
            bad = self.session.status.link in (Link.UNAVAILABLE, Link.FAILED, Link.RECONNECTING)
            self.text.setStyleSheet(f"color: {theme.STATUS['WARNING'] if bad else theme.INK};")
        self.test.setVisible(lab)
        self.test.setText(tr("lab.stop_test" if self.producer and self.producer.running else "lab.start_test"))
        self.test.setToolTip(tr("lab.test.d"))
        self.setVisible(bool(text))


class MainWindow(QMainWindow):
    def __init__(self, folder: Path, settings: SettingsStore):
        super().__init__()
        self.folder, self.settings = folder, settings
        self.config = {**DEFAULTS, **{k: v for k, v in (settings.get("config") or {}).items() if k in DEFAULTS}}
        self.storage = StorageService(folder / "history.sqlite3")
        self.session = Session(self.storage, self.config["buffer"], folder)
        self.selection = ByteSelection()
        self.history: HistoryWindow | None = None
        self.history_ready = False
        self._closing = False
        self.lab_windows = {}
        self.setObjectName("main")
        self.setDockNestingEnabled(True)
        self.setDockOptions(self.dockOptions() | QMainWindow.DockOption.AllowTabbedDocks | QMainWindow.DockOption.GroupedDragging)
        self.setTabPosition(AREA.AllDockWidgetAreas, self.tabPosition(AREA.TopDockWidgetArea).North)

        self.events = EventPanel(self.session)
        self.notice = NoticeBar(self.session)
        centre = QWidget()
        column = QVBoxLayout(centre)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self.notice)
        column.addWidget(self.events, 1)
        self.setCentralWidget(centre)
        self.inspector = Inspector(self.session, self.selection)
        self.spectrum, self.waterfall = SpectrumPanel(self.session), WaterfallPanel(self.session)
        self.timeline, self.statistics = TimelinePanel(self.session), StatisticsPanel(self.session)
        self.controls = ControlPanel(self.session)
        self.docks: dict[str, QDockWidget] = {}
        for name, widget in (
            ("spectrum", self.spectrum), ("waterfall", self.waterfall), ("channels", ChannelPanel(self.session)),
            ("scenario", SourcePanel(self.session)), ("controls", self.controls), ("inspector", self.inspector),
            ("hex", ByteView("hex", self.selection)), ("binary", ByteView("bin", self.selection)),
            ("ascii", ByteView("ascii", self.selection)), ("timeline", self.timeline), ("statistics", self.statistics),
        ):  # fmt: skip
            dock = QDockWidget(self)
            dock.setObjectName(f"dock-{name}")
            dock.setWidget(widget)
            self.docks[name] = dock

        self._actions()
        self._toolbar()
        self._menus()
        self._status()
        self._arrange()
        self._connect()
        self.apply_config(self.config, first=True)
        geometry = settings.get("geometry")
        if geometry:
            self.restoreGeometry(QByteArray.fromBase64(geometry.encode()))
        else:
            self._first_size()
        stored = settings.get("layout") if self.config["restore_layout"] else None
        if not stored or not self.restore_layout(stored):
            self.default_layout()
        self.events.view.setFocus()
        self.storage.open(self._history_opened, self._history_failed)
        self.retranslate()

    # ---- construction
    def _actions(self):
        s = self.session
        self.actions_: dict[str, QAction] = {}
        for name, icon, keys, slot in (
            ("start", "play", "F5", self.start), ("pause", "pause", "F6", s.pause), ("stop", "stop", "F7", s.stop),
            ("record", "record", "Ctrl+R", self.record), ("replay", "replay", "Ctrl+O", self.show_history),
            ("save", "save", "Ctrl+S", self.save), ("leave_replay", None, None, s.leave_replay),
            ("settings", "settings", "Ctrl+,", self.show_settings), ("export_csv", None, None, lambda: self.export("csv")),
            ("export_json", None, None, lambda: self.export("json")), ("exit", None, "Alt+F4", self.close),
            ("previous", "previous", "Ctrl+Left", lambda: s.step(-1)), ("next", "next", "Ctrl+Right", lambda: s.step(1)),
            ("save_layout", None, None, self.save_layout), ("default_layout", None, None, self.default_layout),
            ("about", None, "F1", self.show_about),
        ):  # fmt: skip
            action = QAction(self)
            if icon:
                action.setIcon(theme.icon(icon))
            if keys:
                action.setShortcut(QKeySequence(keys))
            action.triggered.connect(lambda _checked=False, f=slot: f())
            self.actions_[name] = action
            self.addAction(action)
        self.actions_["record"].setCheckable(True)

    def _toolbar(self):
        bar = self.toolbar = QToolBar(self)
        bar.setObjectName("toolbar")
        bar.setIconSize(QSize(18, 18))
        bar.setMovable(False)
        bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.addToolBar(bar)
        self.modes = QComboBox()
        for mode in Mode:
            self.modes.addItem("", mode)
        self.modes.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.modes.activated.connect(lambda _: self.select_workspace(Mode(self.modes.currentData())))
        bar.addWidget(self.modes)
        self.scenarios = QComboBox()
        for key in SCENARIOS:
            self.scenarios.addItem("", key)
        self.scenarios.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.scenarios.activated.connect(lambda _: self.choose(self.scenarios.currentData()))
        self.scenario_item = bar.addWidget(self.scenarios)
        for name in ("start", "pause", "stop", "record"):
            bar.addAction(self.actions_[name])
        bar.addSeparator()
        for name in ("replay", "save"):
            bar.addAction(self.actions_[name])
        bar.addSeparator()
        bar.addAction(self.actions_["settings"])
        self.language_button = QToolButton()
        self.language_button.setIcon(theme.icon("language"))
        self.language_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.language_button.clicked.connect(self.next_language)
        bar.addWidget(self.language_button)
        space = QWidget()
        space.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        space.setStyleSheet("background: transparent;")
        bar.addWidget(space)
        self.badge = QLabel()
        self.badge.setProperty("role", "badge")
        bar.addWidget(self.badge)

    def _menus(self):
        a, bar = self.actions_, self.menuBar()
        self.menus: dict[str, QMenu] = {}

        def menu(name, *items):
            m = self.menus[name] = bar.addMenu("")
            for item in items:
                m.addSeparator() if item is None else m.addAction(a[item])
            return m

        menu("file", "save", "replay", None, "export_csv", "export_json", None, "settings", "exit")
        menu("simulation")
        self.mode_group = QActionGroup(self)
        for mode in Mode:
            action = self.menus["simulation"].addAction("", lambda m=mode: self.select_workspace(m))
            action.setCheckable(True)
            action.setData(mode)
            self.mode_group.addAction(action)
        self.menus["simulation"].addSeparator()
        for name in ("start", "pause", "stop", "record"):
            self.menus["simulation"].addAction(a[name])
        self.menus["simulation"].addSeparator()
        self.scenario_group = QActionGroup(self)
        for key in SCENARIOS:
            action = self.menus["simulation"].addAction("", lambda k=key: self.choose(k))
            action.setCheckable(True)
            action.setData(key)
            self.scenario_group.addAction(action)
        menu("replay", "replay", "previous", "next", None, "leave_replay")
        view = menu("view")
        for dock in self.docks.values():
            view.addAction(dock.toggleViewAction())
        view.addSeparator()
        view.addAction(self.toolbar.toggleViewAction())
        self.layout_menu = view.addMenu("")
        view.addAction(a["default_layout"])
        self.layout_menu.aboutToShow.connect(self._fill_layouts)
        self._fill_layouts()
        self.language_menu = view.addMenu("")
        self.language_group = QActionGroup(self)
        for code in LANGUAGES:
            action = self.language_menu.addAction("", lambda c=code: self.set_language(c))
            action.setCheckable(True)
            action.setData(code)
            self.language_group.addAction(action)
        self.lab_menu = bar.addMenu("Laboratory")
        self.offline_action = self.lab_menu.addAction("ETCS", lambda: self.open_lab("etcs"))
        self.engines_action = self.lab_menu.addAction("GSM-R", lambda: self.open_lab("engines"))
        self.s2_action = self.lab_menu.addAction("S2", lambda: self.open_lab("s2"))
        self.rf_action = self.lab_menu.addAction("RF", lambda: self.open_lab("rf"))
        menu("help", "about")

    def _status(self):
        self.cells: dict[str, QLabel] = {}
        bar = self.statusBar()
        bar.setSizeGripEnabled(True)
        for name in ("state", "scenario", "time", "rate", "total", "latency", "lost", "processing", "memory", "synthetic"):
            label = QLabel()
            label.setContentsMargins(7, 1, 7, 1)
            label.setMinimumWidth(1)
            self.cells[name] = label
            (bar.addPermanentWidget if name in ("memory", "synthetic") else bar.addWidget)(label)
        self._pulse = QTimer(self, interval=500)
        self._pulse.timeout.connect(self.update_status)
        self._pulse.start()

    def _connect(self):
        s = self.session
        self.events.export_requested.connect(self.export)
        self.events.note_requested.connect(self.edit_note)
        self.inspector.event_requested.connect(self.show_event)
        s.state_changed.connect(self.update_state)
        s.link_changed.connect(self.update_state)
        s.recording_changed.connect(self.update_state)
        s.failed.connect(lambda text: self.warn(tr("error.storage", text=text)))
        s.saved.connect(lambda name: self.say(tr("history.saved", name=name)))
        self.storage.failed.connect(lambda text: self.warn(tr("error.storage", text=text)))
        tr.changed.connect(self.retranslate)

    # ---- layouts
    def default_layout(self):
        """Go back to the arrangement made at start. Adding the docks again would leave old tab bars behind."""
        self._apply_state(self._default_state)
        self._proportions()

    def _arrange(self):
        d = self.docks
        for corner, area in ((Qt.Corner.TopLeftCorner, AREA.LeftDockWidgetArea), (Qt.Corner.BottomLeftCorner, AREA.LeftDockWidgetArea),
                             (Qt.Corner.TopRightCorner, AREA.RightDockWidgetArea), (Qt.Corner.BottomRightCorner, AREA.RightDockWidgetArea)):  # fmt: skip
            self.setCorner(corner, area)
        self.addDockWidget(AREA.LeftDockWidgetArea, d["channels"])
        self.splitDockWidget(d["channels"], d["controls"], Qt.Orientation.Vertical)
        self.tabifyDockWidget(d["controls"], d["scenario"])
        self.addDockWidget(AREA.TopDockWidgetArea, d["spectrum"])
        self.splitDockWidget(d["spectrum"], d["waterfall"], Qt.Orientation.Horizontal)
        self.addDockWidget(AREA.RightDockWidgetArea, d["inspector"])
        self.addDockWidget(AREA.BottomDockWidgetArea, d["timeline"])
        self.splitDockWidget(d["timeline"], d["hex"], Qt.Orientation.Horizontal)  # before tabs exist, or Qt adds a tab
        self.tabifyDockWidget(d["timeline"], d["statistics"])
        self.tabifyDockWidget(d["hex"], d["binary"])
        self.tabifyDockWidget(d["binary"], d["ascii"])
        for dock in d.values():
            dock.show()
        for name in ("scenario", "timeline", "hex"):
            d[name].raise_()
        self._default_state = self.saveState(LAYOUT_VERSION)

    def _proportions(self):
        """Sizes for the present window, so that the default fits a small display as well."""
        d, w, h = self.docks, max(self.width(), 900), max(self.height(), 480)
        side, info = min(300, round(w * 0.17)), min(420, round(w * 0.22))
        self.resizeDocks([d["channels"], d["inspector"]], [side, info], Qt.Orientation.Horizontal)
        self.resizeDocks([d["channels"], d["scenario"]], [round(h * 0.45), round(h * 0.45)], Qt.Orientation.Vertical)
        self.resizeDocks([d["spectrum"], d["timeline"]], [round(h * 0.27), round(h * 0.2)], Qt.Orientation.Vertical)
        middle = w - side - info
        self.resizeDocks([d["spectrum"], d["waterfall"]], [middle // 2, middle // 2], Qt.Orientation.Horizontal)
        self.resizeDocks([d["timeline"], d["hex"]], [round(middle * 0.5), round(middle * 0.5)], Qt.Orientation.Horizontal)

    def _tab_bars(self) -> list[QTabBar]:
        return self.findChildren(QTabBar, options=Qt.FindChildOption.FindDirectChildrenOnly)

    def _apply_state(self, state: QByteArray) -> bool:
        """Qt 6.12 leaves the previous dock tab bars on the window after restoreState and makes new ones. Hide the old ones."""
        old = self._tab_bars()
        ok = self.restoreState(state, LAYOUT_VERSION)
        docked = {d for d in self.docks.values() if not d.isFloating() and not d.isHidden()}
        groups = {frozenset([d, *self.tabifiedDockWidgets(d)]) & docked for d in docked if self.tabifiedDockWidgets(d)}
        new = [bar for bar in self._tab_bars() if bar not in old]
        if ok and len(new) >= len([g for g in groups if len(g) > 1]):
            for bar in old:
                bar.hide()
        return ok

    def _first_size(self):
        room = self.screen().availableSize()
        self.resize(min(1600, room.width() - 40), min(950, room.height() - 60))
        if room.width() < 1500 or room.height() < 900:
            self.setWindowState(Qt.WindowState.WindowMaximized)

    def layout_state(self) -> str:
        return bytes(self.saveState(LAYOUT_VERSION).toBase64()).decode()

    def restore_layout(self, state: str) -> bool:
        ok = self._apply_state(QByteArray.fromBase64(state.encode()))
        if not ok:
            self.default_layout()
        return ok

    def save_layout(self, name: str | None = None):
        name = name or ask_name(self, tr("action.save_layout"), tr("layout.new"))
        if name:
            self.settings.set("layouts", {**(self.settings.get("layouts") or {}), name: self.layout_state()})
            self._fill_layouts()

    def _fill_layouts(self):
        m, saved = self.layout_menu, self.settings.get("layouts") or {}
        m.clear()
        for name, state in saved.items():
            m.addAction(name.replace("&", "&&"), lambda s=state: self.restore_layout(s))
        if saved:
            m.addSeparator()
        m.addAction(self.actions_["save_layout"])
        if saved:
            remove = m.addMenu(tr("layout.delete"))
            for name in saved:
                remove.addAction(name.replace("&", "&&"), lambda n=name: self._delete_layout(n))

    def _delete_layout(self, name):
        self.settings.set("layouts", {k: v for k, v in (self.settings.get("layouts") or {}).items() if k != name})

    # ---- language and settings
    def set_language(self, code: str):
        self.config["language"] = code
        self.settings.set("config", self.config)
        tr.set(code)

    def next_language(self):
        codes = list(LANGUAGES)
        self.set_language(codes[(codes.index(tr.code) + 1) % len(codes)])

    def retranslate(self):
        QApplication.instance().setLayoutDirection(tr.direction)
        self.setLayoutDirection(tr.direction)
        for name, action in self.actions_.items():
            action.setText(tr(f"action.{name}"))
            key = action.shortcut().toString()
            action.setToolTip(tr(f"action.{name}") + (f" ({tr.ltr(key)})" if key else ""))
        for name, m in self.menus.items():
            m.setTitle(tr(f"menu.{name}"))
        self.layout_menu.setTitle(tr("menu.layouts"))
        self.lab_menu.setTitle("מעבדה" if tr.rtl else "Laboratory")
        self.offline_action.setText("מפענח ETCS לא מקוון" if tr.rtl else "ETCS fixture inspector")
        self.engines_action.setText("מנועי בדיקה GSM-R" if tr.rtl else "GSM-R test engines")
        self.s2_action.setText("ניסויי RF · S2" if tr.rtl else "RF experiments · S2")
        self.rf_action.setText("מדידות RF · RSP1B" if tr.rtl else "RF measurements · RSP1B")
        if "etcs" in self.lab_windows:
            self.lab_windows["etcs"].render()
        if "rf" in self.lab_windows:
            from gsmr_rf.ui.lang import tr as rf_tr
            rf_tr.set(tr.code)
        self.language_menu.setTitle(tr("menu.language"))
        self.toolbar.setWindowTitle(tr("menu.toolbar"))
        for name, dock in self.docks.items():
            dock.setWindowTitle(tr(f"dock.{name}"))
        for i, mode in enumerate(Mode):
            self.modes.setItemText(i, tr(f"mode.{mode}"))
            self.modes.setItemData(i, tr(f"mode.{mode}.d"), Qt.ItemDataRole.ToolTipRole)
            self.mode_group.actions()[i].setText(tr(f"mode.{mode}"))
        self.modes.setToolTip(tr("mode.choose"))
        self.modes.setMinimumWidth(self.modes.sizeHint().width())
        for i, key in enumerate(SCENARIOS):
            self.scenarios.setItemText(i, tr(f"scenario.{key}"))
            self.scenario_group.actions()[i].setText(tr(f"scenario.{key}"))
        self.scenarios.setToolTip(tr("scenario.choose"))
        for action in self.language_group.actions():
            action.setText(tr(f"language.{action.data()}"))
            action.setChecked(action.data() == tr.code)
        codes = list(LANGUAGES)
        self.language_button.setText(tr(f"language.{codes[(codes.index(tr.code) + 1) % len(codes)]}"))
        self.language_button.setToolTip(tr("menu.language"))
        self.update_state()

    def apply_config(self, config: dict, first: bool = False):
        self.config = config
        self.session.limit = config["buffer"]
        self.session.set_refresh(config["refresh_events"], config["refresh_pictures"])
        self.waterfall.set_palette(config["palette"])
        if first:
            self.events.buttons["scroll"].setChecked(config["autoscroll"])
        else:
            self.settings.set("config", config)
        tr.set(config["language"])

    def show_settings(self):
        dialog = SettingsDialog(self, self.config, str(self.folder))
        if dialog.exec():
            self.apply_config({**self.config, **dialog.values()})

    def show_about(self):
        text = resources.files("gsmr_analyzer").joinpath("data/THIRD-PARTY-NOTICES.txt").read_text(encoding="utf-8")
        AboutDialog(self, text).exec()

    # ---- mode and simulation
    def _may_leave(self) -> bool:
        return self.session.recording is None or message(self, QMessageBox.Icon.Question, APP_NAME, tr("scenario.confirm"), "button.yes", "button.no")

    def select_workspace(self, mode):
        if mode == Mode.LIVE_RF:
            self.update_state()
            self.open_lab("rf")
        else:
            self.set_mode(mode)

    def open_lab(self, key):
        from .laboratory import FixtureWindow, rf_window
        if key not in self.lab_windows:
            if key == "engines":
                from .engines import EngineLab
                win = EngineLab(self.open_lab)
            elif key == "s2":
                from .results_lab import ResultsLab
                win = ResultsLab()
            elif key == "etcs":
                win = FixtureWindow(self.lab_windows)
                win.run.rf.clicked.connect(lambda: self.open_lab("rf"))
                win.run.results.clicked.connect(lambda: self.open_lab("s2"))
            else:
                win = rf_window(self.folder)
            win.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            win.destroyed.connect(lambda: self.lab_windows.pop(key, None))
            self.lab_windows[key] = win
        win = self.lab_windows[key]
        win.showNormal()
        win.raise_()
        win.activateWindow()
        return win

    def set_mode(self, mode: Mode):
        """Change the operating mode. A live source starts only when the user presses Start; a replay needs an experiment."""
        if mode == Mode.REPLAY:
            if self.session.live:
                self.show_history()
        elif mode != self.session.mode and self._may_leave():
            self.session.set_mode(mode)
            self.notice.stop_producer()
        self.update_state()

    def choose(self, scenario: str):
        """Selecting a scenario while one is running starts the new one."""
        s = self.session
        if not self._may_leave():
            self.update_state()
            return
        running = s.state == RUNNING and s.mode == Mode.SIMULATION
        s.set_mode(Mode.SIMULATION)
        if s.state != STOPPED:
            s.stop()
        s.choose(scenario)
        if running:
            s.start_live()

    def start(self):
        self.session.start()

    def record(self):
        s = self.session
        if s.recording is not None:
            s.stop_recording()
        elif self.history_ready:
            s.leave_replay()
            s.start_recording(self._new_name())
        self.update_state()

    def _new_name(self) -> str:
        return f"{tr(f'scenario.{self.session.shown_scenario}')} {datetime.now():%Y-%m-%d %H:%M:%S}"

    def save(self):
        if self.session.events and self.history_ready:
            name = ask_name(self, tr("action.save"), self._new_name())
            if name:
                self.session.save(name)

    # ---- history
    def _history_opened(self, result):
        damaged, recovered = result
        self.history_ready = True
        self.update_state()
        if damaged:
            self.warn(tr("error.damaged", path=damaged))
        elif recovered:
            self.say(tr("history.recovered", count=recovered))

    def _history_failed(self, error):
        key = "error.newer" if isinstance(error, NewerDatabase) else "error.history"
        self.warn(tr(key, text=f"{type(error).__name__}: {error}"))

    def show_history(self) -> HistoryWindow | None:
        if not self.history_ready:
            return None
        if self.history is None:
            self.history = HistoryWindow(self, self.storage)
            self.history.open_requested.connect(self.session.open_experiment)
            self.history.deleted.connect(self._deleted)
        self.history.busy_id = (self.session.recording or {}).get("id")
        self.history.show()
        self.history.raise_()
        return self.history

    def _deleted(self, experiment: int):
        if (self.session.experiment or {}).get("id") == experiment:
            self.session.experiment = None  # what is on screen stays, but nothing more is written to it

    def edit_note(self, event):
        bookmark, note = self.session.marks.get(event.no, (False, ""))
        text = ask_text(self, tr("table.note"), note, f"{tr.ltr(event.uid)} {tr.ltr(event.name)}")
        if text is not None:
            self.session.set_mark(event.no, bookmark, text)

    def show_event(self, no: int):
        event = self.session.find(no)
        if event is not None:
            if not self.session.live and self.session.state != RUNNING:
                self.session.seek_to(event)
            self.session.select(event)
            row = self.events.row_of(event)
            if row is not None:
                self.events.buttons["scroll"].setChecked(False)
                self.events.view.scrollTo(self.events.model.index(row, 1))

    # ---- export
    def export(self, kind: str, path: str | None = None):
        events = list(self.events.model.rows)
        if not events:
            self.say(tr("export.nothing"))
            return
        if path is None:
            start = str(Path.home() / f"gsmr-analyzer-synthetic-{datetime.now():%Y%m%d-%H%M%S}.{kind}")
            path, _ = QFileDialog.getSaveFileName(self, tr(f"export.{kind}"), start, f"{kind.upper()} (*.{kind})")
            if not path:
                return
        s, marks, lang = self.session, dict(self.session.marks), tr.code
        meta = {"name": (s.experiment or {}).get("name", ""), "mode": s.mode, "scenario": s.shown_scenario,
                "seed": s.seed if s.shown_scenario in SCENARIOS else None,
                "parameters": s.params.as_dict() if s.shown_scenario in SCENARIOS else None,
                "declaration": s.replay.meta["declaration"] if s.replay else getattr(s.source, "sessions", []),
                "source_counters": asdict(s.status.counters) if s.live else None,
                "filtered": self.events.model.filter.active(), "events_in_buffer": len(s.events)}  # fmt: skip

        shown_as = "" if s.live else s.origin

        def work():
            if kind == "csv":
                return export_csv(Path(path), events, lambda e: describe(lang, e), marks, shown_as)
            return export_json(Path(path), events, lambda e: describe(lang, e), marks, meta, shown_as)

        self.storage.compute(work, lambda n: self.say(tr("export.done", count=f"{n:,}", path=path)),
                             lambda e: self.warn(tr("error.export", text=f"{type(e).__name__}: {e}")))  # fmt: skip

    # ---- state display
    def say(self, text: str):
        self.statusBar().showMessage(text, 6000)

    def warn(self, text: str):
        if self._closing:
            return
        box = QMessageBox(QMessageBox.Icon.Warning, APP_NAME, text, parent=self)
        box.setLayoutDirection(tr.direction)
        box.addButton(tr("button.ok"), QMessageBox.ButtonRole.AcceptRole)
        box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        box.open()

    def update_state(self):
        s, a = self.session, self.actions_
        a["start"].setEnabled(s.state != RUNNING)
        a["start"].setText(tr("action.resume" if s.state == PAUSED else "action.play" if not s.live
                               else "action.start" if s.mode == Mode.SIMULATION else "action.connect"))  # fmt: skip
        a["pause"].setEnabled(s.state == RUNNING and s.can_pause)
        a["stop"].setEnabled(s.state != STOPPED)
        a["record"].setEnabled(self.history_ready and (s.can_record or not s.live))
        a["record"].setChecked(s.recording is not None)
        a["record"].setText(tr("action.record_stop" if s.recording is not None else "action.record"))
        a["replay"].setEnabled(self.history_ready)
        a["save"].setEnabled(self.history_ready and s.can_record and bool(s.events or s.state == RUNNING))
        for name in ("previous", "next", "leave_replay"):
            a[name].setEnabled(not s.live)
        self.modes.setCurrentIndex(self.modes.findData(s.mode))
        for action in self.mode_group.actions():
            action.setChecked(action.data() == s.mode)
        self.scenario_item.setVisible(s.mode == Mode.SIMULATION)
        self.scenarios.setCurrentIndex(self.scenarios.findData(s.scenario))
        for action in self.scenario_group.actions():
            action.setChecked(s.mode == Mode.SIMULATION and action.data() == s.scenario)
        name = (s.experiment or {}).get("name") if not s.live else None
        provenance = tr(f"badge.{s.origin}")
        if s.mode == Mode.LIVE_RF and s.status.link != Link.CONNECTED:
            provenance = tr("badge.none")
        for label in (self.badge, self.cells["synthetic"]):
            label.setText(provenance)
            label.setToolTip(tr(f"origin.{s.origin}"))
            label.setStyleSheet(f"color: {theme.ORIGIN[s.origin]};")
        self.setWindowTitle(f"{name} – {APP_NAME}" if name else f"{APP_NAME} {__version__}")
        self.update_status()

    def update_status(self):
        s, c = self.session, self.cells
        state = f"{tr(f'mode.{s.mode}')} · {tr(f'state.{s.state}')}"
        if s.live and s.mode != Mode.SIMULATION:
            state += f" · {tr(f'link.{s.status.link}')}"
        if s.recording is not None:
            state = f"● {tr('state.recording')} · {state}"
        c["state"].setText(state)
        c["scenario"].setText(tr(f"scenario.{s.shown_scenario}") if s.shown_scenario else "")
        c["time"].setText(tr.ltr(format_time(s.t_ms)))
        second = int(s.t_ms // 1000) - 1
        rate = sum(s.stats.per_second[second - i] for i in range(3)) / 3 if s.state != STOPPED and second >= 2 else 0
        c["rate"].setText(tr("statusbar.rate", rate=f"{rate:.1f}"))
        c["total"].setText(tr("statusbar.total", total=f"{s.stats.total:,}"))
        lost = s.status.counters.dropped + s.status.counters.missing
        c["latency"].setText(tr("statusbar.latency", ms=f"{s.status.latency_ms:.0f}") if s.live and s.state == RUNNING else "")
        c["latency"].setToolTip(tr("source.latency.d"))
        c["lost"].setText(tr("statusbar.lost", count=f"{lost:,}") if s.live else "")
        c["lost"].setStyleSheet(f"color: {theme.STATUS['WARNING']};" if lost else "")
        if s.status.waiting:
            work = tr("statusbar.waiting")
        elif self.events.model.busy:
            work = tr("statusbar.filtering")
        elif self.storage.pending:
            work = tr("statusbar.storing")
        else:
            work = tr("statusbar.idle")
        c["processing"].setText(work)
        used = memory_mb()
        c["memory"].setText(tr("statusbar.memory", used=f"{used:.0f}") if used else "")

    # ---- shutdown
    def closeEvent(self, event):
        if not self._closing:
            self._closing = True
            for win in list(self.lab_windows.values()):
                win.close()
            self._pulse.stop()
            self.settings.update({"layout": self.layout_state(), "config": self.config,
                                  "geometry": bytes(self.saveGeometry().toBase64()).decode()})  # fmt: skip
            self.session.close()
            self.notice.stop_producer()
            self.storage.close()
            self.settings.close()
        super().closeEvent(event)
