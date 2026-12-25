# PyInstaller recipe. Run it through build.py.
# One folder, not one file: Qt stays replaceable as the LGPL requires, and the start is faster.
import os
from pathlib import Path

HERE = Path(SPECPATH)
APP = HERE.parent

UNUSED = ["tkinter", "matplotlib", "scipy", "PIL", "IPython", "jupyter_rfb", "ssl", "_ssl", "OpenGL", "PyQt5", "PyQt6", "PySide2",
          "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtNetwork", "PySide6.QtDesigner", "pyqtgraph.examples", "pyqtgraph.opengl"]

a = Analysis(
    [str(APP / "gsmr_analyzer/__main__.py")],
    pathex=[str(APP), str(APP.parent / "rf"), str(APP.parent.parent / "decoder")],
    datas=[(str(APP.parent.parent / "simulations/rf-dsp/results/*.json"), "s2/results"),
           (str(APP.parent.parent / "simulations/rf-dsp/figures/png/*.png"), "s2/figures/png"),
           (str(APP.parent.parent / "decoder/railproto/etcs/*.json"), "railproto/etcs"), (str(APP.parent.parent / "decoder/fixtures/*.json"), "fixtures")] + [(str(APP / "gsmr_analyzer/data" / n), "gsmr_analyzer/data") for n in ("references.json", "THIRD-PARTY-NOTICES.txt")],
    hiddenimports=["gsmr_analyzer.selftest"],
    excludes=UNUSED,
    noarchive=False,
)
# Qt files that a widgets application does not use. The software OpenGL library alone has 20 MB.
DROP = ("opengl32sw", "qt6qml", "qt6quick", "qt6pdf", "qt6virtualkeyboard", "qt6network", "qtnetwork", "qtqml", "qtquick",
        "qt6shadertools", "qt6designer", "d3dcompiler")


def wanted(entry):
    name = entry[0].replace("\\", "/").lower()
    last = name.rsplit("/", 1)[-1].removeprefix("lib")
    if last.startswith(DROP) or "/qml/" in name or "/plugins/tls/" in name or "/plugins/networkinformation/" in name:
        return False
    if "/translations/" in name:
        return "_he." in last or "_en." in last
    return True


a.binaries = [e for e in a.binaries if wanted(e)]
a.datas = [e for e in a.datas if wanted(e)]
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, exclude_binaries=True, name="GSMR-Analyzer", console=False, upx=False,
    icon=os.environ["GSMR_ICON"], version=os.environ.get("GSMR_VERSION_FILE") or None,
)
coll = COLLECT(exe, a.binaries, a.datas, name="GSMR-Analyzer", upx=False)
