"""Dark theme, colours and icons. All artwork is drawn here; nothing is taken from another product."""

from __future__ import annotations

from functools import cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

BG, PANEL, RAISED, FIELD = "#12161b", "#1a1f26", "#232a33", "#0e1216"
LINE, LINE_STRONG = "#2b333d", "#414c59"
INK, INK_2, INK_3 = "#e8ecf1", "#a3adba", "#75808e"
ACCENT = "#338ced"
SELECTION = "#1f4a7d"
DIRECTION = {"UL": "#e76624", "DL": "#338ced", "SYS": "#00a888"}  # checked for colour vision deficiency on PANEL
DIRECTION_MARK = {"UL": "▲ UL", "DL": "▼ DL", "SYS": "◆ SYS"}
STATUS = {"OK": "#0aac23", "WARNING": "#fbb315", "ERROR": "#ea5a5b", "LOST": "#f18a59"}
ORIGIN = {"SIMULATED": "#ffd978", "REPLAYED": "#8fbcf7", "LAB_GENERATED": "#7fd6bd", "MEASURED": "#ee9be0",
          "IMPORTED": "#c3c9d1"}  # always beside the word
STATUS_MARK = {"OK": "✓", "WARNING": "!", "ERROR": "✕", "LOST": "∅"}
PALETTES = {  # one hue each, dark for low levels
    "blue": ("#0e1216", "#0e3d7e", "#1b64be", "#519ced", "#cce3fd"),
    "amber": ("#0e1216", "#5a2c08", "#b2560f", "#f2a14a", "#fff0d6"),
    "gray": ("#0e1216", "#33383f", "#6b727c", "#b0b6be", "#ffffff"),
}

