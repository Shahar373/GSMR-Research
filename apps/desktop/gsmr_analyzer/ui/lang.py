"""The active language. Widgets connect to ``changed`` and set their texts again."""

from __future__ import annotations

from PySide6.QtCore import QObject, Qt, Signal

from .. import i18n


class Language(QObject):
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.code = "en"

    @property
    def rtl(self) -> bool:
        return self.code in i18n.RTL

    @property
    def direction(self) -> Qt.LayoutDirection:
        return Qt.LayoutDirection.RightToLeft if self.rtl else Qt.LayoutDirection.LeftToRight

    def set(self, code: str) -> None:
        if code not in i18n.LANGUAGES:
            raise ValueError(code)
        if code != self.code:
            self.code = code
            self.changed.emit()

    def __call__(self, key: str, **values) -> str:
        return i18n.text(self.code, key, **values)

    def describe(self, event) -> str:
        return i18n.describe(self.code, event)

    def ltr(self, value: object) -> str:
        return i18n.ltr(value) if self.rtl else str(value)


tr = Language()
