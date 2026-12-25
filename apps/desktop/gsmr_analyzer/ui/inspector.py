"""Message inspector with three depths: simple, advanced and expert."""

from __future__ import annotations

from html import escape

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (QButtonGroup, QHBoxLayout, QHeaderView, QLabel, QSplitter, QStackedWidget, QTextBrowser, QToolButton,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)  # fmt: skip

from ..core import references
from ..core.catalogue import MESSAGES
from ..core.events import format_time
from ..core.export import utc_text
from ..core.wire import Field
from . import theme
from .byteview import ByteSelection, ByteView
from .lang import tr
from .session import Session

MODES = ("simple", "advanced", "expert")


class FieldTree(QTreeWidget):
    """Field hierarchy that follows the shared selection in both directions."""

    COLUMNS = {
        "advanced": ("field", "value", "unit", "meaning"),
        "expert": ("field", "offset", "length", "value", "valid"),
    }

    def __init__(self, kind: str, selection: ByteSelection):
        super().__init__()
        self.kind, self.selection = kind, selection
        self.setColumnCount(len(self.COLUMNS[kind]))
        self.setAlternatingRowColors(True)
        self.setIndentation(13)
        self.setUniformRowHeights(True)
        self.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.header().setMinimumSectionSize(28)
        self._items: dict[int, QTreeWidgetItem] = {}
        self._fields: dict[int, Field] = {}
        self._quiet = False
        widths = {"advanced": (130, 140, 58, 200), "expert": (112, 50, 54, 118, 44)}[kind]
        for i, w in enumerate(widths):
            self.setColumnWidth(i, w)
        self.itemSelectionChanged.connect(self._chosen)
        selection.event_changed.connect(self.fill)
        selection.changed.connect(self._follow)

    def fill(self):
        self._quiet = True
        self.clear()
        self._items, self._fields = {}, {}
        self.setHeaderLabels([tr(f"inspector.{c}") for c in self.COLUMNS[self.kind]])
        if self.selection.decoded:
            for f in self.selection.decoded.fields:
                self._add(self, f)
            self.expandToDepth(0)
        self._quiet = False
        self._follow()

    def _add(self, parent, f: Field):
        name = tr(f"field.{f.key}")
        if self.kind == "advanced":
            texts = [name, tr.ltr(f.value), tr.ltr(f.unit) if f.unit else "", tr(f"field.{f.key}.d")]
        else:
            texts = [name, str(f.offset), str(f.length), tr.ltr(f.value), tr("valid.yes") if f.valid else tr("valid.no")]
        item = QTreeWidgetItem(parent, texts)
        item.setFont(3 if self.kind == "expert" else 1, theme.mono_font())
        for i, text in enumerate(texts):
            item.setToolTip(i, text)
        if not f.valid:
            item.setForeground(0 if self.kind == "advanced" else 4, QBrush(QColor(theme.STATUS["ERROR"])))
        self._items[id(f)], self._fields[id(item)] = item, f
        for child in f.children:
            self._add(item, child)

    def _chosen(self):
        items = self.selectedItems()
        if items and not self._quiet:
            self.selection.set_field(self._fields.get(id(items[0])))

    def _follow(self):
        item = self._items.get(id(self.selection.field)) if self.selection.field else None
        self._quiet = True
        if item is None:
            self.clearSelection()
        elif not item.isSelected():
            self.setCurrentItem(item)
            self.scrollToItem(item)
        self._quiet = False


