#!/usr/bin/env python3
"""Show decoded fixtures in the unmodified inspector widgets of the desktop analyser (session S6), without a screen.

    QT_QPA_PLATFORM=offscreen python3 tools/decoder/s6_trial.py PATH/apps/desktop PICTURE.png

Needs PySide6 and a checkout of the desktop branch. It only reads that checkout. It also adds ``railproto.inspector.PARSERS`` to
the parser registry of the application, in memory, and reports the time of the display apart from the time of decoding. Field names are added to the language
tables in memory, which the desktop application would have to do in its own way; see s6-integration-contract.md.
"""

import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "decoder"), sys.argv[1]]

from gsmr_analyzer.core import events, parsers  # noqa: E402
from gsmr_analyzer.ui.byteview import ByteSelection, ByteView  # noqa: E402
from gsmr_analyzer.ui.inspector import FieldTree  # noqa: E402
from gsmr_analyzer.ui.lang import Language  # noqa: E402
from PySide6.QtWidgets import QApplication, QHBoxLayout, QWidget  # noqa: E402

from railproto.fixtures import load_file  # noqa: E402
from railproto.inspector import PARSERS, wire_view  # noqa: E402
from railproto.records import timeline  # noqa: E402


class Shown:
    """The two members that the widgets use of an event."""

    def __init__(self, record):
        self.raw, self.result = record.raw, record.decoded()
        self.view = wire_view(self.result)

    def decoded(self):
        return self.view


def ranks(seconds: list) -> str:
    s = sorted(seconds)
    return f"median {1000 * s[len(s) // 2]:.2f} ms, P95 {1000 * s[int(len(s) * 0.95)]:.2f} ms, P99 {1000 * s[int(len(s) * 0.99)]:.2f} ms"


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
    shown = fields = same = exact = opened = 0
    decoding, drawing = [], []
    parsers.PARSERS.update(PARSERS)
    picture = None
    for name in sorted((ROOT / "decoder/fixtures").glob("*.json")):
        for record in timeline(load_file(name)):
            t = perf_counter()
            e = Shown(record)
            decoding.append(perf_counter() - t)
            for f in e.result.walk():
                texts[f"field.{f.name}"], texts[f"field.{f.name}.d"] = f.name, f.label
            t = perf_counter()
            selection.set_event(e)
            app.processEvents()
            drawing.append(perf_counter() - t)
            shown += 1
            container = f"ETCS-{record.container}" + (f"-{record.system_version}" if record.container == "RADIO" else "")
            if container in PARSERS:  # through the registry and an event of the application, with octets only
                event = events.Event(shown, 0, "DL", "DATA", "x", next(iter(events.MESSAGES)), "x", "OK", 0, 0.0, 0, record.raw, container=container)
                opened += [f.key for f in event.decoded().walk()][:3] == [f.key for f in e.view.walk()][:3]
            for w in selection.decoded.walk():
                fields += 1
                selection.set_field(w)  # tree to octets
                assert selection.range == (w.offset, w.end) and selection.field is w
                if w.end > w.offset:
                    selection.set_bytes(w.offset, w.end - 1)  # octets to tree
                    same += selection.field is w
                bits = w.source.bit_offset, w.source.bit_end
                hit = e.result.field_for_bits(*bits)
                exact += (hit.bit_offset, hit.bit_end) == bits
            app.processEvents()
            if picture is None and name.name == "subset-076-6-3-excerpt.json" and e.result.title.startswith("Message 3:"):
                picture = e
    selection.set_event(picture)
    tree.expandToDepth(2)
    selection.set_field(next(w for w in selection.decoded.walk() if w.key == "V_EMA"))
    app.processEvents()
    window.grab().save(sys.argv[2])
    print(f"{shown} messages shown, {opened} of them also through the parser registry; missing texts: {len(missing)}")
    print(f"{fields} fields selected and highlighted; back to the same field from octets: {same}, from the exact bits: {exact}")
    print(f"decoding: {ranks(decoding)}\ndisplay (field list and octets, offscreen): {ranks(drawing)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
