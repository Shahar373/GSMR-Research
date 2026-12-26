"""Hebrew and scaled layouts in separate processes, and static checks of the packaging files."""

import json
import re
import subprocess
import sys

import pytest
import s17lib as lib

DESKTOP = lib.ROOT / "apps/desktop"


@pytest.mark.parametrize("scale", ["1", "1.25", "1.5", "2"])
def test_layout_at_each_scale(tmp_path, scale):
    """No button of the fixture window is cut, and the window fits the usual 1366x768 screen, in both languages."""
    out = tmp_path / "layout"
    env = {**__import__("os").environ, "QT_SCALE_FACTOR": scale, "QT_QPA_PLATFORM": "offscreen"}
    p = subprocess.run([sys.executable, str(lib.ROOT / "research/s17/tools/layout_probe.py"), str(out), "--no-pictures"], env=env, capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr
    report = json.loads((out / f"layout-{scale}.json").read_text(encoding="utf-8"))
    assert report["device_pixel_ratio"] == float(scale)
    for language in ("en", "he"):
        part = report[language]
        assert part["cut_buttons"] == [], language
        assert part["outside_parent"] == [], language
        assert part["minimum_size"][0] <= 1366 and part["minimum_size"][1] <= 768


def test_package_versions_are_exact_and_equal():
    pins = {}
    for path in [*DESKTOP.glob("requirements/*.txt"), *lib.ROOT.glob("apps/rf/requirements/runtime.txt")]:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.split("#")[0].strip()
            if line and not line.startswith("-r"):
                m = re.fullmatch(r"([A-Za-z0-9_.-]+)==([0-9][0-9A-Za-z.]*)", line)
                assert m, f"{path.name}: {line} has no exact version"
                assert pins.setdefault(m[1].lower(), m[2]) == m[2], f"two versions of {m[1]}"
    assert {"numpy", "pyqtgraph", "pyside6-essentials", "pyinstaller"} <= pins.keys()


def test_the_recipe_contains_every_data_file_that_is_read_at_run_time():
    recipe = (DESKTOP / "packaging/gsmr_analyzer.spec").read_text(encoding="utf-8")
    for source, target in (("decoder/fixtures/*.json", '"fixtures"'), ("decoder/railproto/etcs/*.json", '"railproto/etcs"'),
                           ("simulations/rf-dsp/results/*.json", '"s2/results"'), ("simulations/rf-dsp/figures/png/*.png", '"s2/figures/png"')):  # fmt: skip
        assert source in recipe and target in recipe and list(lib.ROOT.glob(source)), source


def test_the_packaged_program_can_start_the_rf_process():
    text = (DESKTOP / "gsmr_analyzer/__main__.py").read_text(encoding="utf-8")
    assert text.index("freeze_support()") < text.index("from gsmr_analyzer.app import main")


def test_no_package_opens_a_network_connection():
    """Static check of the desktop package: no network module is imported."""
    for path in (DESKTOP / "gsmr_analyzer").rglob("*.py"):
        found = re.findall(r"^\s*(?:import|from)\s+(socket|http|urllib|requests|asyncio|ssl)\b", path.read_text(encoding="utf-8"), re.M)
        assert not found, f"{path}: {found}"
