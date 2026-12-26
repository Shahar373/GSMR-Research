"""The standalone preview: a window around the panel, and a self-test for installed copies."""

from __future__ import annotations

import argparse
import json
import logging
import logging.handlers
import os
import sys
import time
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, Qt, QTranslator
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QApplication, QFileDialog, QMainWindow, QMessageBox

from .. import APP_NAME, __version__
from ..api import ReceiverConfig, Source, State
from ..recording import SUFFIX
from . import theme
from .lang import tr
from .session import RfSession
from .stability import start_check
from .widget import RfMeasurementWidget

log = logging.getLogger("gsmr_rf.app")


def data_folder() -> Path:
    """Settings and log. A copy with the file portable.txt beside the program keeps them there."""
    if getattr(sys, "frozen", False) and (Path(sys.executable).parent / "portable.txt").exists():
        return Path(sys.executable).parent / "data"
    if base := os.environ.get("LOCALAPPDATA"):
        return Path(base) / "GSMR RF Measurement"
    return Path.home() / ".local/share/gsmr-rf"


class MainWindow(QMainWindow):
    def __init__(self, session: RfSession, folder: Path | None = None):
        super().__init__()
        self.session, self.folder = session, folder
        self.panel = RfMeasurementWidget(session)
        self.setCentralWidget(self.panel)
        self.resize(1440, 860)
        self._qt_texts = QTranslator(self)
        self._menus()
        tr.changed.connect(self._menus)
        self.panel.source_label_changed.connect(self._title)
        session.status_changed.connect(lambda s: self.record.setText(tr("record.stop" if s.recording else "record")))
        self._title(self.panel.badge.text(), "")
        if folder:
            try:
                self.panel.restore(json.loads((folder / "settings.json").read_text(encoding="utf-8")))
            except (OSError, ValueError, TypeError, AttributeError) as e:
                log.info("no earlier settings: %s", e)

    def _title(self, text: str, _source: str):
        self.setWindowTitle(f"{tr('app.title')} — {text}")

    def _menus(self):
        app = QApplication.instance()
        app.removeTranslator(self._qt_texts)
        if tr.language == "he" and self._qt_texts.load("qtbase_he", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
            app.installTranslator(self._qt_texts)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if tr.language == "he" else Qt.LayoutDirection.LeftToRight)
        bar = self.menuBar()
        bar.clear()

        def action(menu, key, slot, shortcut=None):
            a = QAction(tr(key), self)
            a.triggered.connect(lambda _=False: slot())
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            menu.addAction(a)
            return a

        file, view, info = (bar.addMenu(tr(k)) for k in ("menu.file", "menu.view", "menu.help"))
        self.record = action(file, "record", self._record, "Ctrl+R")
        action(file, "export.csv", self._csv, "Ctrl+S")
        action(file, "export.picture", self._picture, "Ctrl+P")
        file.addSeparator()
        action(file, "quit", self.close, "Ctrl+Q")
        action(view, "language", lambda: tr.set("en" if tr.language == "he" else "he"), "Ctrl+L")
        action(view, "auto.level", self.panel.fit_levels, "Ctrl+F")
        action(info, "stability", lambda: start_check(self))
        action(info, "export.report", self._report)
        action(info, "about", self._about)
        self._title(self.panel.badge.text(), "")

    def _save(self, key: str, name: str, pattern: str, write):
        path, _ = QFileDialog.getSaveFileName(self, tr(key), str(Path.home() / f"{name}-{time.strftime('%Y%m%d-%H%M%S')}{pattern[1:]}"), f"({pattern})")
        if path:
            try:
                write(path)
            except (OSError, ValueError) as e:
                QMessageBox.warning(self, tr("app.title"), tr("failed.save", error=e))

    def _record(self):
        if self.session.status.recording:
            self.session.client.stop_recording()
        else:
            self._save("record", "spectra", f"*{SUFFIX}", self._start_recording)

    def _start_recording(self, path: str):
        Path(path).unlink(missing_ok=True)  # the file dialog has asked before replacing a file
        self.session.client.start_recording(path)

    def _csv(self):
        self._save("export.csv", "spectrum", "*.csv", self.panel.save_csv)

    def _report(self):
        self._save("export.report", "rf-report", "*.json", self.panel.save_report)

    def _picture(self):
        def write(path):
            if not self.panel.grab().save(path):
                raise OSError(path)

        self._save("export.picture", "rf", "*.png", write)

    def _about(self):
        box = QMessageBox(self)
        box.setWindowTitle(tr("about"))
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText(f"<b>{tr('app.title')} {__version__}</b><br><br>{tr('about.text')}")
        box.exec()

    def closeEvent(self, event):
        if self.folder:
            try:
                self.folder.mkdir(parents=True, exist_ok=True)
                (self.folder / "settings.json").write_text(json.dumps(self.panel.settings(), indent=1), encoding="utf-8")
            except OSError as e:
                log.warning("settings were not saved: %s", e)
        self.hide()  # releasing the device can take a moment
        QApplication.processEvents()
        if not self.session.close():
            log.warning("the engine did not end by itself")
        event.accept()


