"""Settings, notes, names, confirmation and about dialogs."""

from __future__ import annotations

from PySide6.QtCore import Qt, QUrl, qVersion
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                               QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QTabWidget, QTextBrowser, QVBoxLayout, QWidget)  # fmt: skip

from .. import APP_NAME, RELEASE_LABEL, __version__
from ..i18n import LANGUAGES
from . import theme
from .lang import tr

DEFAULTS = {"language": "en", "buffer": 100_000, "palette": "blue", "restore_layout": True, "autoscroll": True, "autostart": True,
            "refresh_events": 30, "refresh_pictures": 25}  # fmt: skip
REFRESH_HZ = (5, 10, 15, 20, 25, 30, 60)


class Dialog(QDialog):
    def __init__(self, parent, title: str):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setLayoutDirection(tr.direction)
        self.body = QVBoxLayout(self)

    def buttons(self, accept: str = "button.ok", cancel: bool = True) -> QDialogButtonBox:
        box = QDialogButtonBox()
        ok = box.addButton(tr(accept), QDialogButtonBox.ButtonRole.AcceptRole)
        ok.setDefault(True)
        if cancel:
            box.addButton(tr("button.cancel"), QDialogButtonBox.ButtonRole.RejectRole)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        self.body.addWidget(box)
        return box


def ask_name(parent, title: str, value: str) -> str | None:
    d = Dialog(parent, title)
    d.body.addWidget(QLabel(tr("history.name")))
    edit = QLineEdit(value)
    edit.setMaxLength(200)
    edit.setMinimumWidth(340)
    edit.selectAll()
    d.body.addWidget(edit)
    d.buttons()
    return edit.text().strip() or None if d.exec() else None


def ask_text(parent, title: str, value: str, hint: str = "") -> str | None:
    d = Dialog(parent, title)
    if hint:
        label = QLabel(hint)
        label.setWordWrap(True)
        d.body.addWidget(label)
    edit = QPlainTextEdit(value)
    edit.setMinimumSize(380, 120)
    d.body.addWidget(edit)
    d.buttons()
    return edit.toPlainText().strip() if d.exec() else None


def message(parent, icon: QMessageBox.Icon, title: str, text: str, yes: str = "button.ok", no: str | None = None) -> bool:
    box = QMessageBox(icon, title, text, parent=parent)
    box.setLayoutDirection(tr.direction)
    accept = box.addButton(tr(yes), QMessageBox.ButtonRole.AcceptRole)
    if no:
        cancel = box.addButton(tr(no), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
    box.exec()
    return box.clickedButton() is accept


class SettingsDialog(Dialog):
    def __init__(self, parent, values: dict, folder: str):
        super().__init__(parent, tr("settings.title"))
        form = QFormLayout()
        self.language = QComboBox()
        for code in LANGUAGES:
            self.language.addItem(tr(f"language.{code}"), code)
        self.language.setCurrentIndex(self.language.findData(values["language"]))
        self.palette_box = QComboBox()
        for name in theme.PALETTES:
            self.palette_box.addItem(tr(f"palette.{name}"), name)
        self.palette_box.setCurrentIndex(self.palette_box.findData(values["palette"]))
        self.buffer = QSpinBox()
        self.buffer.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.buffer.setRange(1_000, 500_000)
        self.buffer.setSingleStep(10_000)
        self.buffer.setGroupSeparatorShown(True)
        self.buffer.setValue(values["buffer"])
        form.addRow(tr("settings.language"), self.language)
        form.addRow(tr("settings.palette"), self.palette_box)
        form.addRow(tr("settings.buffer"), self.buffer)
        self.rates = {}
        for key in ("refresh_events", "refresh_pictures"):
            box = self.rates[key] = QComboBox()
            box.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            for hz in REFRESH_HZ:
                box.addItem(f"{hz} Hz", hz)
            box.setCurrentIndex(max(0, box.findData(values[key])))
            form.addRow(tr(f"settings.{key}"), box)
        self.checks = {}
        for key in ("restore_layout", "autoscroll", "autostart"):
            self.checks[key] = QCheckBox(tr(f"settings.{key}"))
            self.checks[key].setChecked(values[key])
            form.addRow("", self.checks[key])
        where = QLineEdit(folder)
        where.setReadOnly(True)
        where.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        where.setMinimumWidth(300)
        show = QPushButton(tr("settings.open_folder"))
        show.setAutoDefault(False)
        show.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(folder)))
        row = QHBoxLayout()
        row.addWidget(where, 1)
        row.addWidget(show)
        form.addRow(tr("settings.folder"), row)
        self.body.addLayout(form)
        note = QLabel(tr("settings.note"))
        note.setProperty("role", "muted")
        note.setWordWrap(True)
        self.body.addWidget(note)
        self.buttons("button.save")

    def values(self) -> dict:
        return {
            "language": self.language.currentData(), "palette": self.palette_box.currentData(), "buffer": self.buffer.value(),
            **{k: b.currentData() for k, b in self.rates.items()}, **{k: c.isChecked() for k, c in self.checks.items()},
        }  # fmt: skip


class AboutDialog(Dialog):
    def __init__(self, parent, notices: str):
        super().__init__(parent, tr("about.title"))
        head = QHBoxLayout()
        picture = QLabel()
        picture.setPixmap(theme.app_pixmap(64))
        head.addWidget(picture)
        title = QLabel(f"<h2>{APP_NAME}</h2>{tr.ltr(f'{__version__} {RELEASE_LABEL}')}<br>{tr.ltr(f'Qt {qVersion()}')}")
        head.addWidget(title, 1)
        self.body.addLayout(head)
        tabs = QTabWidget()
        for key, content in (("about.scope", tr("about.scope.body")), ("about.licences", None)):
            view = QTextBrowser()
            view.setOpenExternalLinks(True)
            if content is None:
                view.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
                view.setFont(theme.mono_font(8.5))
                view.setPlainText(notices)
            else:
                view.setHtml(f"<body dir='{'rtl' if tr.rtl else 'ltr'}'>{content}</body>")
            tabs.addTab(view, tr(key))
        tabs.setMinimumSize(560, 300)
        self.body.addWidget(tabs)
        self.buttons(cancel=False)


def labelled(text: str, widget: QWidget) -> QHBoxLayout:
    row = QHBoxLayout()
    label = QLabel(text)
    label.setBuddy(widget)
    row.addWidget(label)
    row.addWidget(widget, 1)
    return row
