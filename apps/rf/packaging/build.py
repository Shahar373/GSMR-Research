#!/usr/bin/env python3
"""Build GSMR RF Measurement: application folder, portable ZIP, Windows installer, checksums.

Usage: python apps/rf/packaging/build.py [--no-installer]

Run it on 64-bit Windows with the packages of requirements/build.txt and Inno Setup 6. On other systems it makes only the
application folder and a ZIP for that system, which is useful to test the recipe. Results are written to apps/rf/dist.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as metadata
import os
import platform
import shutil
import subprocess
import sys
import sysconfig
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parent
ROOT = APP.parents[1]
BUILD, DIST = APP / "build", APP / "dist"
sys.path.insert(0, str(APP))
from gsmr_rf import APP_NAME, __version__  # noqa: E402

WINDOWS = sys.platform == "win32"
PACKAGES = ("numpy", "pyqtgraph", "PySide6-Essentials", "shiboken6", "colorama", "pyinstaller")


def commit_time() -> int:
    """All time stamps come from the commit, so that two builds of one commit do not differ in them."""
    out = subprocess.run(["git", "log", "-1", "--format=%ct"], cwd=ROOT, capture_output=True, text=True)
    return int(out.stdout) if out.returncode == 0 else int(time.time())


def make_icon(path: Path) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PIL import Image
    from PySide6.QtGui import QGuiApplication

    from gsmr_rf.ui import theme

    app = QGuiApplication.instance() or QGuiApplication([])
    png = path.with_suffix(".png")
    theme.pixmap(256).save(str(png))
    Image.open(png).save(path, sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    del app


def make_version_file(path: Path) -> None:
    numbers = ", ".join([*__version__.split("."), "0"])
    strings = {
        "CompanyName": "GSMR-Research project", "FileDescription": f"{APP_NAME} (receive only)", "FileVersion": __version__,
        "InternalName": "GSMR-RF", "OriginalFilename": "GSMR-RF.exe", "ProductName": APP_NAME,
        "ProductVersion": f"{__version__} Preview",
    }  # fmt: skip
    rows = ", ".join(f"StringStruct({k!r}, {v!r})" for k, v in strings.items())
    path.write_text(
        f"VSVersionInfo(ffi=FixedFileInfo(filevers=({numbers}), prodvers=({numbers}), mask=0x3f, flags=0x2, OS=0x40004, fileType=0x1,"
        f" subtype=0x0, date=(0, 0)), kids=[StringFileInfo([StringTable('040904B0', [{rows}])]),"
        " VarFileInfo([VarStruct('Translation', [1033, 1200])])])\n", encoding="utf-8")  # fmt: skip


def collect_licences(target: Path) -> None:
    shutil.copytree(HERE / "licenses", target)
    shutil.copy(HERE / "THIRD-PARTY-NOTICES.txt", target)
    lines = [f"Python {platform.python_version()}"]
    for name in PACKAGES:
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        lines.append(f"{dist.metadata['Name']} {dist.version}")
        for file in dist.files or ():
            parts = [p.lower() for p in file.parts]
            if not any(p.endswith(".dist-info") for p in parts):
                continue
            if "licenses" in parts or "sboms" in parts or parts[-1].startswith(("license", "copying", "notice")):
                inner = Path(*file.parts[1:])
                out = target / name / Path(*[p for p in inner.parts if p != "licenses"])
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(dist.locate_file(file), out)
    stdlib = Path(sysconfig.get_path("stdlib"))
    source = next((p for p in (Path(sys.base_prefix) / "LICENSE.txt", stdlib / "LICENSE.txt") if p.exists()), None)
    if source:
        shutil.copy(source, target / "Python-LICENSE.txt")
    elif WINDOWS:
        raise SystemExit("the Python licence file was not found")
    (target / "VERSIONS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_zip(folder: Path, path: Path, stamp: int) -> None:
    """Sorted entries with one time stamp. The portable mark makes the application keep its data in its own folder."""
    when = time.gmtime(max(stamp, 315532800))[:6]
    top = f"GSMR-RF-{__version__}"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:

        def add(name: str, data: bytes, mode: int = 0o644):
            info = zipfile.ZipInfo(f"{top}/{name}", when)
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, mode << 16
            z.writestr(info, data)

        add("portable.txt", b"This file makes GSMR RF Measurement keep its data in the folder 'data' beside it.\r\n")
        for file in sorted(p for p in folder.rglob("*") if p.is_file()):
            add(file.relative_to(folder).as_posix(), file.read_bytes(), 0o755 if os.access(file, os.X_OK) else 0o644)


def find_iscc() -> str:
    places = [shutil.which("iscc")]
    places += [Path(os.environ.get(v, "")) / "Inno Setup 6/ISCC.exe" for v in ("ProgramFiles(x86)", "ProgramFiles")]
    places.append(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Inno Setup 6/ISCC.exe")
    found = next((str(p) for p in places if p and Path(p).exists()), None)
    if not found:
        raise SystemExit("Inno Setup 6 was not found. Install it, or use --no-installer.")
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-installer", action="store_true")
    args = parser.parse_args()
    if WINDOWS and platform.machine().lower() not in ("amd64", "x86_64"):
        raise SystemExit("a 64-bit x86 Python is needed")
    for folder in (BUILD, DIST):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
    stamp = commit_time()
    os.environ.update(SOURCE_DATE_EPOCH=str(stamp), PYTHONHASHSEED="0")
    icon, version_file = BUILD / "app.ico", BUILD / "version.txt"
    make_icon(icon)
    make_version_file(version_file)
    env = {**os.environ, "GSMR_ICON": str(icon), "GSMR_VERSION_FILE": str(version_file) if WINDOWS else ""}
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--distpath", str(BUILD / "out"), "--workpath",
                    str(BUILD / "work"), str(HERE / "gsmr_rf.spec")], check=True, env=env, cwd=APP)  # fmt: skip
    folder = BUILD / "out/GSMR-RF"
    collect_licences(folder / "licenses")
    if found := [p.name for p in folder.rglob("*sdrplay*") if p.suffix.lower() in (".dll", ".so", ".exe")]:
        raise SystemExit(f"the SDRplay library must never be packaged: {found}")
    for name in ("installation-he.md", "hardware-checklist-he.md", "troubleshooting-he.md"):
        text = (ROOT / "docs/rf-measurement" / name).read_text(encoding="utf-8")
        (folder / f"{Path(name).stem.upper()}.txt").write_text(text, encoding="utf-8-sig", newline="\r\n")

    system = "win64" if WINDOWS else f"{sys.platform}-{platform.machine()}"
    products = [DIST / f"GSMR-RF-{__version__}-{system}-portable.zip"]
    make_zip(folder, products[0], stamp)
    if WINDOWS and not args.no_installer:
        subprocess.run([find_iscc(), "/Qp", f"/DAppVersion={__version__}", f"/DSourceDir={folder}", f"/DOutputDir={DIST}",
                        f"/DIconFile={icon}", str(HERE / "installer.iss")], check=True)  # fmt: skip
        products.append(DIST / f"GSMR-RF-Setup-{__version__}-win64.exe")
    sums = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in products)
    (DIST / "SHA256SUMS.txt").write_text(sums, encoding="ascii", newline="\n")
    size = sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
    print(f"application folder {size / 1e6:.0f} MB")
    for p in products:
        print(f"{p.name} {p.stat().st_size / 1e6:.1f} MB")
    print(sums, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