def self_test(app: QApplication, output: Path, library: str | None) -> int:
    """Check an installed copy without a person and without hardware. With ``library`` (the stand-in of the tests) also LIVE RF."""
    output.mkdir(parents=True, exist_ok=True)
    checks: dict[str, object] = {}
    session = RfSession(library=library or str(output / "no-such-library.dll"), log=str(output / "engine.log"))
    window = MainWindow(session)
    window.show()
    panel, notes = window.panel, []
    session.notification.connect(notes.append)

    def wait(condition, seconds=30.0):
        end = time.perf_counter() + seconds
        while time.perf_counter() < end:
            app.processEvents()
            if condition():
                return True
            time.sleep(0.005)
        return False

    def measure(source, name):
        panel.choose_source(source)
        session.set_receiver(ReceiverConfig())
        panel.toggle()
        ok = wait(lambda: panel.frame is not None and panel.frame.meta.source is source and panel.frame.meta.averages >= 8)
        wait(lambda: False, 1.5)
        checks[name] = ok and session.status.state is State.STREAMING
        if ok:
            checks[f"{name} peak"] = asdict_peak(panel)
            panel.fit_levels()
            app.processEvents()
            window.grab().save(str(output / f"{name}.png"))
        return ok

    def asdict_peak(p):
        return {"hz": round(p.frame.measurements.peak_hz, 1), "dbfs": round(p.frame.measurements.peak_db, 2)}

    checks["starts stopped on LIVE RF"] = session.status.source is Source.LIVE_RF and session.status.state is State.STOPPED and panel.frame is None
    if library:
        if measure(Source.LIVE_RF, "live"):
            checks["live tone"] = abs(panel.frame.measurements.peak_hz - 100.25e6) < 100 and panel.frame.meta.measured
            checks["driver"] = session.status.driver.api_version
            checks["nothing lost"] = panel.last_performance.lost == 0
    else:
        panel.toggle()
        checks["missing runtime is explained"] = wait(lambda: any(n.code == "RUNTIME_MISSING" for n in notes))
        wait(lambda: False, 0.5)
        checks["nothing shown instead"] = panel.frame is None and session.status.source is Source.LIVE_RF and session.status.state is State.ERROR
        window.grab().save(str(output / "missing-runtime.png"))
    if measure(Source.SIMULATION, "simulation"):
        checks["simulation is labelled"] = not panel.frame.meta.measured and "SIMULATION" in window.windowTitle()
    tr.set("he")
    checks["hebrew"] = window.layoutDirection() is Qt.LayoutDirection.RightToLeft and wait(lambda: panel.isVisible())
    window.grab().save(str(output / "hebrew.png"))
    window.close()
    checks["clean end"] = session.client._worker is None
    passed = all(v is not False for v in checks.values())
    (output / "self-test.json").write_text(json.dumps({"passed": passed, "version": __version__, "checks": checks}, indent=1) + "\n", encoding="utf-8")
    return 0 if passed else 1


def main(arguments: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="gsmr_rf", description="Receive-only spectrum measurement for SDRplay RSP1B")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--sdrplay-library", metavar="PATH", help="use this SDRplay API library instead of the installed one")
    p.add_argument("--allow-untested-api", action="store_true", help="also use an SDRplay API other than 3.15; its layout may differ")
    p.add_argument("--self-test", type=Path, metavar="FOLDER", help="check this copy without hardware and write a report")
    a = p.parse_args(arguments)
    folder = a.self_test or data_folder()
    try:
        folder.mkdir(parents=True, exist_ok=True)
        handler = logging.handlers.RotatingFileHandler(folder / "window.log", maxBytes=500_000, backupCount=1, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        logging.getLogger().addHandler(handler)
        logging.getLogger().setLevel(logging.INFO)
    except OSError:
        pass  # a log is useful, not necessary
    sys.excepthook = lambda *e: log.critical("unexpected error", exc_info=e)
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("GSMR.RFMeasurement")
    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    theme.apply(app)
    if a.self_test:
        return self_test(app, a.self_test, a.sdrplay_library)
    window = MainWindow(RfSession(library=a.sdrplay_library, allow_untested_api=a.allow_untested_api, log=str(folder / "engine.log")), folder)
    room = app.primaryScreen().availableSize()
    window.show() if room.width() >= 1480 and room.height() >= 900 else window.showMaximized()
    return app.exec()