class Inspector(QWidget):
    event_requested = Signal(int)

    def __init__(self, session: Session, selection: ByteSelection):
        super().__init__()
        self.session, self.selection = session, selection
        self.title = QLabel()
        self.title.setTextFormat(Qt.TextFormat.RichText)
        self.title.setWordWrap(True)
        self.title.setMinimumWidth(80)
        self.stack = QStackedWidget()
        self.group = QButtonGroup(self)
        bar = QHBoxLayout()
        bar.setSpacing(2)
        self.buttons = {}
        for i, mode in enumerate(MODES):
            button = QToolButton()
            button.setCheckable(True)
            self.group.addButton(button, i)
            self.buttons[mode] = button
            bar.addWidget(button)
        bar.addStretch(1)
        self.group.idClicked.connect(self.stack.setCurrentIndex)

        self.simple = QTextBrowser()
        self.references = QTextBrowser()
        for browser in (self.simple, self.references):
            browser.setOpenLinks(False)
            browser.anchorClicked.connect(self._link)
        self.fields = FieldTree("advanced", selection)
        self.expert_fields = FieldTree("expert", selection)
        self.bytes = ByteView("hex", selection)
        self.issues = QTextBrowser()
        advanced = QSplitter(Qt.Orientation.Vertical)
        advanced.addWidget(self.fields)
        advanced.addWidget(self.references)
        advanced.setSizes([300, 260])
        expert = QSplitter(Qt.Orientation.Vertical)
        for w in (self.issues, self.expert_fields, self.bytes):
            expert.addWidget(w)
        expert.setSizes([80, 260, 190])
        for w in (self.simple, advanced, expert):
            self.stack.addWidget(w)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(4)
        layout.addLayout(bar)
        layout.addWidget(self.title)
        layout.addWidget(self.stack, 1)
        self.set_mode("simple")
        session.selected.connect(selection.set_event)
        session.marks_changed.connect(lambda no: selection.event and selection.event.no == no and self.fill())
        selection.event_changed.connect(self.fill)
        tr.changed.connect(self.retranslate)
        self.retranslate()

    @property
    def mode(self) -> str:
        return MODES[self.stack.currentIndex()]

    def set_mode(self, mode: str) -> None:
        i = MODES.index(mode)
        self.group.button(i).setChecked(True)
        self.stack.setCurrentIndex(i)

    def _link(self, url: QUrl):
        if url.scheme() == "event":
            self.event_requested.emit(int(url.path()))

    def retranslate(self):
        for mode, button in self.buttons.items():
            button.setText(tr(f"inspector.{mode}"))
            button.setToolTip(tr(f"inspector.{mode}.d"))
        self.fields.fill()
        self.expert_fields.fill()
        self.fill()

    # ---- content
    def fill(self):
        e = self.selection.event
        if e is None:
            self.title.setText(f'<span style="color:{theme.INK_2}">{tr("inspector.none")}</span>')
            for browser in (self.simple, self.references, self.issues):
                browser.clear()
            return
        colour, state = theme.DIRECTION[e.direction], theme.STATUS[e.status]
        self.title.setText(
            f'<div dir="{"rtl" if tr.rtl else "ltr"}"><b>{tr.ltr(escape(e.name))}</b><br><span style="color:{colour}">{tr.ltr(theme.DIRECTION_MARK[e.direction])}</span>'
            f' &nbsp;<span style="color:{state}">{theme.STATUS_MARK[e.status]} {tr(f"status.{e.status}")}</span>'
            f' &nbsp;<span style="color:{theme.ORIGIN[self.session.provenance(e)]}">{tr.ltr(self.session.provenance(e))}</span>'
            f' &nbsp;<span style="color:{theme.INK_2}">{tr.ltr(format_time(e.t_ms))} &nbsp;{tr.ltr(e.uid)}</span></div>'
        )
        self.simple.setHtml(self._page(self._simple(e)))
        self.references.setHtml(self._page(self._references(e)))
        self.issues.setHtml(self._page(self._issues()))

    def _page(self, body: str) -> str:
        direction = "rtl" if tr.rtl else "ltr"
        return (f"<html><head><style>h4{{color:{theme.INK_2};margin:9px 0 2px 0}} p{{margin:2px 0 5px 0}} a{{color:#6aabf1;"
                f"text-decoration:none}}</style></head><body dir='{direction}'>{body}</body></html>")  # fmt: skip

    def _simple(self, e) -> str:
        parts = [f"<p style='font-size:11pt'>{escape(tr.describe(e))}</p>"]
        for part in ("e", "p"):
            parts.append(f"<h4>{tr('inspector.explain' if part == 'e' else 'inspector.purpose')}</h4><p>{escape(tr(f'msg.{e.msg}.{part}'))}</p>")
        if e.status != "OK":
            parts.append(f"<h4>{tr('column.status')}</h4><p>{escape(tr(f'status.{e.status}.d'))}</p>")
        bookmark, note = self.session.marks.get(e.no, (False, ""))
        if note:
            parts.append(f"<h4>{tr('inspector.note')}</h4><p>{escape(note)}</p>")
        related = self.session.related(e)
        rows = "".join(
            f"<p><a href='event:{r.no}'>{tr.ltr(r.uid)}</a> {tr.ltr(theme.DIRECTION_MARK[r.direction])} {tr.ltr(r.name)}"
            f"<br><span style='color:{theme.INK_2}'>{escape(tr.describe(r))}</span></p>" for r in related)  # fmt: skip
        parts.append(f"<h4>{tr('inspector.related')}</h4>{rows or '<p>' + tr('inspector.unrelated') + '</p>'}")
        parts.append(f"<h4>{tr('column.origin')}</h4>{self._origin(e)}<p style='color:{theme.INK_2}'>{tr('synthetic.event')}</p>")
        return "".join(parts)

    def _origin(self, e) -> str:
        shown = self.session.provenance(e)
        words = f"<b><span style='color:{theme.ORIGIN[shown]}'>{tr.ltr(shown)}</span></b> {tr(f'origin.{shown}')}"
        if shown != e.origin:
            words += f"<br>{tr('origin.first')}: <span style='color:{theme.ORIGIN[e.origin]}'>{tr.ltr(e.origin)}</span> {tr(f'origin.{e.origin}')}"
        if e.utc_us:
            words += f"<br>{tr('origin.source')}: {tr.ltr(escape(e.source))} · {tr.ltr(utc_text(e.utc_us).replace('T', ' ')[:23])} UTC"
        return f"<p>{words}</p>"

    def _references(self, e) -> str:
        m = MESSAGES[e.msg]
        facts, conflicts = [], []
        for ref in m.refs:
            r = references.requirement(ref)
            source = f"{r['specification']}, {r['section']}" if r["section"] else r["specification"]
            line = (f"<p><b>{tr.ltr(ref)}</b> <span style='color:{theme.INK_2}'>{tr.ltr(escape(source))} · {tr.ltr(r['classification'])}</span>"
                    f"<br><span dir='ltr'>{tr.ltr(escape(r['description']))}</span></p>")  # fmt: skip
            (facts if r["research_status"] == "VERIFIED_PRIMARY" else conflicts).append(line)
        questions = [f"<p><b>{tr.ltr(q)}</b> <span dir='ltr'>{tr.ltr(escape(references.question(q)['text']))}</span></p>" for q in m.questions]
        parts = []
        for key, colour, content in (
            ("fact", theme.STATUS["OK"], "".join(facts)),
            ("illustration", theme.ACCENT, f"<p>{escape(tr(f'msg.{e.msg}.e'))}</p>"),
            ("fiction", theme.STATUS["WARNING"], f"<p>{tr('evidence.fiction.body')}</p>"),
            ("open", theme.STATUS["LOST"], "".join(conflicts + questions)),
        ):
            parts.append(f"<h4><span style='color:{colour}'>■</span> {tr(f'evidence.{key}')}</h4>{content or '<p>' + tr('evidence.none') + '</p>'}")
        return "".join(parts)

    def _issues(self) -> str:
        issues = self.selection.decoded.issues
        if not issues:
            return f"<p style='color:{theme.STATUS['OK']}'>✓ {tr('valid.all')}</p>"
        return "".join(
            f"<p><span style='color:{theme.STATUS[i.severity]}'>{theme.STATUS_MARK[i.severity]} {tr.ltr(i.code)}</span> "
            f"{escape(tr(f'issue.{i.code}'))} <span style='color:{theme.INK_2}'>{tr.ltr(f'@{i.offset}+{i.length} {escape(i.detail)}')}</span></p>"
            for i in issues)  # fmt: skip
