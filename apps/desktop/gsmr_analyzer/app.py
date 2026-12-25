"""Start of the application."""

from __future__ import annotations

import argparse
import logging
import logging.handlers
import os
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QLockFile, QStandardPaths
from PySide6.QtWidgets import QApplication, QMessageBox

from . import APP_ID, APP_NAME, __version__
from .storage.store import SettingsStore

log = logging.getLogger(__name__)


def data_folder(argument: str | None) -> Path:
    """The --data-dir option, the "data" folder of a portable copy, or the user's local application data."""
    if argument:
        return Path(argument)
    beside = Path(sys.executable).parent
    if getattr(sys, "frozen", False) and (beside / "portable.txt").exists():
        return beside / "data"
    return Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)) / APP_ID


def start_log(folder: Path) -> None:
    handler = logging.handlers.RotatingFileHandler(folder / "application.log", maxBytes=500_000, backupCount=1, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    log.info("%s %s started, Python %s", APP_NAME, __version__, sys.version.split()[0])

    def hook(kind, value, trace):
        log.critical("unhandled error", exc_info=(kind, value, trace))
        if sys.stderr is not None:
            sys.__excepthook__(kind, value, trace)

    sys.excepthook = hook


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gsmr-analyzer", description="Offline teaching application on synthetic data")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    parser.add_argument("--data-dir", help="folder for history, settings and log")
    parser.add_argument("--lang", choices=("en", "he"), help="language for this start")
    parser.add_argument("--self-test", metavar="FOLDER", help="run a scripted tour, write a report and screenshots, and exit")
    parser.add_argument("--lab-producer", metavar="SECONDS", type=float, help="write a test feed for LAB LIVE and exit; no window")
    args = parser.parse_args(argv)
    if args.lab_producer:
        import threading

        from .sources.lab import FEED_NAME
        from .sources.producer import produce

        produce(data_folder(args.data_dir) / "lab-feed" / FEED_NAME, threading.Event(), args.lab_producer)
        return 0

    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{APP_ID}.Desktop")
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)

    from . import i18n
    from .ui import theme
    from .ui.main_window import MainWindow

    theme.apply(app)
    temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if args.self_test and not args.data_dir else None
    folder = Path(temporary.name) if temporary else data_folder(args.data_dir)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        start_log(folder)
        lock = QLockFile(str(folder / "running.lock"))
        lock.setStaleLockTime(0)  # a lock is stale only if its process has ended
        if not lock.tryLock(200):
            if lock.error() != QLockFile.LockError.LockFailedError:
                raise PermissionError(f"{folder} is not writable")
            text = "\n\n".join(i18n.text(code, "error.running") for code in i18n.LANGUAGES)
            QMessageBox.information(None, APP_NAME, text)
            return 2
        settings = SettingsStore(folder / "settings.sqlite3")
    except OSError as error:
        QMessageBox.critical(None, APP_NAME, f"The data folder cannot be used.\nאי אפשר להשתמש בתיקיית הנתונים.\n\n{folder}\n{error}")
        return 3

    if args.lang:
        settings.values["config"] = {**(settings.get("config") or {}), "language": args.lang}
    window = MainWindow(folder, settings)
    window.show()
    if args.self_test:
        from .selftest import run

        code = run(window, Path(args.self_test))
        window.close()
    else:
        if window.config["autostart"]:
            window.start()
        code = app.exec()
    lock.unlock()
    logging.shutdown()
    if temporary:
        os.chdir(Path(__file__).anchor)
        temporary.cleanup()
    return code
