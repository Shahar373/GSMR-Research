"""Separate measurement and fixture windows owned by the desktop."""
from pathlib import Path
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (QComboBox, QLabel, QMainWindow, QPlainTextEdit,
                               QSplitter, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from .lang import tr

if getattr(sys, "frozen", False):
    fixtures = Path(sys._MEIPASS) / "fixtures"
else:
    root = Path(__file__).resolve().parents[4]
    for part in ("decoder", "apps/rf"):
        if str(root / part) not in sys.path:
            sys.path.append(str(root / part))
    fixtures = root / "decoder/fixtures"


def rf_window(folder):
    from gsmr_rf.ui import theme
    from gsmr_rf.ui.app import MainWindow
    from gsmr_rf.ui.lang import tr as rf_tr
    from gsmr_rf.ui.session import RfSession

    rf_tr.set(tr.code)
    session = RfSession()
    try:
        window = MainWindow(session, folder / "rf")
        window.setStyleSheet(theme.QSS)
        return window
    except Exception:
        session.close()
        raise


class FixtureWindow(QMainWindow):
    """Read only packaged fixtures. Bit zero is the first octet's MSB."""

    def __init__(self, windows=None):
        super().__init__()
        from railproto.fixtures import load_file
        self.samples = [f for p in sorted(fixtures.glob("*.json")) for f in load_file(p)]
        if not self.samples:
            raise FileNotFoundError(str(fixtures))
        self.resize(1040, 720)
        self.setWindowTitle("ETCS • Offline")
        body = QWidget()
        self.setCentralWidget(body)
        layout = QVBoxLayout(body)
        self.combo = QComboBox()
        self.combo.addItems([f"{f.kind}   {f.id}" for f in self.samples])
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.split = QSplitter(Qt.Orientation.Vertical)
        self.tree = QTreeWidget()
        self.tree.setColumnCount(5)
        self.tree.setHeaderLabels(["Field", "Bits [start, end)", "Value", "Description", "Reference"])
        self.tree.setColumnWidth(1, 158)
        self.tree.setColumnWidth(0, 260)
        self.tree.setColumnWidth(3, 275)
        self.bits = QPlainTextEdit()
        self.hex = QPlainTextEdit()
        for w in (self.bits, self.hex):
            w.setReadOnly(True)
            w.setStyleSheet("font-family: Consolas, monospace;")
        for w in (self.tree, self.bits, self.hex):
            self.split.addWidget(w)
        from .fixture_run import FixtureRun
        self.run = FixtureRun(self, windows if windows is not None else {})
        self.split.insertWidget(0, self.run)
        self.split.setSizes([180, 260, 95, 65])
        self.combo.activated.connect(lambda: self.run.pause())
        self.combo.activated.connect(lambda: self.run.refresh())
        for w in (self.combo, self.summary, self.split):
            layout.addWidget(w)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.combo.currentIndexChanged.connect(self.render)
        self.tree.currentItemChanged.connect(self.highlight)
        self.bits.cursorPositionChanged.connect(self.locate)
        self.render()

    def render(self):
        from railproto.inspector import document
        f = self.samples[self.combo.currentIndex()]
        d = document(f)
        self.tree.setHeaderLabels(["שדה", "טווח ביטים", "ערך", "תיאור", "מקור"] if tr.rtl else
                                  ["Field", "Bits [start, end)", "Value", "Description", "Reference"])
        self.tree.clear()
        self.items = {}
        self.bits.setPlainText("".join(f"{b:08b}" for b in f.data)[:f.bit_length])
        self.hex.setPlainText(f.data.hex(" "))
        notice = "נתוני בדיקה בלבד. ההודעה לא נקלטה ולא אומתה." if tr.code == "he" else d["notice"]
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        self.summary.setText(f"{d['verdict']}  •  {f.origin}  •  {d['version']['system']}  •  {notice}\n"
                             + "  ".join(i["code"] for i in d["issues"]))
        self.summary.setToolTip(str(d["provenance"]))
        for n in d["nodes"]:
            a, size = n["bit_offset"], n["bit_length"]
            end = a + size
            item = QTreeWidgetItem(self.items.get(n["parent"], self.tree), [
                n["name"], f"{a}–{end}", str(n.get("display") or ""), n[tr.code], n["clause"] or ""])
            item.setData(0, Qt.ItemDataRole.UserRole, (a, end))
            item.setToolTip(0, n["state"])
            self.items[n["id"]] = item
        self.tree.expandToDepth(1)

    def highlight(self, item, previous=None):
        if item is None:
            return
        a, b = item.data(0, Qt.ItemDataRole.UserRole)
        for w, start, end in ((self.bits, a, b), (self.hex, 3*(a//8), 3*((b+7)//8)-1)):
            cursor = w.textCursor()
            limit = w.document().characterCount()-1
            cursor.setPosition(min(start, limit))
            cursor.setPosition(min(max(start, end), limit), QTextCursor.MoveMode.KeepAnchor)
            w.setTextCursor(cursor)

    def locate(self):
        cursor = self.bits.textCursor()
        if cursor.hasSelection():
            return
        pos = cursor.position()
        for item in reversed(self.items.values()):
            a, b = item.data(0, Qt.ItemDataRole.UserRole)
            if a <= pos < b:
                self.tree.setCurrentItem(item)
                break
