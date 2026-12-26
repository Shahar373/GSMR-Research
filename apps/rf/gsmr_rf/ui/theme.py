"""Dark colours, close to those of GSMR Analyzer, so that the panel fits into its window."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPalette, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QApplication

BG, PANEL, RAISED, FIELD = "#12161b", "#1a1f26", "#232a33", "#0e1216"
LINE, LINE_STRONG = "#2b333d", "#414c59"
INK, INK_2, INK_3 = "#e8ecf1", "#a3adba", "#75808e"
ACCENT, SELECTION, WARNING, ERROR = "#338ced", "#1f4a7d", "#fbb315", "#ea5a5b"
TRACE, HOLD, CURSOR, MARKER = "#5fb0ff", "#8a7a4a", "#00c2a0", "#ffb38a"
# Each source has its own colour, and its name is always written out as well.
SOURCES = {"LIVE RF": ("#0b4a34", "#8df0c4"), "SIMULATION": ("#4a3500", "#ffd978"), "REPLAY": ("#3d2a63", "#d9c6ff"), "": ("#33383f", "#c5ccd6")}
PALETTE = ("#0a0d11", "#10305c", "#1a64a8", "#28a5b5", "#a5d66a", "#fdf3b0")  # rises steadily in lightness

QSS = f"""
QMainWindow, QScrollArea, QScrollArea > QWidget > QWidget {{ background: {BG}; }}
QToolTip {{ background: {RAISED}; color: {INK}; border: 1px solid {LINE_STRONG}; }}
QLabel, QCheckBox {{ background: transparent; }}
QGroupBox {{ border: 1px solid {LINE}; border-radius: 4px; margin-top: 10px; padding-top: 6px; font-weight: 600; }}
QGroupBox::title {{ subcontrol-origin: margin; padding: 0 5px; color: {INK_2}; }}
QPushButton {{ background: {RAISED}; border: 1px solid {LINE_STRONG}; border-radius: 3px; padding: 5px 12px; }}
QPushButton:hover {{ background: {LINE_STRONG}; }}
QPushButton:focus, QComboBox:focus {{ border-color: {ACCENT}; }}
QPushButton:disabled, QCheckBox:disabled, QLabel:disabled {{ color: {INK_3}; }}
QPushButton#start {{ background: #14603f; border-color: #2a9c6b; font-weight: 600; }}
QPushButton#start[running="true"] {{ background: #6b2323; border-color: #b34a4a; }}
QCheckBox::indicator {{ width: 13px; height: 13px; border: 1px solid {INK_3}; border-radius: 2px; background: {FIELD}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {INK}; }}
QCheckBox::indicator:focus {{ border-color: {ACCENT}; }}
QCheckBox::indicator:disabled {{ border-color: {LINE_STRONG}; background: {PANEL}; }}
QScrollBar {{ background: {BG}; border: none; }}
QScrollBar:vertical {{ width: 11px; }}
QScrollBar:horizontal {{ height: 11px; }}
QScrollBar::handle {{ background: {LINE_STRONG}; border-radius: 4px; margin: 2px; min-height: 28px; min-width: 28px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QComboBox {{ background: {FIELD}; border: 1px solid {LINE_STRONG}; border-radius: 3px; padding: 3px 5px; }}
QComboBox:disabled {{ color: {INK_3}; border-color: {LINE}; }}
QComboBox QAbstractItemView {{ background: {RAISED}; selection-background-color: {SELECTION}; }}
QTabWidget::pane {{ border: 1px solid {LINE}; }}
QTabBar::tab {{ background: {BG}; color: {INK_2}; padding: 5px 12px; border: 1px solid {LINE}; }}
QTabBar::tab:selected {{ background: {PANEL}; color: {INK}; border-top: 2px solid {ACCENT}; }}
QPlainTextEdit, QTableWidget {{ background: {PANEL}; border: none; gridline-color: {LINE}; }}
QHeaderView::section {{ background: {RAISED}; color: {INK_2}; border: none; padding: 3px; }}
QScrollArea {{ border: none; }}
QSplitter::handle {{ background: {LINE}; }}
QSlider::groove:horizontal {{ height: 4px; background: {LINE_STRONG}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {INK}; width: 12px; margin: -5px 0; border-radius: 6px; }}
QSlider::handle:horizontal:disabled {{ background: {INK_3}; }}
QMenuBar, QMenu {{ background: {RAISED}; }}
QMenuBar::item:selected, QMenu::item:selected {{ background: {SELECTION}; }}
QStatusBar {{ background: {RAISED}; }}
"""


def _font(names: tuple[str, ...], fallback: QFontDatabase.SystemFont, size: float) -> QFont:
    present = set(QFontDatabase.families())
    font = QFont(next((n for n in names if n in present), QFontDatabase.systemFont(fallback).family()))
    font.setPointSizeF(size)
    return font


def ui_font() -> QFont:
    return _font(("Segoe UI", "Noto Sans Hebrew", "DejaVu Sans"), QFontDatabase.SystemFont.GeneralFont, 9)


def mono_font(size: float = 9) -> QFont:
    return _font(("Cascadia Mono", "Consolas", "DejaVu Sans Mono"), QFontDatabase.SystemFont.FixedFont, size)


def pixmap(size: int) -> QPixmap:
    """The icon, drawn here: a spectrum over a waterfall."""
    result = QPixmap(size, size)
    result.fill(Qt.GlobalColor.transparent)
    p = QPainter(result)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 64, size / 64)
    p.setPen(QPen(QColor(LINE_STRONG), 2))
    p.setBrush(QColor(PANEL))
    p.drawRoundedRect(QRectF(2, 2, 60, 60), 11, 11)
    p.setPen(QPen(QColor(TRACE), 3.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in ((9, 34), (18, 32), (23, 34), (29, 11), (34, 33), (41, 24), (46, 34), (55, 33))]))
    p.setPen(Qt.PenStyle.NoPen)
    for row in range(3):
        for x, w, colour in ((9, 46, "#10305c"), (26, 6, "#fdf3b0"), (39, 4, "#28a5b5")):
            p.setBrush(QColor(colour))
            p.drawRect(QRectF(x, 40 + 6 * row, w, 4.4))
    p.end()
    return result


def icon() -> QIcon:
    result = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        result.addPixmap(pixmap(size))
    return result


def apply(app: QApplication) -> None:
    app.setStyle("Fusion")
    palette = QPalette()
    for role, colour in ((QPalette.ColorRole.Window, BG), (QPalette.ColorRole.WindowText, INK), (QPalette.ColorRole.Base, FIELD),
                         (QPalette.ColorRole.Text, INK), (QPalette.ColorRole.Button, RAISED), (QPalette.ColorRole.ButtonText, INK),
                         (QPalette.ColorRole.Highlight, SELECTION), (QPalette.ColorRole.HighlightedText, INK),
                         (QPalette.ColorRole.PlaceholderText, INK_3), (QPalette.ColorRole.Mid, LINE_STRONG), (QPalette.ColorRole.Light, LINE_STRONG)):  # fmt: skip
        palette.setColor(role, QColor(colour))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(INK_3))
    app.setPalette(palette)
    app.setFont(ui_font())
    app.setStyleSheet(QSS)
    app.setWindowIcon(icon())
