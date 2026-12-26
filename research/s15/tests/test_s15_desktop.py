"""The desktop calculator and the desktop's spectrum figures, on synthetic noise and synthetic spectra.

Findings against production code are marked xfail and do not fail the suite, before or after a correction.
"""

import ast
import re
from pathlib import Path

import pytest
from s15ref import interface as api, noise as no

np = pytest.importorskip("numpy")
REPO = Path(__file__).resolve().parents[3]
CALCULATOR = REPO / "apps/desktop/gsmr_analyzer/ui/results_lab.py"


@pytest.fixture
def quality(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO / "apps/desktop"))
    return pytest.importorskip("gsmr_analyzer.sources.rf").quality


def noise_spectrum(looks, bins=200_000):
    return 10 * np.log10(np.random.default_rng([15, looks]).gamma(looks, 1 / looks, bins))


def test_formula_of_the_desktop_calculator():
    """Evaluates the two expressions of the source text, so that Qt is not needed."""
    source = CALCULATOR.read_text(encoding="utf-8")
    if "def recalculate" not in source:
        pytest.skip("the calculator has moved")
    body = next(n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.FunctionDef) and n.name == "recalculate")
    text = ast.unparse(body)
    if not re.search(r"wavelength = ", text):
        pytest.skip("the calculator has been replaced")
    lines = [ast.unparse(n) for n in body.body if isinstance(n, ast.Assign)]

    class Box:
        def __init__(self, v):
            self.value = lambda: v

    for speed in (0.0, 0.1, 30.0, 350.0, 500.0):
        for mhz in (0.01, 876.0, 925.0, 6000.0):
            scope = {"self": type("W", (), {"speed": Box(speed), "freq": Box(mhz)})()}
            for line in lines:
                exec(line, scope)  # two arithmetic assignments of this repository's own source
            want = api.mobility_estimate(speed, mhz * 1e6)
            assert scope["wavelength"] == pytest.approx(want.wavelength_m, rel=1e-14)
            assert scope["speed"] / scope["wavelength"] == pytest.approx(want.doppler_max_hz, rel=1e-14)


@pytest.mark.parametrize("looks", [1, 4, 16, 64])
def test_theory_of_the_quantile_floor(looks):
    power = noise_spectrum(looks)
    floor = float(np.percentile(power, 25))
    assert floor == pytest.approx(no.quantile_floor_bias_db(looks), abs=0.05)
    assert api.noise_floor_db(floor, looks) == pytest.approx(0, abs=0.05)
    assert float((power > floor + 6).mean()) == pytest.approx(no.false_signal_share(looks, 6), abs=0.004)


@pytest.mark.xfail(strict=False, reason="S15-D-06: the noise floor is an uncorrected 25th percentile")
@pytest.mark.parametrize("looks", [1, 4, 16])
def test_desktop_noise_floor_is_the_mean_noise_level(quality, looks):
    assert quality(noise_spectrum(looks, 20_000), 1e6).noise_db == pytest.approx(0, abs=0.5)


@pytest.mark.xfail(strict=False, reason="S15-D-06: pure noise passes for a wide signal when few periodograms are averaged")
@pytest.mark.parametrize("looks", [1, 4])
def test_desktop_reports_no_signal_in_pure_noise(quality, looks):
    assert quality(noise_spectrum(looks, 20_000), 1e6).occupied_hz < 0.1 * 1e6


@pytest.mark.xfail(strict=False, reason="S15-D-07: offsets are spread over n - 1 instead of n bins")
@pytest.mark.parametrize("index", [32, 63])
def test_desktop_peak_offset_is_the_frequency_of_the_bin(quality, index):
    power = np.full(64, -90.0)
    power[index] = -20
    assert quality(power, 64e3).peak_offset_hz == pytest.approx(api.bin_offset_hz(index, 64, 64e3), abs=1)
