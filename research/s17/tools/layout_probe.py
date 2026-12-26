#!/usr/bin/env python3
"""Measure the fixture window in English and Hebrew and take pictures. Set QT_SCALE_FACTOR before the start.

Usage: QT_SCALE_FACTOR=1.5 python research/s17/tools/layout_probe.py FOLDER [--no-pictures]
"""

import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s17lib as lib  # noqa: E402

from PySide6.QtCore import QRect, Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QComboBox, QLabel, QMessageBox, QPushButton  # noqa: E402

HEBREW = range(0x590, 0x600)


def hebrew(text: str) -> bool:
    return any(ord(c) in HEBREW for c in text)


def measure(window) -> dict:
    cut, outside, shortened, wrong_way = [], [], [], []
    for w in window.findChildren(QPushButton) + window.findChildren(QLabel) + window.findChildren(QComboBox):
        if not w.isVisible():
            continue
        text = w.currentText() if isinstance(w, QComboBox) else w.text()
        if not text:
            continue
        if isinstance(w, QPushButton) and w.width() < w.minimumSizeHint().width():
            cut.append(text)
        if isinstance(w, QLabel) and not w.wordWrap() and w.width() < w.sizeHint().width():
            shortened.append(text)
        if not QRect(0, 0, w.parentWidget().width(), w.parentWidget().height()).contains(w.geometry()):
            outside.append(text)
        if isinstance(w, QLabel) and hebrew(text) and w.layoutDirection() == Qt.LayoutDirection.LeftToRight:
            wrong_way.append(text)
    heads = [window.run.events.headerItem().text(i) for i in range(window.run.events.columnCount())] + [
        window.tree.headerItem().text(i) for i in range(window.tree.columnCount())]  # fmt: skip
    size = window.minimumSizeHint()
    return {"size": [window.width(), window.height()], "minimum_size": [size.width(), size.height()], "cut_buttons": cut, "outside_parent": outside,
            "labels_narrower_than_their_text": shortened, "hebrew_labels_laid_out_left_to_right": wrong_way,
            "table_headers": heads, "table_headers_in_hebrew": sum(map(hebrew, heads)), "window_title": window.windowTitle()}  # fmt: skip


def main():
    folder, pictures = Path(sys.argv[1]), "--no-pictures" not in sys.argv
    folder.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    from gsmr_analyzer.ui import theme
    from gsmr_analyzer.ui.laboratory import FixtureWindow
    from gsmr_analyzer.ui.lang import tr

    QMessageBox.warning = staticmethod(lambda *a: None)
    theme.apply(app)
    window = FixtureWindow({})
    window.show()
    run, scale = window.run, os.environ.get("QT_SCALE_FACTOR", "1")
    with tempfile.TemporaryDirectory() as t:
        path = Path(t) / "schedule.csv"
        path.write_text(f"{lib.HEADER},verdict\n" + "".join(f"{i},{i},{run.records[i].fixture_id},ACCEPTED\n" for i in range(12)), encoding="utf-8")
        lib.attach(run, path)
        lib.pump(run)
        report = {"scale": scale, "device_pixel_ratio": window.devicePixelRatio()}
        for language in ("en", "he"):
            tr.set(language)
            app.setLayoutDirection(tr.direction)  # as the main window does
            window.render()
            lib.spin(app, limit=0.15)
            report[language] = measure(window)
            if pictures:
                window.grab().save(str(folder / f"fixture-window-{language}-{scale}.png"))
    (folder / f"layout-{scale}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
