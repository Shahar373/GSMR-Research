#!/usr/bin/env python3
"""Show decoded fixtures in the unmodified inspector widgets of the desktop analyser (session S6), without a screen.

    QT_QPA_PLATFORM=offscreen python3 tools/decoder/s6_trial.py PATH/apps/desktop PICTURE.png

Needs PySide6 and a checkout of the desktop branch. It only reads that checkout. Field names are added to the language
tables in memory, which the desktop application would have to do in its own way; see s6-integration-contract.md.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "decoder"), sys.argv[1]]

from gsmr_analyzer.ui.byteview import ByteSelection, ByteView  # noqa: E402
from gsmr_analyzer.ui.inspector import FieldTree  # noqa: E402
from gsmr_analyzer.ui.lang import Language  # noqa: E402
from PySide6.QtWidgets import QApplication, QHBoxLayout, QWidget  # noqa: E402

from railproto.fixtures import load_file  # noqa: E402
from railproto.inspector import wire_view  # noqa: E402
from railproto.records import timeline  # noqa: E402


class Shown:
    """The two members that the widgets use of an event."""

    def __init__(self, record):
        self.raw, self.result = record.raw, record.decoded()

    def decoded(self):
        return wire_view(self.result)


def main() -> int:
    app = QApplication([])
    texts, original, missing = {}, Language.__call__, set()

    def lookup(self, key, **values):
        if key in texts:
            return texts[key]
        if key.startswith("field."):
            missing.add(key)
        return original(self, key, **values)

    Language.__call__ = lookup
    selection = ByteSelection()
    window = QWidget()
    window.resize(1500, 620)
    layout = QHBoxLayout(window)
    tree, octets = FieldTree("advanced", selection), ByteView("hex", selection)
    layout.addWidget(tree, 3)
    layout.addWidget(octets, 2)
    window.show()
    shown = fields = same = 0
    picture = None
    for name in ("subset-076-6-3-excerpt.json", "lab-etcs.json"):
        for record in timeline(load_file(ROOT / "decoder/fixtures" / name)):
            e = Shown(record)
            for f in e.result.walk():
                texts[f"field.{f.name}"], texts[f"field.{f.name}.d"] = f.name, f.label
            selection.set_event(e)
            shown += 1
            for w in selection.decoded.walk():
                fields += 1
                selection.set_field(w)  # tree to octets
                assert selection.range == (w.offset, w.end) and selection.field is w
                if w.end > w.offset:
                    selection.set_bytes(w.offset, w.end - 1)  # octets to tree
                    same += selection.field is w
            app.processEvents()
            if picture is None and e.result.title.startswith("Message 3:"):
                picture = e
    selection.set_event(picture)
    tree.expandToDepth(2)
    selection.set_field(next(w for w in selection.decoded.walk() if w.key == "V_EMA"))
    app.processEvents()
    window.grab().save(sys.argv[2])
    print(f"{shown} messages shown, {fields} fields selected and highlighted; from octets back to the same field: {same}; missing texts: {len(missing)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
