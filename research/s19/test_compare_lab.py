from pathlib import Path

import pytest

from compare_lab import compare

HERE = Path(__file__).parent
REF = HERE / "reference.csv"


def test_stale_and_wrong_cell():
    r = compare(REF, HERE / "observed-example.csv")
    assert not r["equal"] and r["matched"] == 2
    assert r["differences"]["state"] == r["differences"]["cell_id"] == 1


def test_reorder_and_missing(tmp_path):
    p = tmp_path / "results.csv"
    header, *rows = REF.read_text().splitlines()
    p.write_text("\n".join([header, *reversed(rows)]))
    assert compare(REF, p)["equal"]
    p.write_text("\n".join([header, *rows[:-1], "5,absent,,,,"]))
    r = compare(REF, p)
    assert not r["equal"] and r["missing"] == r["extra"] == 1


@pytest.mark.parametrize("change", ["1,absent,,,,", "5,present,001,1,0,1", "6,absent,001,,,", "7,present,001,01,1,65536"])
def test_fail_closed(tmp_path, change):
    p = tmp_path / "results.csv"
    p.write_text(REF.read_text() + change)
    with pytest.raises(ValueError):
        compare(REF, p)


def test_distinct_files():
    with pytest.raises(ValueError):
        compare(REF, REF)
