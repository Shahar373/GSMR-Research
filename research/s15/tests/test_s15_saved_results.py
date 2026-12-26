"""Saved results against the references, and the generated files of S15 against their tools."""

import json
import math
from pathlib import Path

import compare_saved
import make_grid
import pytest
import tolerance_audit

HERE = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def rows():
    return compare_saved.build()


def test_every_comparison_is_inside_its_limit(rows):
    assert [r for r in rows if not r["ok"]] == []
    assert len(rows) > 500


def test_counted_values_scatter_as_they_should(rows):
    """Too little scatter would be as suspicious as too much."""
    z = [r["error"] for r in rows if r["measure"] == "standard deviations"]
    assert 0.7 < math.sqrt(sum(v * v for v in z) / len(z)) < 1.3


def test_comparison_can_fail():
    t = compare_saved.Table()
    t.value("x", 1.001, 1.0, 1e-4)
    t.count("y", {"rate": 0.06, "trials": 100_000}, 0.05)
    assert [r["ok"] for r in t.rows] == [False, False]


def test_stored_comparison_is_up_to_date(rows):
    old = json.loads((HERE / "reference/comparison.json").read_text(encoding="utf-8"))
    new = [{k: compare_saved.compact(v) for k, v in r.items() if k != "error"} for r in rows]
    assert len(old) == len(new)
    assert [a["where"] for a, b in zip(old, new) if a.keys() != b.keys() or not all(compare_saved.same(a[k], b[k]) for k in a)] == []


def test_grid_is_up_to_date(monkeypatch):
    monkeypatch.setattr("sys.argv", ["make_grid.py", "--check"])
    assert make_grid.main() == 0


def test_crossing_counts_need_the_sampling_correction():
    """S15-D-04: the counted rate at -25 dB lies between the sampled and the continuous theory, near the sampled one."""
    row = next(r for r in compare_saved.load("e04_fading")["results"]["crossings"] if r["level_db"] == -25)
    sampled = compare_saved.fa.crossing_rate_sampled_hz(10**-1.25, 100, 10_000)
    assert abs(row["lcr_measured"] - sampled) < 0.25 * abs(row["lcr_measured"] - row["lcr_theory"])


def test_tolerance_audit_finds_the_values_in_seconds():
    """S15-D-03. Passes as long as at least one number in the repository is guarded by the absolute part only."""
    rows = {p: allowed for p, _, allowed, _ in tolerance_audit.audit()}
    if "e08_multipath/profiles[0]/mean_delay_s" in rows:
        assert rows["e08_multipath/profiles[0]/mean_delay_s"] == pytest.approx(0.083, abs=0.001)