QSS = f"""
* {{ outline: none; }}
QWidget {{ background: {BG}; color: {INK}; }}
QToolTip {{ background: {RAISED}; color: {INK}; border: 1px solid {LINE_STRONG}; padding: 3px 5px; }}
QMainWindow::separator {{ background: {BG}; width: 4px; height: 4px; }}
QMainWindow::separator:hover {{ background: {ACCENT}; }}
QLabel, QCheckBox, QRadioButton {{ background: transparent; }}
QLabel[role="muted"] {{ color: {INK_2}; }}
QLabel[role="kpi"] {{ font-size: 15pt; font-weight: 600; }}
QLabel[role="badge"] {{ background: {BG}; border: 1px solid {LINE_STRONG}; border-radius: 3px; padding: 2px 8px; font-weight: 600; }}
QFrame[role="notice"] {{ background: {RAISED}; border: none; border-bottom: 1px solid {LINE}; }}
QDockWidget {{ color: {INK_2}; font-weight: 600; }}
QDockWidget::title {{ background: {RAISED}; padding: 4px 8px; border-bottom: 1px solid {LINE}; text-align: left; }}
QDockWidget > QWidget {{ background: {PANEL}; border: 1px solid {LINE}; border-top: none; }}
QToolBar {{ background: {RAISED}; border: none; border-bottom: 1px solid {LINE}; spacing: 3px; padding: 3px 5px; }}
QToolBar::separator {{ background: {LINE_STRONG}; width: 1px; margin: 4px 4px; }}
QToolButton {{ background: transparent; border: 1px solid transparent; border-radius: 3px; padding: 3px 6px; color: {INK}; }}
QToolButton:hover {{ background: {LINE}; }}
QToolButton:focus {{ border-color: {ACCENT}; }}
QToolButton:checked {{ background: {SELECTION}; border-color: {ACCENT}; }}
QToolButton:disabled {{ color: {INK_3}; }}
QPushButton {{ background: {RAISED}; border: 1px solid {LINE_STRONG}; border-radius: 3px; padding: 4px 12px; }}
QPushButton:hover {{ background: {LINE_STRONG}; }}
QPushButton:focus {{ border-color: {ACCENT}; }}
QPushButton:default {{ background: {SELECTION}; border-color: {ACCENT}; }}
QPushButton:disabled {{ color: {INK_3}; border-color: {LINE}; }}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit {{ background: {FIELD}; border: 1px solid {LINE_STRONG};
    border-radius: 3px; padding: 2px 5px; selection-background-color: {SELECTION}; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QPlainTextEdit:focus {{ border-color: {ACCENT}; }}
QComboBox QAbstractItemView {{ background: {RAISED}; border: 1px solid {LINE_STRONG}; selection-background-color: {SELECTION}; }}
QMenuBar {{ background: {RAISED}; }}
QMenuBar::item {{ background: transparent; padding: 3px 9px; }}
QMenuBar::item:selected, QMenu::item:selected {{ background: {SELECTION}; }}
QMenu {{ background: {RAISED}; border: 1px solid {LINE_STRONG}; }}
QMenu::item {{ background: transparent; padding: 4px 24px; }}
QMenu::item:disabled {{ color: {INK_3}; }}
QMenu::separator {{ height: 1px; background: {LINE_STRONG}; margin: 3px 6px; }}
QStatusBar {{ background: {RAISED}; border-top: 1px solid {LINE}; }}
QStatusBar::item {{ border: none; }}
QAbstractItemView {{ background: {PANEL}; alternate-background-color: #1e242c; border: none; gridline-color: {LINE};
    selection-background-color: {SELECTION}; selection-color: {INK}; }}
QHeaderView {{ background: {RAISED}; }}
QHeaderView::section {{ background: {RAISED}; color: {INK_2}; border: none; border-right: 1px solid {LINE};
    border-bottom: 1px solid {LINE}; padding: 3px 4px; font-weight: 600; }}
QTabBar::tab {{ background: {BG}; color: {INK_2}; padding: 4px 11px; border: 1px solid {LINE}; }}
QTabBar::tab:selected {{ background: {PANEL}; color: {INK}; border-top: 2px solid {ACCENT}; }}
QTabBar::tab:hover {{ color: {INK}; }}
QTabWidget::pane {{ border: 1px solid {LINE}; }}
QTextBrowser {{ background: {PANEL}; border: none; }}
QSlider {{ background: transparent; }}
QSlider::groove:horizontal {{ height: 4px; background: {LINE_STRONG}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {INK}; width: 11px; margin: -5px 0; border-radius: 5px; }}
QSlider::handle:horizontal:hover, QSlider::handle:horizontal:focus {{ background: {ACCENT}; }}
QSlider::handle:horizontal:disabled {{ background: {INK_3}; }}
QProgressBar {{ background: {FIELD}; border: 1px solid {LINE}; border-radius: 2px; text-align: center; }}
QProgressBar::chunk {{ background: {ACCENT}; }}
QScrollBar:vertical {{ background: {PANEL}; width: 11px; margin: 0; }}
QScrollBar:horizontal {{ background: {PANEL}; height: 11px; margin: 0; }}
QScrollBar::handle {{ background: {LINE_STRONG}; border-radius: 4px; min-height: 24px; min-width: 24px; margin: 2px; }}
QScrollBar::handle:hover {{ background: {INK_3}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; width: 0; height: 0; }}
QCheckBox::indicator {{ width: 13px; height: 13px; border: 1px solid {INK_3}; border-radius: 2px; background: {FIELD}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; }}
QGroupBox {{ border: 1px solid {LINE}; border-radius: 3px; margin-top: 9px; padding-top: 6px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 8px; color: {INK_2}; }}
"""


@cache
def _first_font(names: tuple[str, ...], fallback: QFontDatabase.SystemFont) -> str:
    present = set(QFontDatabase.families())
    return next((n for n in names if n in present), QFontDatabase.systemFont(fallback).family())


def ui_font() -> QFont:
    return QFont(_first_font(("Segoe UI", "Noto Sans Hebrew UI", "DejaVu Sans"), QFontDatabase.SystemFont.GeneralFont), 9)


def mono_font(size: float = 9) -> QFont:
    font = QFont(_first_font(("Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Liberation Mono"), QFontDatabase.SystemFont.FixedFont))
    font.setPointSizeF(size)
    font.setStyleHint(QFont.StyleHint.Monospace)
    return font


