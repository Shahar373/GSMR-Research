"""The derived numbers printed in the documents come from the models."""

import math
import re
from pathlib import Path

import compare_saved
import make_grid
import pytest
from s15ref import mobility as mo, modulation as md, multipath as mp, noise as no

HERE = Path(__file__).resolve().parent.parent
REPORT = (HERE / "report.md").read_text(encoding="utf-8")
H = [v / math.sqrt(1.72) for v in (0.6, 1.0, 0.6)]


def block(name):
    return re.search(rf"<!-- {name} -->\n(.*?)\n<!-- end -->", REPORT, re.S)[1]


def test_tables_made_by_tools():
    assert block("summary") == compare_saved.summary(compare_saved.build())
    assert block("mobility") == make_grid.mobility_table()


def test_equaliser_table():
    saved = compare_saved.load("e08_multipath")["results"]["equalization"]["linear"]
    lines = block("equaliser").splitlines()[2:]
    assert len(lines) == len(saved)
    for line, row in zip(lines, saved):
        g = 10 ** (row["ebn0_db"] / 10)
        low, high = mp.sequence_error_bounds(H, g, 9)
        cells = [row["ebn0_db"], *(f"{v:.5f}" for v in (
            mp.bpsk_error_rate(H, 1, math.sqrt(0.5 / g)), mp.equalised_error_rate(H, 21, g), row["rate"],
            mp.equalised_error_rate(H, 21, g, design_noise=0.5 / g))), f"{low:.1e}", f"{high:.1e}" if high < 0.5 else "–"]
        assert line == "| " + " | ".join(map(str, cells)) + " |"


def test_gain_of_the_better_design():
    rate = lambda db, half: mp.equalised_error_rate(H, 21, 10 ** (db / 10), design_noise=half / 10 ** (db / 10))
    assert rate(12.314, 1) == pytest.approx(0.05, rel=1e-3) and rate(11.661, 0.5) == pytest.approx(0.05, rel=1e-3)


def test_floor_table():
    for line in block("floor").splitlines()[2:]:
        looks, bias, share = (c.strip() for c in line.strip("|").split("|"))
        assert float(bias.replace("−", "-")) == round(no.quantile_floor_bias_db(int(looks)), 2)
        assert float(share.rstrip(" %")) == pytest.approx(100 * no.false_signal_share(int(looks), 6), abs=0.05)


def test_union_bound_difference_in_decibels():
    bound = lambda db: md.sequence_union_bound(0.2, 10 ** (db / 10))
    assert bound(9.02) < 0.976 * bound(9)


def test_hebrew_doppler_table():
    text = (HERE / "executive-summary-he.md").read_text(encoding="utf-8")
    for v, places in ((30, 1), (250, 2), (500, 2)):
        fd = mo.doppler_hz(mo.kmh_to_ms(v), 925e6)
        assert f"| {v} | {fd:.1f} | {1e3 * mo.coherence_time_s(fd):.{places}f} |" in text


def test_every_finding_named_in_code_or_text_is_registered():
    register = (HERE / "discrepancies.md").read_text(encoding="utf-8")
    known = set(re.findall(r"^\| (S15-D-\d\d) ", register, re.M))
    assert known == set(re.findall(r"^## (S15-D-\d\d)", register, re.M))
    for path in [*HERE.rglob("*.py"), *HERE.glob("*.md")]:
        assert set(re.findall(r"S15-D-\d\d", path.read_text(encoding="utf-8"))) <= known, path