def apply(app: QApplication) -> None:
    app.setStyle("Fusion")
    p = QPalette()
    for role, colour in (
        (QPalette.ColorRole.Window, BG), (QPalette.ColorRole.WindowText, INK), (QPalette.ColorRole.Base, PANEL),
        (QPalette.ColorRole.AlternateBase, "#1e242c"), (QPalette.ColorRole.Text, INK), (QPalette.ColorRole.Button, RAISED),
        (QPalette.ColorRole.ButtonText, INK), (QPalette.ColorRole.Highlight, SELECTION), (QPalette.ColorRole.HighlightedText, INK),
        (QPalette.ColorRole.ToolTipBase, RAISED), (QPalette.ColorRole.ToolTipText, INK), (QPalette.ColorRole.PlaceholderText, INK_3),
        (QPalette.ColorRole.Link, "#6aabf1"),
    ):  # fmt: skip
        p.setColor(role, QColor(colour))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText, QPalette.ColorRole.WindowText):
        p.setColor(QPalette.ColorGroup.Disabled, role, QColor(INK_3))
    app.setPalette(p)
    app.setFont(ui_font())
    app.setStyleSheet(QSS)
    app.setWindowIcon(app_icon())


_ICONS = {
    "play": '<path d="M6 4l13 8-13 8z" fill="{c}"/>',
    "pause": '<path d="M6 4h4v16H6zM14 4h4v16h-4z" fill="{c}"/>',
    "stop": '<rect x="5" y="5" width="14" height="14" rx="1.5" fill="{c}"/>',
    "record": '<circle cx="12" cy="12" r="7" fill="#ea5a5b"/>',
    "replay": '<path d="M5 12a7 7 0 1 0 2.4-5.3" {s}/><path d="M8 2v5.5h5.5" {s}/>',
    "previous": '<path d="M5 4h3v16H5zM20 4L9 12l11 8z" fill="{c}"/>',
    "next": '<path d="M16 4h3v16h-3zM4 4l11 8-11 8z" fill="{c}"/>',
    "settings": '<path d="M4 7h9M17 7h3M4 17h3M11 17h9" {s}/><circle cx="15" cy="7" r="2.3" {s}/><circle cx="9" cy="17" r="2.3" {s}/>',
    "language": '<circle cx="12" cy="12" r="8.2" {s}/><path d="M4 12h16M12 4c5 5 5 11 0 16M12 4c-5 5-5 11 0 16" {s}/>',
    "history": '<rect x="4" y="5" width="16" height="4" {s}/><path d="M5.5 9v10h13V9M10 13h4" {s}/>',
    "save": '<path d="M12 4v10M8 10.5l4 4 4-4M5 19h14" {s}/>',
    "clear": '<path d="M6 6l12 12M18 6L6 18" {s}/>',
    "freeze": '<path d="M12 3v18M4.5 7.5l15 9M19.5 7.5l-15 9" {s}/>',
    "scroll": '<path d="M12 4v12M7 11.5l5 5 5-5M5 20h14" {s}/>',
    "bookmark": '<path d="M7 4h10v16l-5-4-5 4z" {s}/>',
    "filter": '<path d="M4 5h16l-6 7.5V19l-4-2v-4.5z" {s}/>',
    "export": '<path d="M12 15V4M8 7.5l4-4 4 4M5 14v6h14v-6" {s}/>',
    "copy": '<rect x="8" y="8" width="12" height="12" {s}/><path d="M5 16V4h12" {s}/>',
}


def _svg_pixmap(svg: str, size: int) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode())).render(painter, QRectF(0, 0, size, size))
    painter.end()
    return pixmap


def icon(name: str) -> QIcon:
    result = QIcon()
    for mode, colour in ((QIcon.Mode.Normal, INK), (QIcon.Mode.Disabled, INK_3)):
        stroke = f'fill="none" stroke="{colour}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
        body = _ICONS[name].replace("{c}", colour).replace("{s}", stroke)
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{body}</svg>'
        for size in (16, 24, 32, 48):
            result.addPixmap(_svg_pixmap(svg, size), mode)
    return result


APP_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect x="2" y="2" width="60" height="60" rx="11"
 fill="#1a1f26" stroke="#414c59" stroke-width="2"/><path d="M9 40h7l4-9 5 14 6-31 6 34 5-15 4 7h9" fill="none" stroke="#338ced"
 stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/><path d="M12 53h40M17 49v8M27 49v8M37 49v8M47 49v8"
 stroke="#e76624" stroke-width="2.6"/></svg>"""


def app_icon() -> QIcon:
    result = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        result.addPixmap(_svg_pixmap(APP_SVG, size))
    return result


def app_pixmap(size: int) -> QPixmap:
    return _svg_pixmap(APP_SVG, size)
